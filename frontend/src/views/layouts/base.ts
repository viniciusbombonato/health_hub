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
