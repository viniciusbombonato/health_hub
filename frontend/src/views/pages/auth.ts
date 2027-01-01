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
          Pacientes acompanham sua próxima sessão e horário fixo no próprio fuso horário.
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

export function renderConfirmarConsultaPublicPage(opts: {
  token?: string;
  data?: {
    paciente_nome: string;
    psicologo_nome: string;
    data_hora_inicio: string;
    time_zone: string;
    status: string;
    pode_confirmar?: boolean;
  };
  confirmada?: boolean;
  errorMsg?: string;
}): string {
  const fmtDataHora = (iso: string, tz: string) => {
    const dt = new Date(iso);
    const data = new Intl.DateTimeFormat("pt-BR", {
      timeZone: tz,
      day: "2-digit",
      month: "2-digit",
      year: "numeric",
    }).format(dt);
    const hora = new Intl.DateTimeFormat("pt-BR", {
      timeZone: tz,
      hour: "2-digit",
      minute: "2-digit",
    }).format(dt);
    return { data, hora };
  };

  let bodyHtml = "";
  if (opts.errorMsg) {
    bodyHtml = `
      <div role="alert" class="alert alert-error text-sm">${escapeHtml(opts.errorMsg)}</div>
      <p class="text-xs text-slate-500">Se precisar de ajuda, entre em contato diretamente com seu psicólogo.</p>
    `;
  } else if (opts.data) {
    const tz = opts.data.time_zone || "America/Sao_Paulo";
    const f = fmtDataHora(opts.data.data_hora_inicio, tz);
    if (opts.confirmada || opts.data.status === "confirmada") {
      bodyHtml = `
        <div role="status" class="p-4 rounded-lg text-sm" style="background-color: #dcfce7; border: 1px solid #86efac; color: #14532d;">
          <strong>Presença confirmada com sucesso!</strong>
          <p class="mt-1">Sua sessão está garantida na agenda.</p>
        </div>
        <div class="bg-base-200 rounded-lg p-4 text-sm space-y-1">
          <p><strong>Paciente:</strong> ${escapeHtml(opts.data.paciente_nome)}</p>
          <p><strong>Psicólogo(a):</strong> ${escapeHtml(opts.data.psicologo_nome)}</p>
          <p><strong>Data:</strong> ${escapeHtml(f.data)} às ${escapeHtml(f.hora)} (${escapeHtml(tz)})</p>
        </div>
      `;
    } else if (opts.data.pode_confirmar) {
      bodyHtml = `
        <p class="text-sm text-slate-600">
          Olá, <strong>${escapeHtml(opts.data.paciente_nome)}</strong>! Confirme sua presença na sessão abaixo com apenas um clique:
        </p>
        <div class="bg-base-200 rounded-lg p-4 text-sm space-y-1">
          <p><strong>Psicólogo(a):</strong> ${escapeHtml(opts.data.psicologo_nome)}</p>
          <p><strong>Data:</strong> ${escapeHtml(f.data)}</p>
          <p><strong>Horário:</strong> ${escapeHtml(f.hora)} (${escapeHtml(tz)})</p>
        </div>
        <form method="post" action="/confirmar-consulta">
          <input type="hidden" name="token" value="${escapeHtml(opts.token ?? "")}" />
          <button type="submit" class="btn btn-success w-full text-white">Confirmar minha presença</button>
        </form>
        <p class="text-xs text-slate-400 text-center">
          Este link confirma apenas esta consulta, preservando sua privacidade sem ler suas conversas.
        </p>
      `;
    } else {
      bodyHtml = `
        <div role="alert" class="alert alert-warning text-sm">
          Esta consulta já está com status <strong>${escapeHtml(opts.data.status)}</strong> e não pode mais ser confirmada por este link.
        </div>
      `;
    }
  }

  return renderLayout({
    title: "Confirmar Presença",
    content: `
      <section class="max-w-md mx-auto py-10">
        <article class="card bg-base-100 border border-base-300 shadow-sm">
          <div class="card-body space-y-4">
            <header>
              <span class="badge badge-outline badge-xs text-primary">Confirmação Rápida</span>
              <h1 class="text-xl font-semibold text-slate-900 mt-1">Confirmação de Sessão</h1>
            </header>
            ${bodyHtml}
          </div>
        </article>
      </section>
    `,
  });
}
