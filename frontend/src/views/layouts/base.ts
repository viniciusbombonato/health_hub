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
           ${item.active ? 'aria-current="page" class="active font-semibold text-primary"' : 'class="text-slate-600 hover:text-primary"'}>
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
