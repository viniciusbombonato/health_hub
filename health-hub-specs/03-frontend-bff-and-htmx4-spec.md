# Especificação do Frontend BFF (Bun v1.4.5 + TypeScript v7 + HTMX v4.0.2 + hx-live)

---

## 1. Papel do Servidor BFF em Bun + TypeScript

O servidor Bun (`frontend/src/server.ts`) é o único ponto de entrada para o navegador:
1. **Gestão de Sessão Segura:**
   - Ao receber `POST /auth/login` do formulário HTML, o BFF chama `POST /api/v1/auth/login` no FastAPI.
   - Recebe o JWT e o armazena em cookie `HttpOnly; SameSite=Lax; Path=/` (assinado ou cifrado no BFF, nunca exposto em `localStorage`).
   - Em todas as requisições autenticadas, o BFF lê o cookie e injeta `Authorization: Bearer <jwt>` nas chamadas `fetch()` para o FastAPI.
2. **Renderização Semântica HTML5 + Parciais HTMX:**
   - Rotas de página inteira (`/`, `/login`, `/painel-paciente`, `/painel-psicologo`, `/painel-psicologo/insights`, `/painel-psicologo/pacientes`, `/painel-psicologo/novo-paciente`) retornam documento HTML5 completo.
   - Rotas `/partials/...` retornam fragmentos HTML enxutos para swap via HTMX v4.

---

## 2. Adaptações Obrigatórias para HTMX v4.0.2 & `hx-live`

Carregamento via CDN no `<head>` do layout base:
```html
<script src="https://unpkg.com/htmx.org@4.0.2/dist/htmx.min.js"></script>
<script src="https://unpkg.com/htmx.org@4.0.2/dist/ext/hx-live.min.js"></script>
```

### Breaking Changes do HTMX 4.x (vs 2.x) a Respeitar
1. **Herança Explícita (`:inherited`):** atributos não herdam automaticamente na árvore DOM. Usar `hx-target:inherited`, `hx-confirm:inherited` ou `hx-headers:inherited` quando necessário.
2. **Respostas de Erro (`4xx`/`5xx`) fazem Swap por Padrão:** o BFF deve retornar fragmentos de alerta DaisyUI formatados para `400`/`422`/`403` (ou configurar `htmx-target` de erro / `HX-Retarget` para `#toast-container`).
3. **Eventos Normalizados (`htmx:phase:action`):** usar `htmx:after:request`, `htmx:response:error`, nunca `htmx:afterRequest`.
4. **`hx-delete` não inclui inputs de formulário:** adicionar `hx-include="closest form"` quando necessário.
5. **Modificadores com Seletor entre Aspas Simples:** ex: `hx-trigger="keyup changed delay:300ms from:'closest form'"`.
6. **Sem Cache de Histórico em LocalStorage:** navegação de volta faz fetch limpo no servidor BFF (melhor alinhamento com LGPD, evitando dados sensíveis em `localStorage`).

### Hierarquia de Reatividade (`hx-live`)
1. **HTML nativo primeiro:** modais usam `<dialog class="modal">` nativo com `showModal()` / `close()`.
2. **CSS segundo:** estados visuais via DaisyUI (`badge`, `tabs`, `collapse`).
3. **`hx-live` quando necessário:**
   - Copiar mensagem de boas-vindas com senha de 12 dígitos no cadastro de novo paciente (`navigator.clipboard.writeText(...)` + feedback `:text` via `data.copied = true`).
   - Feedback instantâneo de filtros e contadores reativos sem estado JS global.

---

## 3. Estrutura Semântica HTML5 e Fluxos de Tela

### 3.1 Painel do Paciente (`/painel-paciente`)
- **`<header>` + `<nav class="navbar">`:** marca Health Hub, nome do paciente, fuso horário atual e botão Sair.
- **`<main>`:**
  - **Seção Hero — Próxima Sessão (`<section aria-labelledby="next-session-heading">`):**
    - Data, horário (no fuso do paciente), psicólogo responsável e **botão/link direto do Google Meet** em destaque no topo.
    - Ações logo abaixo: **Remarcar Sessão** (abre `<dialog>` com slots disponíveis) e **Cancelar Sessão** (com confirmação).
  - **Seção Status & Horário Fixo (`<section>`):**
    - Cards minimalistas (`stat` do DaisyUI): Total de Consultas, Plano (`Semanal` / `Quinzenal`), Horário Fixo atual.
    - Abaixo do Horário Fixo: botão **Remarcar Horário Fixo** (abre `<dialog>` informando que a alteração depende de aprovação do psicólogo).

### 3.2 Painel do Psicólogo (`/painel-psicologo`)
- **`<header>` + `<nav class="navbar">` fixa no topo:**
  - Links de navegação: **Home (Agenda)** | **Insights** | **Pacientes** | **Novo Paciente** | Sair.
- **Aba 1 — Home (`/painel-psicologo`):**
  - **Topo (logo abaixo da navbar):** **exclusivamente** o card da próxima reunião (Link do Google Meet, Data e Hora, nome do paciente) — zero poluição visual.
  - **Corpo principal:** **Calendário Semanal** (Segunda a Sexta, 08:00–17:00) exibindo todas as sessões da semana com badges de status (`Confirmada`, `Aguardando Aprovação`, `Cancelada`).
  - **Interação:** clicar em qualquer sessão abre um **`<dialog class="modal">`** (pop-up) carregado via `hx-get="/partials/psicologo/consulta/{id}"` com dados do cliente/sessão e botões para **Aprovar/Recusar** (se pendente), **Alterar Data/Hora** ou **Cancelar Sessão**.
- **Aba 2 — Insights (`/painel-psicologo/insights`):**
  - Cards dedicados de métricas: Atendimentos na semana, Pacientes ativos, **Quantidade de países diferentes atendidos**, Taxa de comparecimento, Taxa de cancelamento, Distribuição por país e Horários de pico.
- **Aba 3 — Pacientes (`/painel-psicologo/pacientes`):**
  - Barra de busca em tempo real (`hx-get="/partials/psicologo/pacientes"` com debounce) por nome/status.
  - `<table>` semântica listando todos os pacientes do psicólogo.
  - Cada linha permite:
    - **Editar facilmente** (modal/inline para telefone, horário fixo, plano, sessão específica).
    - **Gerar Relatório** (abre `<dialog>` / view dedicada exibindo resumo de sessões + notas clínicas criptografadas no DB + opção de adicionar nova nota + botão **Exportar / Imprimir PDF**).
- **Aba 4 — Novo Paciente (`/painel-psicologo/novo-paciente`):**
  - Formulário semântico para cadastrar paciente (nome, idade, país, fuso, telefone E.164, plano semanal/quinzenal, dia/horário fixo).
  - Ao submeter via HTMX, exibe card de sucesso com o **login gerado**, a **senha aleatória de 12 dígitos** e um botão **"Copiar mensagem de acesso"** (via `hx-live`) contendo texto pronto para enviar ao paciente pelo WhatsApp explicando como acessar o sistema.
