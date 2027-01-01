# Health Hub — Design System (`DESIGN_SYSTEM.md`)

> **Fonte única de verdade (*Design-Driven Document*)** para o redesign futuro da interface do Health Hub.  
> Este documento define a identidade visual, tokens, física de animações, bibliotecas de referência e plano de implementação em fases, **preservando a paleta de cores atual** para manter o tom acolhedor, sereno e profissional de um software de psicologia.

---

## 1. Visão e Duas Frentes de Experiência

A arquitetura visual do Health Hub é dividida em **duas frentes complementares**, unificadas pela mesma paleta e tipografia:

### Frente A — Landing Page do Produto (Estilo *Apple Showcase*)
Objetivo: encantar, transmitir credibilidade clínica e apresentar o produto com acabamento *premium*.
- **Linguagem visual:** Inspirada nas páginas de produto da Apple, combinando **Liquid Glass** (refração suave, borda especular de `1px`, transparência controlada), amplo respiro (*whitespace*) e tipografia expressiva de alto contraste.
- **Animações e interações:**
  - **Scrollytelling & Text Reveal:** Frases de destaque que ganham opacidade e nitidez progressivamente conforme o scroll (`ScrollTrigger` + `scrub`).
  - **Hero Parallax & Sticky Sections:** Mockups do painel clínico permanecem fixos (`position: sticky`) ou deslocam-se em camadas de profundidade enquanto benefícios e capturas deslizam ao redor.
  - **Luz Especular Reativa:** Cards de destaque e CTAs primários possuem borda especular fina e brilho radial sutil (*spotlight*) que acompanha suavemente o cursor.
- **Tom de marca:** Calmo, humano e acolhedor — nunca agressivo, *neon*, gamer ou de estética cripto.

### Frente B — Aplicação Interna / Web App (Usabilidade e Responsividade)
Objetivo: ser uma ferramenta de trabalho diária **bonita e refinada, mas extremamente limpa, rápida e livre de poluição visual**.
- **Linguagem visual:** Híbrido equilibrado de **Soft Claymorphism** + **Liquid Glass**.
  - **Soft Claymorphism (sutil):** Em elementos de toque/ação, cards de resumo rápido (ex.: *"Próxima Consulta"*), botões principais e badges de status. Cantos arredondados generosos, volume suave e sombras macias — sem exageros nem aparência infantilizada.
  - **Liquid Glass:** Na navegação superior/lateral, cabeçalhos `sticky`, modais e menus flutuantes de ação rápida, usando `backdrop-filter: blur(...)`, transparência controlada e borda especular fina (`1px`).
- **Animações e transições (Spring Physics):**
  - **Transições de Área (Home ↔ Pacientes ↔ Insights ↔ Configurações):** Uso de *layout morphing* (`layoutId` para abas ativas e filtros) e física de mola (*spring physics*) com leve deslocamento + fade + elasticidade controlada.
  - **Zoom Transitions:** Ao clicar em um card de paciente, consulta ou relatório, o elemento expande-se contextualmente ou desliza com continuidade espacial.
- **Regra de Ouro (Desktop e Mobile):** Não adicionar efeitos 3D pesados, parallax ou animações contínuas dentro de **formulários longos, tabelas de pacientes, calendário denso ou editor de anotações clínicas Markdown**. O foco no app é conforto visual e zero distração.

---

## 2. Tokens de Design (CSS Variables & Mapeamento Tailwind)

A paleta atual do Health Hub é preservada integralmente como núcleo cromático:

```css
:root {
  /* === Paleta Base (Preservada) === */
  --hh-primary: #0f766e;          /* Verde-petróleo clínico (ações principais, confiança) */
  --hh-primary-hover: #0b5c55;
  --hh-primary-soft: #f0fdfa;     /* Fundo suave de destaque */
  --hh-primary-active: #16a34a;   /* Destaque de aba selecionada / confirmação */
  --hh-secondary: #75310f;        /* Terracota profundo (contraste quente, alertas suaves) */
  --hh-accent: #ca815e;           /* Terracota claro (detalhes, cancelamentos suaves) */
  --hh-mint: #9af5ed;             /* Menta luminoso (reflexos sutis e sessões realizadas) */

  /* Neutros e Superfícies */
  --hh-bg: #f4f8f7;
  --hh-surface: #ffffff;
  --hh-surface-muted: #f8fafc;
  --hh-text: #0f172a;
  --hh-text-muted: #475569;
  --hh-border: rgba(15, 23, 42, 0.08);

  /* Semânticos */
  --hh-success: #16a34a;
  --hh-warning: #d97706;
  --hh-pending: #9333ea;
  --hh-danger: #dc2626;

  /* === Raios de Borda (Border Radius) === */
  --hh-radius-xs: 0.5rem;         /* 8px — badges, chips, tags */
  --hh-radius-sm: 0.75rem;        /* 12px — inputs, botões compactos */
  --hh-radius-md: 1rem;           /* 16px — cards internos, células de destaque */
  --hh-radius-lg: 1.5rem;         /* 24px — modais, cards de resumo Clay */
  --hh-radius-xl: 2rem;           /* 32px — showcases da Landing Page */
  --hh-radius-pill: 9999px;       /* pílulas de navegação e CTAs */

  /* === Soft Claymorphism (Elevação Macia) === */
  --hh-clay-shadow-card:
    0 12px 28px -10px rgba(15, 118, 110, 0.14),
    0 4px 10px -4px rgba(15, 23, 42, 0.06),
    inset 0 2px 0 rgba(255, 255, 255, 0.85),
    inset 0 -2px 6px rgba(15, 118, 110, 0.06);

  --hh-clay-shadow-button:
    0 8px 18px -6px rgba(15, 118, 110, 0.38),
    inset 0 2px 0 rgba(255, 255, 255, 0.32),
    inset 0 -2px 4px rgba(0, 0, 0, 0.14);

  --hh-clay-shadow-pressed:
    0 2px 6px rgba(15, 118, 110, 0.22),
    inset 0 3px 6px rgba(0, 0, 0, 0.12);

  /* === Liquid Glass (Vidro Lapidado) === */
  --hh-glass-bg-light: rgba(255, 255, 255, 0.72);
  --hh-glass-bg-strong: rgba(255, 255, 255, 0.84);
  --hh-glass-bg-dark: rgba(15, 23, 42, 0.62);
  --hh-glass-blur-sm: blur(12px) saturate(140%);
  --hh-glass-blur-md: blur(18px) saturate(160%);
  --hh-glass-blur-lg: blur(26px) saturate(180%);
  --hh-glass-border: 1px solid rgba(255, 255, 255, 0.65);
  --hh-glass-border-specular: 1px solid rgba(154, 245, 237, 0.45);
  --hh-glass-shadow:
    0 10px 30px -12px rgba(15, 23, 42, 0.12),
    inset 0 1px 0 rgba(255, 255, 255, 0.8);
}
```

### Mapeamento sugerido no Tailwind v4 (`@theme`)
```css
@theme {
  --color-hh-primary: var(--hh-primary);
  --color-hh-secondary: var(--hh-secondary);
  --color-hh-accent: var(--hh-accent);
  --color-hh-mint: var(--hh-mint);
  --color-hh-bg: var(--hh-bg);
  --radius-clay: var(--hh-radius-lg);
  --shadow-clay: var(--hh-clay-shadow-card);
}
```

### Classes utilitárias base
- `.hh-glass-nav`: `background: var(--hh-glass-bg-light); backdrop-filter: var(--hh-glass-blur-md); border-bottom: var(--hh-glass-border); box-shadow: var(--hh-glass-shadow);`
- `.hh-clay-card`: `background: linear-gradient(145deg, #ffffff 0%, #f7fbfa 100%); border-radius: var(--hh-radius-lg); box-shadow: var(--hh-clay-shadow-card); border: 1px solid rgba(255, 255, 255, 0.9);`
- `.hh-specular-edge`: borda de `1px` com gradiente sutil (`rgba(255,255,255,0.8)` → `rgba(154,245,237,0.45)` → `rgba(255,255,255,0.2)`).

---

## 3. Especificação de Física (Motion Guidelines)

As animações seguem **física de mola (spring physics)** inspirada no macOS/iOS, evitando *easings* lineares ou quiques excessivos.

| Interação | Tipo | `stiffness` | `damping` | `mass` | Observações |
|---|---|---:|---:|---:|---|
| **Transição de Área (rotas / abas)** | Spring suave | `260` | `28` | `0.9` | Fade + `translateY(10px → 0)` (<= 320ms percebidos) |
| **Layout Morphing (`layoutId` na Navbar)** | Spring tátil | `380` | `32` | `0.8` | Pílula verde ativa desliza entre itens |
| **Abertura de Modal / Drawer Lateral** | Spring controlada | `320` | `30` | `0.9` | `scale(0.96 → 1)` + backdrop blur progressivo |
| **Zoom Transition (Card → Prontuário)** | Spring orgânica | `240` | `26` | `1.0` | Expansão contínua do card de consulta/paciente |
| **Microinteração de Botão (Hover / Press)** | Spring rápida | `450` | `26` | `0.6` | `scale(1.015)` no hover, `scale(0.97)` no press |
| **Tooltip / Preview de Mensagem** | Spring discreta | `420` | `34` | `0.7` | Fade + `translateY(4px → 0)` sem atraso perceptível |
| **Scrollytelling / Text Reveal (Landing)** | Scroll-linked (`scrub`) | — | — | — | `scrub: 0.6`, opacidade `0.15 → 1`, `y: 24 → 0` |

---

## 4. Repositórios e Bibliotecas Open-Source de Referência

1. **Animações com Física de Mola e Transições de Área (App Interno):**
   - [`motiondivision/motion`](https://github.com/motiondivision/motion) (antigo Framer Motion): base para *layout morphing* (`layoutId`), `AnimatePresence` para transições de rota e `transition={{ type: "spring", ... }}`.
   - [`pmndrs/react-spring`](https://github.com/pmndrs/react-spring): alternativa puramente baseada em física natural (massa, tensão e fricção).
2. **Animações de Scroll / Scrollytelling (Landing Page):**
   - [`greensock/GSAP`](https://github.com/greensock/GSAP) (com `ScrollTrigger`): padrão da indústria para *Text Reveal*, seções *sticky* e parallax amarrado ao scroll.
   - [`darkroomengineering/lenis`](https://github.com/darkroomengineering/lenis): *smooth scroll* fluido e amanteigado típico das páginas da Apple.
3. **Efeitos de Vidro, Refração e Componentes Modernos (Clay / Glass):**
   - [`rdev/liquid-glass-react`](https://github.com/rdev/liquid-glass-react) e padrões de `apple liquid glass css`: referência para refração, bordas especulares e performance de `backdrop-filter`.
   - [`shadcn-ui/ui`](https://github.com/shadcn-ui/ui): base acessível para modais, calendários, inputs, switches e tabelas, estilizada com os tokens Claymorphism e Liquid Glass do Health Hub.
   - [`magicuidesign/magicui`](https://github.com/magicuidesign/magicui) e componentes no estilo `aceternity-ui` / `bento-grid`: referência para *border beam*, *spotlight* reativo ao cursor e grades editoriais da Landing Page.

---

## 5. Guia de Componentes Separado (Landing Page vs. App Interno)

| Componente | Frente A: Landing Page (Apple Showcase) | Frente B: App Interno (Web App Clínico) |
|---|---|---|
| **Navegação** | Barra flutuante `sticky` em **Liquid Glass** (pílula centralizada), borda especular fina e CTA principal em destaque. | Navbar `sticky` em **Liquid Glass** com indicador ativo (`layoutId`) em verde (`#16a34a`) + texto branco. Menu lateral de Configurações em drawer translúcido. |
| **Cards** | Seções *Bento Grid* com amplo respiro, luz especular reativa ao mouse (*spotlight*) e profundidade em camadas no scroll. | Cards de resumo rápido (ex.: *Próxima Reunião*, metas em Insights) em **Soft Claymorphism**; cards de formulários e tabelas em superfície branca plana e limpa (`border-slate-200`). |
| **Botões** | CTAs grandes em formato pílula com brilho especular sutil e elevação macia no hover. | Botões primários em **Clay sutil** (`--hh-clay-shadow-button`); ações secundárias e de tabela em estilo `outline`/`ghost` limpo. |
| **Modais & Pop-ups** | Não prioritários (foco em fluxo vertical de leitura e scroll). | Superfície em **Liquid Glass** denso (`rgba(255,255,255,0.92)` + `blur(20px)`), borda especular `1px`, abertura com *spring physics* e backdrop escurecido com leve desfoque. |
| **Inputs & Formulários** | Campo de contato simples (se houver) com borda especular no foco. | **Zero distração:** inputs nítidos com fundo sólido branco, anel de foco verde-petróleo (`#0f766e`), labels claros e sem sombras 3D pesadas. |
| **Agenda Semanal & Tabelas** | Mockup visual interativo em seção *sticky* com parallax sutil. | Alta legibilidade: células com contraste forte, cores de status suaves (confirmada, recorrente prevista, pendente, realizada, cancelada) e preview de mensagem flutuante instantâneo. |

---

## 6. Checklist de Acessibilidade e Performance

- [ ] **Contraste WCAG AA (≥ 4.5:1):** Todo texto sobre superfícies **Liquid Glass** deve manter contraste mínimo usando `rgba(255,255,255,0.82)` ou superior (ou fallback sólido se o fundo tiver elementos coloridos).
- [ ] **Suporte a `prefers-reduced-motion`:**
  ```css
  @media (prefers-reduced-motion: reduce) {
    *, *::before, *::after {
      animation-duration: 0.01ms !important;
      animation-iteration-count: 1 !important;
      transition-duration: 0.01ms !important;
      scroll-behavior: auto !important;
    }
  }
  ```
- [ ] **Fallback para `backdrop-filter`:** Usar `@supports not (backdrop-filter: blur(12px))` com `background-color: rgba(255, 255, 255, 0.96)`.
- [ ] **Performance em celulares simples:** Limitar `blur` simultâneo a no máximo **2 camadas visíveis** na mesma viewport (ex.: navbar + modal aberto). Evitar `filter: blur(...)` em itens de lista repetidos ou células da agenda.
- [ ] **Propriedades aceleradas por GPU:** Animar apenas `transform` e `opacity` (nunca `width`, `height`, `top`, `left` ou `box-shadow` contínuos em loop).
- [ ] **Navegação por teclado e leitores de tela:** Foco visível (`:focus-visible`) em todos os controles, `aria-current="page"` em abas ativas, `role="dialog"` / `aria-modal="true"` em modais e fechamento via tecla `Escape`.
- [ ] **Impressão clínica (`@media print`):** Desabilitar completamente sombras Clay, `backdrop-filter`, navegação e animações ao imprimir relatórios em A4.

---

## 7. Plano de Implementação Faseado

### Fase 1 — Tokens e Base Visual
- Consolidar todas as CSS variables (`--hh-*`) em um arquivo único de tokens e mapear no Tailwind.
- Garantir fallbacks de `backdrop-filter` e regras globais de `prefers-reduced-motion`.
- Padronizar tipografia (`Inter` ou fonte geométrica limpa com `tabular-nums` para datas/horários/KPIs).

### Fase 2 — Navegação e Transições
- Aplicar **Liquid Glass** na navbar superior e no drawer lateral de Configurações.
- Implementar `layout morphing` na aba ativa e transições suaves (*spring physics*) entre Home, Insights, Pacientes e Configurações.

### Fase 3 — Componentes do App Interno
- Evoluir cards de resumo (*Próxima Reunião*, KPIs/metas em Insights) e CTAs principais com **Soft Claymorphism** sutil.
- Refinar modais de consulta, confirmação e relatórios com vidro lapidado e transições contextuais.
- Manter formulários longos, tabelas e o editor Markdown planos e livres de distrações.

### Fase 4 — Landing Page (Apple Showcase)
- Integrar `lenis` para *smooth scroll* e `GSAP` + `ScrollTrigger` para *Text Reveal* e seções *sticky*.
- Construir *Hero Parallax* com mockup do app e *Bento Grid* de benefícios com *spotlight* / luz especular reativa.
- Auditar Core Web Vitals (LCP, CLS, INP) e performance em dispositivos móveis intermediários.
