import { escapeHtml } from "../../lib/session";
import { renderLayout } from "../layouts/base";

export function renderHomePage(): string {
  return renderLayout({
    title: "Início",
    content: `
      <section class="py-12 md:py-20 text-center max-w-3xl mx-auto space-y-6">
        <span class="badge badge-outline text-primary border-primary/40 px-3 py-3">
          Atendimento Psicológico Online &amp; Internacional
        </span>
        <h1 class="text-3xl md:text-4xl font-semibold tracking-tight text-slate-900">
          Sua agenda clínica organizada com calma, clareza e privacidade.
        </h1>
        <p class="text-base text-slate-600 leading-relaxed">
          Pacientes acompanham sua próxima sessão, link do Google Meet e horário fixo no próprio fuso horário.
          Psicólogos gerenciam agenda semanal, pacientes, relatórios protegidos pela LGPD e insights em um único lugar.
        </p>
        <div class="flex justify-center gap-3 pt-2">
          <a href="/login" class="btn btn-primary px-6">Acessar Painel</a>
        </div>
      </section>
    `,
  });
}

export function renderLoginPage(errorMsg?: string): string {
  return renderLayout({
    title: "Entrar",
    content: `
      <section class="max-w-md mx-auto py-10">
        <article class="card bg-base-100 border border-base-300 shadow-sm">
          <div class="card-body space-y-4">
            <header>
              <h1 class="text-xl font-semibold text-slate-900">Entrar no Health Hub</h1>
              <p class="text-sm text-slate-500">Informe seu usuário e senha para acessar seu painel.</p>
            </header>

            ${
              errorMsg
                ? `<div role="alert" class="alert alert-error text-sm py-2.5">${escapeHtml(errorMsg)}</div>`
                : ""
            }

            <form method="post" action="/auth/login" class="space-y-4">
              <div class="form-control">
                <label class="label" for="username"><span class="label-text font-medium">Usuário</span></label>
                <input id="username" name="username" type="text" required autocomplete="username"
                       placeholder="ex: admin ou ana.silva"
                       class="input input-bordered w-full" />
              </div>
              <div class="form-control">
                <label class="label" for="password"><span class="label-text font-medium">Senha</span></label>
                <input id="password" name="password" type="password" required autocomplete="current-password"
                       class="input input-bordered w-full" />
              </div>
              <button type="submit" class="btn btn-primary w-full">Entrar</button>
            </form>
          </div>
        </article>
      </section>
    `,
  });
}
