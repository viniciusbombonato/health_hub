# Especificação da API REST (Backend FastAPI)

> **Base URL:** `/api/v1`  
> **Formato:** JSON puro (`application/json`)  
> **Autenticação:** `Authorization: Bearer <jwt>` (enviado pelo Bun BFF a partir do cookie `HttpOnly`).

---

## 1. Convenções Gerais e Erros

- **Respostas de Erro Padronizadas:**
  ```json
  {
    "error": {
      "code": "SCHEDULE_CONFLICT",
      "message": "Já existe uma consulta confirmada ou pendente neste horário.",
      "details": {}
    }
  }
  ```
- **RBAC:**
  - Dependência `require_paciente`: exige `user.tipo == "paciente"`.
  - Dependência `require_psicologo`: exige `user.tipo == "psicologo"`.
  - Acesso cruzado (ex: paciente tentando ler dados de outro paciente ou relatórios clínicos) retorna `403 Forbidden`.

---

## 2. Endpoints de Autenticação (`/api/v1/auth`)

| Método | Rota | Descrição | Auth |
| :--- | :--- | :--- | :--- |
| `POST` | `/auth/login` | Autentica `username` + `password`, retorna `access_token`, `token_type`, `user` (sem `password_hash`) | Pública |
| `GET` | `/auth/me` | Retorna perfil do usuário autenticado | Bearer |
| `POST` | `/auth/change-password` | Altera senha validando senha atual | Bearer |

---

## 3. Endpoints do Paciente (`/api/v1/paciente`)

| Método | Rota | Descrição | Regras / Retorno |
| :--- | :--- | :--- | :--- |
| `GET` | `/paciente/dashboard` | Dados principais do painel do paciente | Retorna: `proxima_consulta` (data/hora no fuso do paciente, link Meet, status), `resumo` (total realizadas, total futuras), `plano` (`tipo_recorrencia`, `dia_semana_fixo`, `horario_fixo`, `solicitacao_horario_pendente`), `psicologo` (`full_name`), e lista de próximas consultas |
| `POST` | `/paciente/consultas/{id}/reagendar` | Solicita reagendamento de uma sessão específica | Valida posse da consulta, antecedência >= 24h, horário útil, anti-choque. Cria/marca solicitação `pendente_aprovacao` |
| `POST` | `/paciente/consultas/{id}/cancelar` | Cancela uma consulta futura do próprio paciente | Atualiza status para `cancelada` e notifica via WhatsApp service |
| `POST` | `/paciente/horario-fixo/solicitar` | Solicita alteração do horário fixo (`semanal`/`quinzenal`, dia, hora) | Cria registro `pendente` em `SOLICITACOES_HORARIO_FIXO` para aprovação do psicólogo |

---

## 4. Endpoints do Psicólogo (`/api/v1/psicologo`)

### 4.1 Home & Agenda Semanal
| Método | Rota | Descrição | Regras / Retorno |
| :--- | :--- | :--- | :--- |
| `GET` | `/psicologo/home` | Dados enxutos da Home do psicólogo | Retorna **apenas**: `proxima_consulta` (data/hora no fuso do psicólogo, link Meet, nome do paciente) + `agenda_semana` (consultas da semana selecionada via `?week_start=YYYY-MM-DD` com status `confirmada`, `pendente_aprovacao`, `cancelada`, `realizada`) |
| `GET` | `/psicologo/consultas/{id}` | Detalhes completos para o pop-up/modal da agenda | Dados do paciente (nome, telefone, país/fuso, plano) + detalhes da sessão + ações permitidas |
| `PATCH` | `/psicologo/consultas/{id}/reagendar` | Altera data/hora de uma sessão específica | Sem trava de 24h (`exigir_antecedencia=False`); valida horário comercial e anti-choque |
| `POST` | `/psicologo/consultas/{id}/cancelar` | Cancela uma sessão específica | Atualiza status para `cancelada` |
| `POST` | `/psicologo/consultas/{id}/aprovar` | Aprova solicitação de reagendamento pendente | Muda para `confirmada` (e cancela consulta original se `reagendamento_de_id` presente) |
| `POST` | `/psicologo/consultas/{id}/recusar` | Recusa solicitação pendente com `justificativa` | Muda para `recusada` |

### 4.2 Insights (Aba Dedicada)
| Método | Rota | Descrição | Regras / Retorno |
| :--- | :--- | :--- | :--- |
| `GET` | `/psicologo/insights` | Métricas abrangentes do consultório | `atendimentos_semana`, `pacientes_ativos`, `total_paises_atendidos`, `distribuicao_paises[]`, `taxa_comparecimento`, `taxa_cancelamento`, `horarios_pico[]`, `pendencias_aprovacao` |

### 4.3 Gestão de Pacientes & Novo Paciente
| Método | Rota | Descrição | Regras / Retorno |
| :--- | :--- | :--- | :--- |
| `GET` | `/psicologo/pacientes` | Lista pacientes do psicólogo com filtro `?q=nome&ativo=true` | Retorna lista com dados editáveis, plano, horário fixo, próxima sessão e contagem de relatórios |
| `POST` | `/psicologo/pacientes` | Cadastra novo paciente | Gera `username` (se não enviado ou único) + **senha aleatória criptograficamente segura de 12 caracteres** (`secrets`), retorna `generated_password` **apenas nesta resposta de criação** + `onboarding_message` pronta para copiar |
| `PATCH` | `/psicologo/pacientes/{id}` | Edita dados do paciente (`phone`, `ativo`, `tipo_recorrencia`, `dia_semana_fixo`, `horario_fixo`, `link_meet_padrao`, `time_zone`) | Valida E.164 e fuso IANA |
| `POST` | `/psicologo/horario-fixo/{solicitacao_id}/aprovar` | Aprova pedido de alteração de horário fixo | Atualiza paciente e regenera consultas futuras |
| `POST` | `/psicologo/horario-fixo/{solicitacao_id}/recusar` | Recusa pedido de alteração de horário fixo | Marca `recusada` com justificativa |

### 4.4 Relatórios Clínicos (LGPD Criptografados)
| Método | Rota | Descrição | Regras / Retorno |
| :--- | :--- | :--- | :--- |
| `GET` | `/psicologo/pacientes/{id}/relatorios` | Lista relatórios do paciente (descriptografados em memória apenas para o psicólogo dono) | Retorna resumo de sessões + lista de relatórios (`id`, `titulo`, `conteudo`, `criado_em`) |
| `POST` | `/psicologo/pacientes/{id}/relatorios` | Cria e armazena novo relatório criptografado (Fernet) | Persiste apenas `conteudo_criptografado` |

---

## 5. Endpoints Utilitários (`/api/v1/meta`)

| Método | Rota | Descrição |
| :--- | :--- | :--- |
| `GET` | `/meta/paises` | Lista de países ISO (`pycountry`) |
| `GET` | `/meta/fusos` | Lista de fusos IANA (`zoneinfo.available_timezones()`) |
