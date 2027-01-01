import { escapeHtml } from "../../lib/session";

export interface NavItem {
  label: string;
  href: string;
  active?: boolean;
}

export function renderLayout(opts: {
  title: string;
  user?: { full_name: string; tipo: string; time_zone?: string } | null;
  navItems?: NavItem[];
  activeSettings?: "whatsapp" | "templates" | "perfil";
  content: string;
}): string {
  const navLinks = (opts.navItems ?? [])
    .map(
      (item) => `
      <li>
        <a href="${escapeHtml(item.href)}"
           ${item.active ? 'aria-current="page" class="hh-nav-active font-semibold"' : 'class="text-slate-600 hover:text-primary"'}>
          ${escapeHtml(item.label)}
        </a>
      </li>`
    )
    .join("");

  return `<!DOCTYPE html>
<html lang="pt-BR" data-theme="light">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>${escapeHtml(opts.title)} — Health Hub</title>
  <link rel="stylesheet" href="/public/app.css" />
  <style>
    :root {
      --color-primary: #0f766e;
      --color-primary-content: #ffffff;
      --color-secondary: #75310f;
      --color-accent: #ca815e;
      --hh-mint: #9af5ed;
    }
    body {
      background-color: #f4f8f7 !important;
      color: #0f172a !important;
    }
    .btn-primary {
      background-color: #0f766e !important;
      border-color: #0f766e !important;
      color: #ffffff !important;
    }
    .btn-primary:hover {
      background-color: #0b5c55 !important;
      border-color: #0b5c55 !important;
    }
    .btn-secondary-warm {
      background-color: #75310f !important;
      border-color: #75310f !important;
      color: #ffffff !important;
    }
    .btn-secondary-warm:hover {
      background-color: #5c250a !important;
    }
    .text-primary { color: #0f766e !important; }
    .border-l-primary { border-left-color: #0f766e !important; }
    .hh-cal-confirmada {
      background-color: #dcfce7 !important;
      border: 1px solid #16a34a !important;
      color: #14532d !important;
    }
    .hh-cal-pendente {
      background-color: #f3e8ff !important;
      border: 1px solid #9333ea !important;
      color: #3b0764 !important;
    }
    .hh-cal-realizada {
      background-color: #9af5ed !important;
      border: 1px solid #0f766e !important;
      color: #083b36 !important;
    }
    .hh-cal-cancelada {
      background-color: #f8ebe5 !important;
      border: 1px solid #ca815e !important;
      color: #75310f !important;
    }
    .hh-cal-projetada {
      background-color: #f0fdf4 !important;
      border: 1.5px dashed #16a34a !important;
      color: #14532d !important;
    }
    .hh-nav-active {
      background-color: #16a34a !important;
      border: 1px solid #15803d !important;
      color: #ffffff !important;
      border-radius: 0.5rem !important;
    }
    .hh-nav-active:hover {
      background-color: #15803d !important;
      border-color: #166534 !important;
      color: #ffffff !important;
    }
    .hh-markdown h1 { font-size: 1.5rem; font-weight: 700; margin: 1rem 0 0.5rem; color: #0f172a; }
    .hh-markdown h2 { font-size: 1.2rem; font-weight: 600; margin: 1rem 0 0.4rem; color: #0f766e; border-bottom: 1px solid #e2e8f0; padding-bottom: 0.2rem; }
    .hh-markdown h3 { font-size: 1.05rem; font-weight: 600; margin: 0.75rem 0 0.3rem; color: #1e293b; }
    .hh-markdown p { margin: 0.5rem 0; line-height: 1.65; color: #334155; }
    .hh-markdown ul { list-style-type: disc; padding-left: 1.5rem; margin: 0.5rem 0; color: #334155; }
    .hh-markdown ol { list-style-type: decimal; padding-left: 1.5rem; margin: 0.5rem 0; color: #334155; }
    .hh-markdown li { margin: 0.2rem 0; }
    .hh-markdown blockquote { border-left: 4px solid #0f766e; padding: 0.4rem 0.9rem; margin: 0.6rem 0; background-color: #f0fdfa; color: #134e4a; border-radius: 0 0.375rem 0.375rem 0; }
    .hh-markdown code { background-color: #f1f5f9; padding: 0.1rem 0.35rem; border-radius: 0.25rem; font-family: monospace; font-size: 0.875em; }
    .hh-markdown hr { border: 0; border-top: 1px solid #e2e8f0; margin: 1rem 0; }
    .print-only { display: none; }
    #hh-floating-tooltip {
      position: fixed;
      z-index: 9999;
      max-width: 340px;
      background-color: #0f172a;
      color: #f8fafc;
      padding: 0.75rem 0.9rem;
      border-radius: 0.6rem;
      border: 1px solid rgba(154, 245, 237, 0.35);
      box-shadow: 0 12px 28px rgba(15, 23, 42, 0.28);
      font-size: 0.75rem;
      line-height: 1.45;
      white-space: pre-wrap;
      pointer-events: none;
      display: none;
    }
    #settings-backdrop {
      position: fixed;
      inset: 0;
      background-color: rgba(15, 23, 42, 0.35);
      backdrop-filter: blur(2px);
      z-index: 60;
      display: none;
    }
    #settings-backdrop.open { display: block; }
    #settings-drawer {
      position: fixed;
      top: 0;
      right: 0;
      bottom: 0;
      width: 280px;
      max-width: 85vw;
      background-color: #ffffff;
      border-left: 1px solid #e2e8f0;
      box-shadow: -8px 0 30px rgba(15, 23, 42, 0.12);
      z-index: 70;
      transform: translateX(100%);
      transition: transform 0.22s ease;
      display: flex;
      flex-direction: column;
    }
    #settings-drawer.open { transform: translateX(0); }
    .hh-settings-link {
      display: flex;
      align-items: center;
      gap: 0.65rem;
      padding: 0.65rem 0.85rem;
      border-radius: 0.5rem;
      font-size: 0.875rem;
      font-weight: 500;
      color: #334155;
      text-decoration: none;
      transition: background-color 0.15s ease, color 0.15s ease;
    }
    .hh-settings-link:hover {
      background-color: #f0fdfa;
      color: #0f766e;
    }
    .hh-settings-link.active {
      background-color: #16a34a;
      color: #ffffff;
    }
    .hh-gear-btn {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      width: 2rem;
      height: 2rem;
      border-radius: 0.5rem;
      border: 1px solid #e2e8f0;
      background-color: #f8fafc;
      color: #334155;
      cursor: pointer;
      transition: background-color 0.15s ease, color 0.15s ease, border-color 0.15s ease;
    }
    .hh-gear-btn:hover {
      background-color: #f0fdfa;
      color: #0f766e;
      border-color: #99f6e4;
    }
    @media print {
      @page {
        size: A4;
        margin: 18mm 16mm;
      }
      header,
      nav,
      footer,
      dialog,
      .no-print,
      #settings-drawer,
      #settings-backdrop,
      #hh-floating-tooltip {
        display: none !important;
      }
      .print-only {
        display: block !important;
      }
      body {
        background: #ffffff !important;
        color: #111827 !important;
        font-size: 11pt !important;
        line-height: 1.55 !important;
      }
      main {
        max-width: 100% !important;
        padding: 0 !important;
        margin: 0 !important;
      }
      .hh-print-sheet {
        border: none !important;
        box-shadow: none !important;
        border-radius: 0 !important;
        background: #ffffff !important;
        padding: 0 !important;
        margin: 0 !important;
      }
      .hh-print-sheet .card-body {
        padding: 0 !important;
      }
    }
  </style>
  <script src="https://unpkg.com/htmx.org@4.0.2/dist/htmx.min.js"></script>
  <script src="https://unpkg.com/htmx.org@4.0.2/dist/ext/hx-live.min.js"></script>
</head>
<body class="min-h-screen bg-base-200 text-slate-900 flex flex-col" hx-ext="hx-live">
  <header class="bg-base-100 border-b border-base-300 sticky top-0 z-30 no-print">
    <nav class="navbar max-w-6xl mx-auto px-4 sm:px-6" aria-label="Navegação principal">
      <div class="navbar-start gap-2">
        <a href="/" class="text-lg font-bold tracking-tight text-primary flex items-center gap-2">
          <span class="inline-block w-2.5 h-2.5 rounded-full bg-primary"></span>
          Health Hub
        </a>
      </div>
      ${
        navLinks
          ? `<div class="navbar-center hidden md:flex"><ul class="menu menu-horizontal px-1 gap-1">${navLinks}</ul></div>`
          : ""
      }
      <div class="navbar-end gap-3">
        ${
          opts.user
            ? `
          <span class="hidden sm:inline text-xs text-slate-500">
            ${escapeHtml(opts.user.full_name)}
          </span>
          <span class="badge badge-outline badge-sm capitalize">${escapeHtml(opts.user.tipo)}</span>
          <form method="post" action="/auth/logout">
            <button type="submit" class="btn btn-ghost btn-sm text-slate-600">Sair</button>
          </form>
          ${
            opts.user.tipo === "psicologo"
              ? `
            <button type="button"
                    class="hh-gear-btn"
                    aria-label="Configurações"
                    title="Configurações"
                    onclick="toggleSettingsDrawer(true)">
              <svg xmlns="http://www.w3.org/2000/svg" width="17" height="17" viewBox="0 0 24 24"
                   fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"
                   aria-hidden="true">
                <circle cx="12" cy="12" r="3"></circle>
                <path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"></path>
              </svg>
            </button>`
              : ""
          }
        `
            : `<a href="/login" class="btn btn-primary btn-sm">Entrar</a>`
        }
      </div>
    </nav>
    ${
      navLinks
        ? `<nav class="md:hidden border-t border-base-200 px-4 py-1 overflow-x-auto" aria-label="Navegação móvel">
            <ul class="menu menu-horizontal menu-xs gap-1">${navLinks}</ul>
          </nav>`
        : ""
    }
  </header>

  <div id="toast-container" class="toast toast-top toast-end z-50 no-print" aria-live="polite"></div>

  <main class="flex-1 w-full max-w-6xl mx-auto px-4 sm:px-6 py-6">
    ${opts.content}
  </main>

  <dialog id="modal-root" class="modal no-print" aria-modal="true">
    <div id="modal-box" class="modal-box max-w-2xl bg-base-100"></div>
    <form method="dialog" class="modal-backdrop"><button>fechar</button></form>
  </dialog>

  ${
    opts.user?.tipo === "psicologo"
      ? `
    <div id="settings-backdrop" class="no-print" onclick="toggleSettingsDrawer(false)"></div>
    <aside id="settings-drawer" class="no-print" aria-label="Menu de configurações" aria-hidden="true">
      <div style="padding: 1rem 1.25rem; border-bottom: 1px solid #e2e8f0; display: flex; align-items: center; justify-content: space-between;">
        <h2 style="font-size: 1rem; font-weight: 700; color: #0f172a; margin: 0;">Configurações</h2>
        <button type="button" class="btn btn-ghost btn-xs btn-circle" aria-label="Fechar configurações" onclick="toggleSettingsDrawer(false)">✕</button>
      </div>
      <nav style="padding: 0.75rem; display: flex; flex-direction: column; gap: 0.35rem; flex: 1;">
        <a href="/painel-psicologo/configuracoes/whatsapp"
           class="hh-settings-link ${opts.activeSettings === "whatsapp" ? "active" : ""}">
          <span>Conexão WhatsApp</span>
        </a>
        <a href="/painel-psicologo/configuracoes/templates"
           class="hh-settings-link ${opts.activeSettings === "templates" ? "active" : ""}">
          <span>Templates</span>
        </a>
        <a href="/painel-psicologo/configuracoes/perfil"
           class="hh-settings-link ${opts.activeSettings === "perfil" ? "active" : ""}">
          <span>Perfil</span>
        </a>
      </nav>
      <div style="padding: 0.9rem 1.25rem; border-top: 1px solid #e2e8f0; font-size: 0.75rem; color: #64748b;">
        Health Hub &bull; Preferências do psicólogo
      </div>
    </aside>`
      : ""
  }

  <div id="hh-floating-tooltip" class="no-print" role="tooltip"></div>

  <footer class="footer footer-center p-4 text-xs text-slate-400 border-t border-base-300 bg-base-100 no-print">
    <p>Health Hub &copy; 2026 &mdash; Gestão clínica com conformidade LGPD</p>
  </footer>

  <script>
    function abrirModalCarregando() {
      const box = document.getElementById("modal-box");
      const dlg = document.getElementById("modal-root");
      if (box) {
        box.innerHTML = '<div class="py-8 text-center text-sm text-slate-600">Carregando...</div>';
      }
      if (dlg && !dlg.open) {
        dlg.showModal();
      }
    }

    function toggleSettingsDrawer(open) {
      const drawer = document.getElementById("settings-drawer");
      const backdrop = document.getElementById("settings-backdrop");
      if (!drawer || !backdrop) return;
      if (open) {
        drawer.classList.add("open");
        backdrop.classList.add("open");
        drawer.setAttribute("aria-hidden", "false");
      } else {
        drawer.classList.remove("open");
        backdrop.classList.remove("open");
        drawer.setAttribute("aria-hidden", "true");
      }
    }

    function mostrarPreviewMensagem(el) {
      const tip = document.getElementById("hh-floating-tooltip");
      if (!tip || !el) return;
      const msg = el.getAttribute("data-preview-msg");
      if (!msg) return;
      tip.textContent = "Mensagem padrão que será enviada:\\n\\n" + msg;
      tip.style.display = "block";
      const rect = el.getBoundingClientRect();
      const tipW = Math.min(340, tip.offsetWidth || 300);
      let left = rect.left + rect.width / 2 - tipW / 2;
      if (left < 12) left = 12;
      if (left + tipW > window.innerWidth - 12) left = window.innerWidth - tipW - 12;
      let top = rect.top - (tip.offsetHeight || 100) - 10;
      if (top < 12) top = rect.bottom + 10;
      tip.style.left = left + "px";
      tip.style.top = top + "px";
    }

    function ocultarPreviewMensagem() {
      const tip = document.getElementById("hh-floating-tooltip");
      if (tip) tip.style.display = "none";
    }

    document.addEventListener("keydown", function (evt) {
      if (evt.key === "Escape") {
        toggleSettingsDrawer(false);
        ocultarPreviewMensagem();
      }
    });

    document.addEventListener("click", function (evt) {
      const trigger = evt.target && evt.target.closest ? evt.target.closest('[hx-target="#modal-box"]') : null;
      if (trigger) {
        abrirModalCarregando();
      }
    });

    document.body.addEventListener("htmx:after:request", function (evt) {
      const target = evt.detail?.target;
      if (target && target.id === "modal-box") {
        const dlg = document.getElementById("modal-root");
        if (dlg && !dlg.open) dlg.showModal();
      }
    });
  </script>
</body>
</html>`;
}
