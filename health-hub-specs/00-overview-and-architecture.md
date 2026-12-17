# Health Hub — Visão Geral, Objetivo e Arquitetura Base

> **Branch:** `mvp`  
> **Status:** Especificação Técnica de Baixo Nível (Pré-implementação)  
> **Última atualização:** 2026-12-17

---

## 1. Objetivo do Projeto

O **Health Hub** é uma aplicação web para gestão clínica de consultas psicológicas com atendimento nacional e internacional, projetada com foco em **simplicidade operacional**, **consistência visual minimalista** e **conformidade com a LGPD**.

### Objetivos Centrais
1. **Para o Paciente:** visualizar rapidamente sua próxima sessão (data, horário no seu fuso local e link do Google Meet), acompanhar seu plano/horário fixo (semanal ou quinzenal), solicitar cancelamento ou reagendamento de uma sessão específica, e solicitar alteração do horário fixo (ambas as alterações sujeitas à aprovação do psicólogo).
2. **Para o Psicólogo (Gestor):** ter uma tela inicial limpa com apenas a próxima reunião no topo e a agenda semanal interativa abaixo; acessar abas dedicadas na barra superior para **Insights** (métricas de atendimento, países atendidos, taxas de comparecimento/cancelamento), **Pacientes** (tabela pesquisável/editável com geração e armazenamento criptografado de relatórios) e **Novo Paciente** (cadastro rápido com senha aleatória de 12 dígitos e mensagem pronta para copiar).
3. **Automação & Comunicação:** envio de lembretes programados via **Evolution API (WhatsApp)** respeitando o fuso horário do paciente, com ponto de extensão planejado para **OAuth Google Calendar** em fase posterior.
4. **Segurança & LGPD:** proteção de senhas (`bcrypt`), isolamento de dados por papel (RBAC), criptografia em repouso (Fernet/AES) para relatórios clínicos e insights sensíveis, e mascaramento de dados em logs.

---

## 2. Stack Tecnológica (Últimas Versões Estáveis)

### 2.1 Backend (`backend/`)
| Tecnologia | Versão Alvo | Papel na Arquitetura |
| :--- | :--- | :--- |
| **Python** | `3.15.3` (suporte mínimo `>=3.14` no workspace) | Linguagem base do backend |
| **FastAPI** | `0.168.1` (`fastapi[standard]`) | API REST JSON pura (`/api/v1/...`), validação e OpenAPI |
| **SQLAlchemy** | `2.1.10` | ORM e camada de persistência (SQLite local / PostgreSQL prod) |
| **Pydantic / pydantic-settings** | `2.x` / `2.15+` | Schemas de entrada/saída e configuração via `.env` |
| **PyJWT + bcrypt** | `2.15+` / `5.0+` | Autenticação stateless via JWT e hashing seguro de senhas |
| **cryptography (Fernet)** | Última estável | Criptografia simétrica em repouso (LGPD) para relatórios e notas |
| **APScheduler** | `3.11+` | Agendador de lembretes programados |
| **httpx** | `0.28+` | Cliente HTTP para Evolution API e Adapter NoCodeBackend |
| **psycopg[binary]** | `3.2+` | Driver PostgreSQL para homologação/produção |
| **phonenumbers + pycountry** | `9.0+` / `26.2+` | Validação E.164 de telefones e metadados de países/fusos |
| **pytest** | Última estável | Suíte de testes automatizados (unitários, integração, stress/edge cases) |

### 2.2 Frontend BFF (`frontend/`)
| Tecnologia | Versão Alvo | Papel na Arquitetura |
| :--- | :--- | :--- |
| **Bun** | `v1.4.5` | Runtime, gerenciador de pacotes, bundler e servidor HTTP BFF |
| **TypeScript** | `v7` | Tipagem estrita para rotas BFF, templates HTML5 e clientes REST |
| **HTMX** | `v4.0.2` (CDN `unpkg.com/htmx.org@4.0.2/dist/htmx.min.js`) | Hipermídia HATEOAS para atualizações parciais sem SPA pesada |
| **hx-live** | Extensão oficial HTMX 4 (`ext/hx-live.min.js`) | Reatividade client-side leve baseada em DOM (`data.*`, `q()`, `hx-on`) |
| **Tailwind CSS** | `v4` | Utilitários CSS com configuração CSS-first (`@import "tailwindcss"`) |
| **DaisyUI** | `v5` (`@plugin "daisyui"`) | Biblioteca de componentes semânticos compatível com HTMX 4 e Bun |

---

## 3. Arquitetura Desacoplada (BFF + REST API)

O projeto adota **desacoplamento completo** entre `frontend/` e `backend/`:
- O **Backend (FastAPI)** expõe exclusivamente uma **API REST JSON** (`/api/v1/...`), sem servir HTML.
- O **Frontend (Bun + TypeScript)** atua como **BFF (Backend-for-Frontend)**: gerencia a sessão do navegador via cookie `HttpOnly; SameSite=Lax`, renderiza páginas HTML5 semânticas e fragmentos parciais para o **HTMX v4.0.2**, e consome a API REST do FastAPI enviando o token `Authorization: Bearer <jwt>`.

```mermaid
flowchart LR
    Browser["Browser (HTML5 + HTMX v4.0.2 + hx-live + DaisyUI v5)"]
    BFF["Frontend BFF (Bun v1.4.5 + TypeScript v7)"]
    API["Backend REST API (FastAPI 0.168.1 + Python 3.15)"]
    DB["Persistência (SQLite / PostgreSQL / NoCodeBackend Adapter)"]
    WA["Evolution API (WhatsApp)"]

    Browser <-->|"HTML / Fragmentos HTMX + Cookie HttpOnly"| BFF
    BFF <-->|"REST JSON (/api/v1/...) + Bearer JWT"| API
    API <-->|"Repository / Adapter Pattern"| DB
    API -->|"HTTP POST (Lembretes)"| WA
```

---

## 4. Estrutura de Pastas Alvo

Os arquivos HTML legados em `static/` serão removidos na fase de implementação, e os módulos Python da raiz serão reorganizados em `backend/app/`:

```text
health_hub/
├── health-hub-specs/                  # Especificações técnicas de baixo nível
│   ├── 00-overview-and-architecture.md
│   ├── 01-domain-and-database-spec.md
│   ├── 02-backend-rest-api-spec.md
│   ├── 03-frontend-bff-and-htmx4-spec.md
│   ├── 04-design-system-spec.md
│   └── 05-testing-and-migration-spec.md
├── backend/                           # Módulo Backend (FastAPI + Python)
│   ├── pyproject.toml
│   ├── .env.example
│   ├── app/
│   │   ├── main.py                    # Entrypoint FastAPI + lifespan (APScheduler + Seed)
│   │   ├── core/
│   │   │   ├── config.py              # Settings (DB, JWT, LGPD_FERNET_KEY, Evolution, NoCodeBackend)
│   │   │   ├── security.py            # bcrypt, JWT, dependências RBAC, gerador senha 12 chars
│   │   │   └── crypto.py              # Criptografia LGPD (Fernet) + mascaramento de logs
│   │   ├── db/
│   │   │   ├── engine.py              # Engine SQLAlchemy (SQLite/PostgreSQL)
│   │   │   ├── seed.py                # Seed idempotente: admin + 10 pacientes + consultas
│   │   │   └── repositories/          # Repository/Adapter Pattern
│   │   │       ├── base.py            # Protocol/Interface dos repositórios
│   │   │       ├── sqlalchemy_repo.py # Implementação SQLAlchemy (SQLite/Postgres)
│   │   │       └── nocode_repo.py     # Adapter HTTP para NoCodeBackend
│   │   ├── models/                    # Modelos SQLAlchemy 2.1
│   │   │   ├── user.py
│   │   │   ├── consulta.py
│   │   │   ├── solicitacao_horario.py
│   │   │   └── relatorio.py
│   │   ├── schemas/                   # Schemas Pydantic v2
│   │   ├── services/
│   │   │   ├── agendamento.py         # Regras de negócio (migrado de regras_agendamento.py)
│   │   │   ├── whatsapp.py            # Evolution API adapter (migrado de whatsapp_service.py)
│   │   │   ├── scheduler.py           # APScheduler job de lembretes
│   │   │   └── insights.py            # Agregações LGPD-safe para painel de insights
│   │   └── api/
│   │       └── v1/
│   │           ├── router.py
│   │           ├── auth.py
│   │           ├── paciente.py
│   │           ├── psicologo.py
│   │           └── meta.py
│   └── tests/                         # Suíte pytest (unit, integration, stress)
└── frontend/                          # Módulo Frontend BFF (Bun + TS + HTMX4 + DaisyUI)
    ├── package.json
    ├── tsconfig.json
    ├── src/
    │   ├── server.ts                  # Servidor HTTP Bun (rotas de página + parciais HTMX)
    │   ├── lib/
    │   │   ├── api-client.ts          # Cliente REST tipado para FastAPI
    │   │   └── session.ts             # Cookie HttpOnly/SameSite + validação de sessão
    │   ├── styles/
    │   │   └── app.css                # @import "tailwindcss"; @plugin "daisyui"; + tokens
    │   ├── views/
    │   │   ├── layouts/               # Base HTML5 semântica + Navbar + CDN HTMX 4.0.2
    │   │   ├── pages/                 # Home, Login, Painel Paciente, Painel Psicólogo (Home/Insights/Pacientes/Novo)
    │   │   └── partials/              # Fragmentos HTMX (calendário, modal sessão, tabela pacientes, relatório)
    │   └── public/                    # Assets compilados (app.css)
    └── tests/                         # Testes leves de render/BFF em Bun (opcional)
```
