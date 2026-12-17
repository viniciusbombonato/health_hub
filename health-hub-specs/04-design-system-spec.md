# System Design — Health Hub UI (Minimalista Clínico)

> **Base Técnica:** Tailwind CSS v4 + DaisyUI v5 (`@plugin "daisyui"`)  
> **Direção Estética:** Minimalismo clínico claro, calmo e acolhedor, com alta legibilidade e baixa densidade de informação na tela inicial.

---

## 1. Tema e Paleta de Cores (DaisyUI v5 CSS-First)

Configuração no `frontend/src/styles/app.css`:
```css
@import "tailwindcss";
@plugin "daisyui" {
  themes: light --default;
}

@theme {
  --font-sans: "Inter", system-ui, -apple-system, sans-serif;
}
```

### Tokens Semânticos
| Token / Papel | Cor Hex Sugerida | Uso |
| :--- | :--- | :--- |
| `--color-primary` | `#0F766E` (Teal clínico profundo) | CTAs principais, link do Google Meet, item ativo da navbar |
| `--color-primary-content` | `#FFFFFF` | Texto sobre botões primários |
| `--color-secondary` | `#475569` (Slate neutro) | Ações secundárias (editar, filtros) |
| `--color-base-100` | `#FFFFFF` | Cards, modais `<dialog>`, linhas de tabela |
| `--color-base-200` | `#F8FAFC` | Fundo geral da aplicação (off-white suave) |
| `--color-base-300` | `#E2E8F0` | Bordas sutis de cards e divisórias da agenda |
| `--color-success` | `#15803D` | Status `Confirmada` / `Realizada` |
| `--color-warning` | `#B45309` | Status `Aguardando Aprovação` |
| `--color-error` | `#B91C1C` | Status `Cancelada` / `Recusada` / ação cancelar |

---

## 2. Tipografia e Espaçamento

- **Fonte Principal:** `Inter` (pesos `400`, `500`, `600`, `700`), com `tabular-nums` para horários (`08:00`, `14:00`) e contadores de KPI.
- **Hierarquia:**
  - Título de página (`h1`): `text-2xl font-semibold tracking-tight text-slate-900`
  - Título de seção (`h2`): `text-lg font-medium text-slate-800`
  - Corpo / células: `text-sm text-slate-600`
- **Container & Respiração:** `max-w-6xl mx-auto px-4 sm:px-6 py-6` com `gap-6` entre blocos principais, evitando aglomeração de cards.

---

## 3. Inventário de Componentes UI (DaisyUI v5)

1. **Navbar Superior (`navbar bg-base-100 border-b border-base-300`):**
   - Altura fixa enxuta, marca à esquerda, links semânticos no centro (`aria-current="page"` no ativo), badge de papel (`Psicólogo` / `Paciente`) e botão `Sair` à direita.
2. **Banner de Próxima Reunião (Topo dos Painéis):**
   - Card limpo com borda esquerda `border-l-4 border-primary`, exibindo **Data**, **Hora**, e botão primário **Entrar no Google Meet** (`target="_blank" rel="noopener noreferrer"`).
   - Na Home do Psicólogo, **nenhum outro widget** compete com este banner acima da agenda semanal.
3. **Calendário Semanal (Psicólogo):**
   - Grid CSS de 5 colunas (`Segunda` a `Sexta`), linhas por hora cheia (`08:00` a `17:00`).
   - Cada consulta é um `<button>` semântico dentro da célula com cor de borda/badge conforme status (`badge-success`, `badge-warning`, `badge-error`).
4. **Modais (`<dialog class="modal">`):**
   - Pop-up de detalhes da sessão, formulário de reagendamento e visualizador de relatório criptografado. Sempre fecháveis via `Esc` ou botão `Fechar`.
5. **Tabela de Pacientes (`table table-zebra`):**
   - Colunas enxutas: Nome, País/Fuso, Plano & Horário Fixo, Status, Ações (`Editar`, `Relatório`).
6. **Feedback (`toast toast-top toast-end`):**
   - Alertas temporários para confirmação de ações HTMX (`HX-Trigger: showToast`).

---

## 4. Acessibilidade

- Contraste mínimo **WCAG AA (4.5:1)** em todos os textos e badges.
- Navegação completa por teclado (`Tab`, `Enter`, `Esc` em `<dialog>`).
- Uso de `aria-live="polite"` no container de toasts e `aria-busy` durante requisições HTMX (`htmx-indicator`).
