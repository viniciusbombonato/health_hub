# Especificação de Domínio, Banco de Dados, LGPD e Integrações

---

## 1. Camada de Persistência (Repository / Adapter Pattern)

Para suportar **SQLite** em desenvolvimento local, **PostgreSQL** em homologação/produção e **NoCodeBackend** como opção de deploy gerenciado, o backend abstrai o acesso a dados atrás de interfaces de repositório (`backend/app/db/repositories/base.py`):

- `PERSISTENCE_BACKEND`: variável de ambiente com valores:
  - `"sqlalchemy"` (padrão): usa `DATABASE_URL` (`sqlite:///health_hub.db` local ou `postgresql+psycopg://...` em homologação/produção).
  - `"nocodebackend"`: ativa o `NoCodeBackendRepository`, que traduz operações CRUD/filtros para chamadas HTTP REST (`httpx`) usando `NOCODEBACKEND_BASE_URL`, `NOCODEBACKEND_INSTANCE` e `NOCODEBACKEND_API_KEY`.
- Regras de negócio (validação de agenda, cálculo de insights, criptografia LGPD) permanecem nos `services/` — independentes do driver de persistência.

---

## 2. Modelo Entidade-Relacionamento (SQLAlchemy 2.1)

```mermaid
erDiagram
    USERS ||--o{ CONSULTAS : "paciente_id / psicologa_id"
    USERS ||--o{ SOLICITACOES_HORARIO_FIXO : "paciente_id / psicologa_id"
    USERS ||--o{ RELATORIOS_PACIENTE : "paciente_id / psicologa_id"
    CONSULTAS ||--o{ RELATORIOS_PACIENTE : "consulta_id (opcional)"

    USERS {
        int id PK
        enum tipo "psicologo | paciente"
        string full_name
        string username UK
        string password_hash
        int age
        string country "ISO alpha-2 (BR, PT, US...)"
        string time_zone "IANA (America/Sao_Paulo...)"
        string phone UK "E.164"
        bool ativo
        enum tipo_recorrencia "semanal | quinzenal | avulso"
        int dia_semana_fixo "0=Seg .. 4=Sex"
        string horario_fixo "HH:MM"
        string link_meet_padrao "Link recorrente opcional"
        int psicologo_responsavel_id FK "nullable para psicologo"
    }

    CONSULTAS {
        int id PK
        int psicologa_id FK
        int paciente_id FK
        datetime data_hora_inicio "HorarioUTC"
        datetime data_hora_fim "HorarioUTC"
        enum status "pendente_aprovacao | confirmada | recusada | realizada | cancelada"
        string link_reuniao
        bool lembrete_enviado
        string justificativa_recusa
        int reagendamento_de_id "nullable"
    }

    SOLICITACOES_HORARIO_FIXO {
        int id PK
        int paciente_id FK
        int psicologa_id FK
        enum novo_tipo_recorrencia "semanal | quinzenal"
        int novo_dia_semana "0..4"
        string novo_horario "HH:MM"
        enum status "pendente | aprovada | recusada"
        string justificativa
        datetime criado_em "HorarioUTC"
        datetime decidido_em "HorarioUTC nullable"
    }

    RELATORIOS_PACIENTE {
        int id PK
        int paciente_id FK
        int psicologa_id FK
        int consulta_id FK "nullable"
        string titulo
        text conteudo_criptografado "Fernet/AES ciphertext"
        datetime criado_em "HorarioUTC"
        datetime atualizado_em "HorarioUTC"
    }
```

### Observações de Modelo
- **HorarioUTC (`TypeDecorator`):** preservado de `database/consultas.py` para garantir normalização UTC em SQLite e PostgreSQL.
- **Vínculo Paciente–Psicólogo:** campo `psicologo_responsavel_id` em `User` facilita listar todos os pacientes de um psicólogo mesmo antes da primeira consulta.

---

## 3. Conformidade com a LGPD

1. **Senhas:** armazenadas exclusivamente como hash `bcrypt` (`security.py`). Nunca retornadas em schemas de saída.
2. **Relatórios Clínicos (`RELATORIOS_PACIENTE`):**
   - O campo `conteudo_criptografado` é cifrado antes da persistência usando `cryptography.fernet.Fernet` com chave `LGPD_FERNET_KEY` (variável de ambiente; em dev, fallback documentado apenas para ambiente local).
   - A descriptografia ocorre **exclusivamente** em memória quando o psicólogo responsável (`psicologa_id == current_user.id`) solicita o relatório. Pacientes **não** têm acesso às notas clínicas internas do psicólogo.
3. **Insights Sensíveis:** métricas agregadas (ex: distribuição por país, taxa de comparecimento, horários de pico) nunca expõem identificadores diretos em endpoints agregados, e o endpoint de insights é restrito ao papel `psicologo`.
4. **Logs Mascarados:** utilitário de logging mascara telefones (`+55119****8888`), tokens JWT e payloads clínicos.

---

## 4. Regras de Negócio de Agendamento e Reagendamento

Baseado e expandido a partir de `regras_agendamento.py`:

1. **Duração e Intervalo:** sessões de **50 minutos**, iniciando obrigatoriamente em hora cheia (`minute == 0, second == 0`), garantindo **10 minutos de descanso** entre atendimentos.
2. **Dias e Horário Comercial:** Segunda (`0`) a Sexta (`4`), das **08:00 às 18:00** no fuso horário do psicólogo (`psicologa.time_zone`).
3. **Antecedência Mínima:**
   - **Paciente:** mínimo de **24 horas** de antecedência para solicitar agendamento ou reagendamento.
   - **Psicólogo:** pode agendar/reagendar qualquer horário futuro (sem trava de 24h), exceto no passado.
4. **Anti-choque:** impede sobreposição com consultas nos status `confirmada` ou `pendente_aprovacao` do mesmo psicólogo.
5. **Reagendamento de Sessão Única (Paciente):** cria/atualiza proposta com status `pendente_aprovacao` vinculada via `reagendamento_de_id`, aguardando aprovação do psicólogo.
6. **Alteração de Horário Fixo (Semanal/Quinzenal):**
   - Paciente solicita alteração -> cria registro em `SOLICITACOES_HORARIO_FIXO` com status `pendente`.
   - Ao psicólogo **aprovar**: atualiza `tipo_recorrencia`, `dia_semana_fixo`, `horario_fixo` do paciente, cancela/substitui sessões futuras `confirmada` ainda não ocorridas e regenera as próximas sessões recorrentes (ex: horizonte de 4 semanas) respeitando anti-choque.
7. **Google Meet Link:**
   - Cada consulta herda `link_reuniao` informado na criação ou o `link_meet_padrao` do paciente; caso ambos vazios, gera URL fallback configurável (`MEET_FALLBACK_URL` ou template único por sala).
   - **Extensão Futura:** interface `MeetProvider` preparada para plugar **Google Calendar OAuth** em fase pós-MVP.

---

## 5. Seed Inicial Obrigatório (Criação do DB)

Na inicialização (`backend/app/db/seed.py`, executado de forma idempotente se o usuário `admin` não existir):
- **1 Psicólogo Administrador:**
  - `username`: `admin`
  - `password`: `senhasecreta123` (armazenada com `bcrypt`)
  - `tipo`: `psicologo`
  - `time_zone`: `America/Sao_Paulo`
- **10 Pacientes** vinculados ao `admin`:
  - Distribuídos em **múltiplos países e fusos horários** (ex: `BR` `America/Sao_Paulo`, `PT` `Europe/Lisbon`, `US` `America/New_York`, `GB` `Europe/London`, `ES` `Europe/Madrid`, `JP` `Asia/Tokyo`, `CA` `America/Toronto`) para alimentar os insights geográficos.
  - Mix realista de planos (`semanal` e `quinzenal`), dias/horários fixos diferentes e `link_meet_padrao`.
  - **Consultas pré-existentes:** cada paciente possui histórico de sessões `realizada` (passadas), `confirmada` (próximas da semana atual e futuras), ao menos 2 solicitações `pendente_aprovacao` (1 de sessão única e 1 de horário fixo), e 1–2 sessões `cancelada`.
  - **Relatórios iniciais criptografados:** ao menos 3 pacientes com relatórios clínicos iniciais cifrados para demonstração imediata.

---

## 6. Lembretes Programados (Evolution API)

- **APScheduler** executa job periódico (ex: a cada 5 minutos) buscando consultas `confirmada` nas próximas `REMINDER_LEAD_HOURS` (padrão `24h` ou `2h` configurável) com `lembrete_enviado == False`.
- Converte `data_hora_inicio` para o `time_zone` do paciente e envia via `Evolution API` (`POST /message/sendText/{instance}`).
- Em ambiente local sem credenciais da Evolution API, opera em modo simulação (log estruturado sem expor dados sensíveis).
