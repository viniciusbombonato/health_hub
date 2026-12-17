# Especificação de Testes (Pytest) e Plano de Migração

---

## 1. Estratégia de Testes com `pytest` (`backend/tests/`)

Os testes serão executados contra banco SQLite em memória/temporário isolado por fixture (`conftest.py`), sem poluir o banco de desenvolvimento.

### 1.1 Suítes Obrigatórias
1. **`test_seed_and_auth.py`:**
   - Verifica criação idempotente do usuário `admin` (`senhasecreta123`) e dos **10 pacientes** vinculados com dados históricos e futuros.
   - Login válido, senha incorreta (`401`), acesso sem token (`401`), RBAC cruzado (paciente tentando acessar `/api/v1/psicologo/...` -> `403`).
2. **`test_agendamento_edge_cases.py`:**
   - Tentativa de agendar com minuto != `00` (ex: `14:30`) -> `400`.
   - Tentativa de agendar no sábado/domingo -> `400`.
   - Tentativa de agendar fora do horário comercial (`07:00`, `18:00`) -> `400`.
   - Paciente tentando agendar com menos de 24h de antecedência -> `400`; psicólogo agendando no mesmo dia (futuro) -> `200`.
   - Conversão de fuso horário e horário de verão (DST) entre paciente em `Europe/Lisbon` / `Asia/Tokyo` e psicólogo em `America/Sao_Paulo`.
   - Anti-choque: dois pacientes tentando o mesmo slot simultaneamente.
3. **`test_horario_fixo_e_reagendamento.py`:**
   - Paciente solicita reagendamento de sessão -> cria pendência; psicólogo aprova -> atualiza status e cancela original.
   - Paciente solicita alteração de horário fixo -> cria solicitação pendente; psicólogo aprova -> atualiza `User` e regenera sessões futuras sem duplicar ou causar choque.
4. **`test_lgpd_e_relatorios.py`:**
   - Criação de relatório clínico: verifica no banco bruto que `conteudo_criptografado` **não** contém texto puro.
   - Apenas o psicólogo dono consegue ler o relatório descriptografado; paciente recebe `403`.
   - Criação de novo paciente gera senha aleatória de exatamente **12 caracteres** e nunca retorna `password_hash` nos endpoints `GET`.
5. **`test_persistence_and_stress.py`:**
   - Teste do `NoCodeBackendRepository` com `httpx.MockTransport` simulando respostas da API externa.
   - Teste de stress: criação/consulta em lote de 100+ agendamentos e chamadas concorrentes (`ThreadPoolExecutor` / `TestClient`) verificando integridade do anti-choque e tempo de resposta.

---

## 2. Plano de Migração (Execução na Próxima Fase)

Quando a especificação for aprovada para implementação na branch `mvp`:

1. **Limpeza de Legado:** excluir todos os arquivos de `static/*.html` e consolidar os módulos soltos da raiz (`main.py`, `schemas.py`, `security.py`, `regras_agendamento.py`, `scheduler.py`, `whatsapp_service.py`, `database/`, `testes/`) dentro de `backend/`.
2. **Estruturação do Backend:**
   - Criar `backend/app/` conforme `00-overview-and-architecture.md`.
   - Migrar lógica validada de `regras_agendamento.py` e `whatsapp_service.py`.
   - Implementar `crypto.py` (Fernet LGPD), `NoCodeBackendRepository`, `RelatorioPaciente`, `SolicitacaoHorarioFixo` e `seed.py`.
   - Remover endpoints HTML antigos de `main.py`, mantendo apenas API REST `/api/v1/...`.
3. **Estruturação do Frontend BFF:**
   - Inicializar `frontend/` com `bun init`, instalar `tailwindcss`, `@tailwindcss/postcss`, `daisyui@latest` e TypeScript v7.
   - Implementar `server.ts`, cliente REST tipado, cookies `HttpOnly`, layout base com HTMX v4.0.2 + `hx-live` e todas as telas semânticas.
4. **Validação Final:**
   - Subir backend (`uvicorn`) + frontend (`bun run dev`), validar login do `admin` e de pacientes do seed, e rodar `pytest` completo com 100% de aprovação.
