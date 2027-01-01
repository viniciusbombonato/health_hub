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
  isLanding?: boolean;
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

  const headerHtml = opts.isLanding
    ? `
  <div class="hh-landing-nav-wrap no-print">
    <nav class="hh-landing-nav" aria-label="Navegação principal">
      <a href="/" class="text-base font-bold tracking-tight text-primary flex items-center gap-2" style="text-decoration: none;">
        <span style="display: inline-block; width: 10px; height: 10px; border-radius: 9999px; background: linear-gradient(135deg, #0f766e, #16a34a);"></span>
        Health Hub
      </a>
      <div class="hh-landing-links">
        <a href="#como-funciona" class="hh-landing-link">Como funciona</a>
        <a href="#recursos" class="hh-landing-link">Recursos</a>
        <a href="#privacidade" class="hh-landing-link">Privacidade</a>
      </div>
      <a href="/login" class="hh-clay-btn-primary hh-specular" style="padding: 0.48rem 1.15rem; font-size: 0.85rem;">
        Entrar
      </a>
    </nav>
  </div>`
    : `
  <header class="hh-glass-header sticky top-0 z-30 no-print">
    <nav class="navbar max-w-6xl mx-auto px-4 sm:px-6" aria-label="Navegação principal">
      <div class="navbar-start gap-2">
        <a href="/" class="text-lg font-bold tracking-tight text-primary flex items-center gap-2" style="text-decoration: none;">
          <span class="inline-block w-2.5 h-2.5 rounded-full" style="background: linear-gradient(135deg, #0f766e, #16a34a);"></span>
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
  </header>`;

  const mainClass = opts.isLanding
    ? "hh-main-stage flex-1 w-full"
    : "hh-main-stage flex-1 w-full max-w-6xl mx-auto px-4 sm:px-6 py-6";

  const landingScripts = opts.isLanding
    ? `
  <script defer src="https://cdn.jsdelivr.net/npm/gsap@3.12.7/dist/gsap.min.js"></script>
  <script defer src="https://cdn.jsdelivr.net/npm/gsap@3.12.7/dist/ScrollTrigger.min.js"></script>
  <script defer src="https://cdn.jsdelivr.net/npm/lenis@1.1.18/dist/lenis.min.js"></script>
  <script defer src="/public/landing.js"></script>`
    : "";

  return `<!DOCTYPE html>
<html lang="pt-BR" data-theme="light">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>${escapeHtml(opts.title)} — Health Hub</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet" />
  <link rel="stylesheet" href="/public/app.css" />
  <link rel="stylesheet" href="/public/design-system.css" />
  <script src="https://unpkg.com/htmx.org@4.0.2/dist/htmx.min.js"></script>
  <script src="https://unpkg.com/htmx.org@4.0.2/dist/ext/hx-live.min.js"></script>
</head>
<body class="min-h-screen flex flex-col" hx-ext="hx-live">
  ${headerHtml}

  <div id="toast-container" class="toast toast-top toast-end z-50 no-print" aria-live="polite"></div>

  <main class="${mainClass}">
    ${opts.content}
  </main>

  <dialog id="modal-root" class="modal no-print" aria-modal="true">
    <div id="modal-box" class="modal-box hh-glass-modal max-w-2xl"></div>
    <form method="dialog" class="modal-backdrop"><button>fechar</button></form>
  </dialog>

  ${
    opts.user?.tipo === "psicologo" && !opts.isLanding
      ? `
    <div id="settings-backdrop" class="no-print" onclick="toggleSettingsDrawer(false)"></div>
    <aside id="settings-drawer" class="hh-glass-drawer no-print" aria-label="Menu de configurações" aria-hidden="true">
      <div style="padding: 1rem 1.25rem; border-bottom: 1px solid rgba(15,23,42,0.08); display: flex; align-items: center; justify-content: space-between;">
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
      <div style="padding: 0.9rem 1.25rem; border-top: 1px solid rgba(15,23,42,0.08); font-size: 0.75rem; color: #64748b;">
        Health Hub &bull; Preferências do psicólogo
      </div>
    </aside>`
      : ""
  }

  <div id="hh-floating-tooltip" class="no-print" role="tooltip"></div>

  <footer class="footer footer-center p-5 text-xs text-slate-500 no-print" style="border-top: 1px solid rgba(15,23,42,0.08); background: rgba(255,255,255,0.62); backdrop-filter: blur(12px);">
    <p>Health Hub &copy; 2027 &mdash; Agendamento e gestão clínica com conformidade LGPD</p>
  </footer>

  <script defer src="/public/motion.js"></script>${landingScripts}
</body>
</html>`;
}
