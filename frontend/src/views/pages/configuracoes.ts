import { escapeHtml } from "../../lib/session";
import { NavItem, renderLayout } from "../layouts/base";

function psicologoTopNav(): NavItem[] {
  return [
    { label: "Home", href: "/painel-psicologo", active: false },
    { label: "Insights", href: "/painel-psicologo/insights", active: false },
    { label: "Pacientes", href: "/painel-psicologo/pacientes", active: false },
    { label: "Novo Paciente", href: "/painel-psicologo/novo-paciente", active: false },
  ];
}

function renderSettingsShell(opts: {
  title: string;
  user: any;
  active: "whatsapp" | "templates" | "perfil";
  feedback?: { type: "success" | "error"; text: string };
  body: string;
}): string {
  const linkStyle = (active: boolean) =>
    active
      ? "background-color: #16a34a; color: #ffffff;"
      : "color: #334155;";

  const content = `
    <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 1.5rem; align-items: start;">
      <div style="display: flex; flex-direction: column; gap: 1rem; grid-column: span 1;">
        <aside class="card bg-base-100 border border-base-300 shadow-sm" aria-label="Menu lateral de configurações">
          <div class="card-body p-3 space-y-1">
            <h2 style="font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.06em; font-weight: 700; color: #64748b; padding: 0.4rem 0.75rem;">
              Configurações
            </h2>
            <a href="/painel-psicologo/configuracoes/whatsapp"
               style="display: block; padding: 0.6rem 0.85rem; border-radius: 0.5rem; font-size: 0.875rem; font-weight: 500; text-decoration: none; ${linkStyle(opts.active === "whatsapp")}">
              Conexão WhatsApp
            </a>
            <a href="/painel-psicologo/configuracoes/templates"
               style="display: block; padding: 0.6rem 0.85rem; border-radius: 0.5rem; font-size: 0.875rem; font-weight: 500; text-decoration: none; ${linkStyle(opts.active === "templates")}">
              Templates
            </a>
            <a href="/painel-psicologo/configuracoes/perfil"
               style="display: block; padding: 0.6rem 0.85rem; border-radius: 0.5rem; font-size: 0.875rem; font-weight: 500; text-decoration: none; ${linkStyle(opts.active === "perfil")}">
              Perfil
            </a>
          </div>
        </aside>
        <a href="/painel-psicologo" class="btn btn-outline btn-sm">&larr; Voltar para a Home</a>
      </div>

      <section style="grid-column: span 3; min-width: 0;" class="space-y-4">
        ${
          opts.feedback
            ? `<div role="alert" class="alert ${opts.feedback.type === "error" ? "alert-error" : "alert-success"} text-sm">${escapeHtml(opts.feedback.text)}</div>`
            : ""
        }
        ${opts.body}
      </section>
    </div>
  `;

  return renderLayout({
    title: opts.title,
    user: opts.user,
    navItems: psicologoTopNav(),
    activeSettings: opts.active,
    content,
  });
}

export function renderConfigWhatsappPage(
  user: any,
  cfg: any,
  feedback?: { type: "success" | "error"; text: string }
): string {
  const evo = cfg?.evolution_status ?? { configurada: false, conectada: false, estado: "simulacao" };
  const body = `
    <header class="flex flex-wrap items-center justify-between gap-2">
      <div>
        <h1 class="text-2xl font-semibold text-slate-900">Conexão WhatsApp (Evolution API)</h1>
        <p class="text-sm text-slate-500">Configure a instância usada para enviar confirmações e lembretes automáticos.</p>
      </div>
      <div>
        ${
          evo.conectada
            ? `<span class="badge badge-success text-white">Conectada</span>`
            : evo.configurada
            ? `<span class="badge badge-warning">${escapeHtml(evo.estado)}</span>`
            : `<span class="badge badge-ghost">Modo Simulação</span>`
        }
      </div>
    </header>

    <article class="card bg-base-100 border border-base-300 shadow-sm">
      <div class="card-body space-y-4">
        <form method="post" action="/painel-psicologo/configuracoes/whatsapp" class="space-y-4">
          <div class="form-control">
            <label class="label py-1" for="evo-url"><span class="label-text text-xs font-semibold">URL da Evolution API</span></label>
            <input id="evo-url" name="evolution_api_url" type="url"
                   value="${escapeHtml(cfg?.evolution_api_url ?? "")}"
                   placeholder="https://sua-evolution-api.com"
                   class="input input-bordered input-sm w-full" />
          </div>
          <div class="form-control">
            <label class="label py-1" for="evo-inst"><span class="label-text text-xs font-semibold">Nome da Instância</span></label>
            <input id="evo-inst" name="evolution_instance" type="text"
                   value="${escapeHtml(cfg?.evolution_instance ?? "")}"
                   placeholder="healthhub"
                   class="input input-bordered input-sm w-full" />
          </div>
          <div class="form-control">
            <label class="label py-1" for="evo-key">
              <span class="label-text text-xs font-semibold">API Key ${cfg?.evolution_api_key_configurada ? "(já configurada — deixe em branco para manter)" : ""}</span>
            </label>
            <input id="evo-key" name="evolution_api_key" type="password"
                   placeholder="${cfg?.evolution_api_key_configurada ? "••••••••••••••••" : "Cole sua API Key"}"
                   class="input input-bordered input-sm w-full" />
          </div>
          <div class="flex flex-wrap gap-2 pt-2 border-t border-base-200">
            <button type="submit" class="btn btn-primary btn-sm">Salvar Configurações</button>
          </div>
        </form>

        <form method="post" action="/painel-psicologo/configuracoes/whatsapp/testar" class="pt-1">
          <button type="submit" class="btn btn-outline btn-sm">Testar Conexão</button>
        </form>
      </div>
    </article>

    <article class="card bg-base-100 border border-base-300 shadow-sm" style="background-color: #f0fdfa; border-color: #99f6e4;">
      <div class="card-body p-4 space-y-1.5 text-xs text-slate-700">
        <h3 class="font-semibold text-sm" style="color: #0f766e;">Confirmação Não Invasiva (Link de 1 Clique)</h3>
        <p>
          O Health Hub <strong>não lê as mensagens</strong> enviadas ou recebidas pelo psicólogo no WhatsApp.
          As mensagens de confirmação enviam um link assinado único (válido por 72h). Quando o paciente clica e confirma na página segura,
          apenas o status daquela consulta é alterado automaticamente para <strong>confirmada</strong>.
        </p>
        <p>
          <strong>Automação dupla ativa:</strong> 1 dia antes (pede confirmação com link) e 2 horas antes (apenas lembra da consulta).
        </p>
      </div>
    </article>
  `;

  return renderSettingsShell({
    title: "Configurações — WhatsApp",
    user,
    active: "whatsapp",
    feedback,
    body,
  });
}

export function renderConfigTemplatesPage(
  user: any,
  cfg: any,
  feedback?: { type: "success" | "error"; text: string }
): string {
  const body = `
    <header>
      <h1 class="text-2xl font-semibold text-slate-900">Templates de Relatório e Mensagens</h1>
      <p class="text-sm text-slate-500">Personalize o modelo padrão em Markdown e as mensagens curtas do WhatsApp.</p>
    </header>

    <article class="card bg-base-100 border border-base-300 shadow-sm">
      <div class="card-body space-y-5">
        <form method="post" action="/painel-psicologo/configuracoes/templates" class="space-y-5">
          <div class="form-control">
            <label class="label py-1" for="tpl-rel">
              <span class="label-text text-xs font-semibold">Template de Relatório Clínico (Markdown)</span>
            </label>
            <p class="text-xs text-slate-500 mb-1">
              Variáveis disponíveis: <code>{paciente_nome}</code>, <code>{data}</code>, <code>{psicologo_nome}</code>
            </p>
            <textarea id="tpl-rel" name="template_relatorio_md" rows="10"
                      class="textarea textarea-bordered font-mono text-xs w-full">${escapeHtml(cfg?.template_relatorio_md ?? "")}</textarea>
          </div>

          <div class="form-control">
            <label class="label py-1" for="tpl-prev">
              <span class="label-text text-xs font-semibold">Mensagem de Confirmação — Recorrência Prevista (Calendário)</span>
            </label>
            <p class="text-xs text-slate-500 mb-1">
              Variáveis disponíveis: <code>{paciente_nome}</code>, <code>{psicologo_nome}</code>, <code>{data}</code>, <code>{hora}</code>, <code>{link_confirmacao}</code>
            </p>
            <textarea id="tpl-prev" name="template_msg_confirmacao_prevista" rows="3"
                      class="textarea textarea-bordered text-xs w-full">${escapeHtml(cfg?.template_msg_confirmacao_prevista ?? "")}</textarea>
          </div>

          <div class="form-control">
            <label class="label py-1" for="tpl-1d">
              <span class="label-text text-xs font-semibold">Mensagem Automática — 1 Dia Antes (Confirmação)</span>
            </label>
            <textarea id="tpl-1d" name="template_msg_confirmacao_1d" rows="3"
                      class="textarea textarea-bordered text-xs w-full">${escapeHtml(cfg?.template_msg_confirmacao_1d ?? "")}</textarea>
          </div>

          <div class="form-control">
            <label class="label py-1" for="tpl-2h">
              <span class="label-text text-xs font-semibold">Mensagem Automática — 2 Horas Antes (Lembrete)</span>
            </label>
            <p class="text-xs text-slate-500 mb-1">
              Variáveis disponíveis: <code>{paciente_nome}</code>, <code>{psicologo_nome}</code>, <code>{data}</code>, <code>{hora}</code>
            </p>
            <textarea id="tpl-2h" name="template_msg_lembrete_2h" rows="3"
                      class="textarea textarea-bordered text-xs w-full">${escapeHtml(cfg?.template_msg_lembrete_2h ?? "")}</textarea>
          </div>

          <div class="flex flex-wrap gap-2 pt-2 border-t border-base-200">
            <button type="submit" class="btn btn-primary btn-sm">Salvar Templates</button>
          </div>
        </form>

        <form method="post" action="/painel-psicologo/configuracoes/templates"
              onsubmit="return confirm('Restaurar todos os templates para o padrão do sistema?');">
          <input type="hidden" name="restaurar_padroes" value="true" />
          <button type="submit" class="btn btn-outline btn-sm">Restaurar Padrões</button>
        </form>
      </div>
    </article>
  `;

  return renderSettingsShell({
    title: "Configurações — Templates",
    user,
    active: "templates",
    feedback,
    body,
  });
}

export function renderConfigPerfilPage(
  user: any,
  feedback?: { type: "success" | "error"; text: string }
): string {
  const body = `
    <header>
      <h1 class="text-2xl font-semibold text-slate-900">Perfil do Psicólogo</h1>
      <p class="text-sm text-slate-500">Atualize seus dados profissionais, fuso horário e senha de acesso.</p>
    </header>

    <article class="card bg-base-100 border border-base-300 shadow-sm">
      <div class="card-body space-y-4">
        <h2 class="text-base font-semibold text-slate-900">Dados do Perfil</h2>
        <form method="post" action="/painel-psicologo/configuracoes/perfil" class="space-y-4">
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div class="form-control">
              <label class="label py-1" for="pf-name"><span class="label-text text-xs font-semibold">Nome Completo</span></label>
              <input id="pf-name" name="full_name" type="text" required value="${escapeHtml(user?.full_name ?? "")}" class="input input-bordered input-sm w-full" />
            </div>
            <div class="form-control">
              <label class="label py-1" for="pf-age"><span class="label-text text-xs font-semibold">Idade</span></label>
              <input id="pf-age" name="age" type="number" min="18" max="120" required value="${escapeHtml(String(user?.age ?? 30))}" class="input input-bordered input-sm w-full" />
            </div>
            <div class="form-control">
              <label class="label py-1" for="pf-phone"><span class="label-text text-xs font-semibold">Telefone (E.164)</span></label>
              <input id="pf-phone" name="phone" type="text" required value="${escapeHtml(user?.phone ?? "")}" class="input input-bordered input-sm w-full" />
            </div>
            <div class="form-control">
              <label class="label py-1" for="pf-country"><span class="label-text text-xs font-semibold">País (ISO 2 letras)</span></label>
              <input id="pf-country" name="country" type="text" maxlength="2" required value="${escapeHtml(user?.country ?? "BR")}" class="input input-bordered input-sm w-full uppercase" />
            </div>
            <div class="form-control sm:col-span-2">
              <label class="label py-1" for="pf-tz"><span class="label-text text-xs font-semibold">Fuso Horário (IANA)</span></label>
              <input id="pf-tz" name="time_zone" type="text" required value="${escapeHtml(user?.time_zone ?? "America/Sao_Paulo")}" class="input input-bordered input-sm w-full" />
            </div>
          </div>
          <div class="flex justify-end pt-2 border-t border-base-200">
            <button type="submit" class="btn btn-primary btn-sm">Salvar Perfil</button>
          </div>
        </form>
      </div>
    </article>

    <article class="card bg-base-100 border border-base-300 shadow-sm">
      <div class="card-body space-y-4">
        <h2 class="text-base font-semibold text-slate-900">Alterar Senha</h2>
        <form method="post" action="/painel-psicologo/configuracoes/perfil/senha" class="space-y-3">
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div class="form-control">
              <label class="label py-1" for="pw-cur"><span class="label-text text-xs font-semibold">Senha Atual</span></label>
              <input id="pw-cur" name="current_password" type="password" required class="input input-bordered input-sm w-full" />
            </div>
            <div class="form-control">
              <label class="label py-1" for="pw-new"><span class="label-text text-xs font-semibold">Nova Senha (mín. 6 caracteres)</span></label>
              <input id="pw-new" name="new_password" type="password" minlength="6" required class="input input-bordered input-sm w-full" />
            </div>
          </div>
          <div class="flex justify-end pt-2 border-t border-base-200">
            <button type="submit" class="btn btn-outline btn-sm">Atualizar Senha</button>
          </div>
        </form>
      </div>
    </article>
  `;

  return renderSettingsShell({
    title: "Configurações — Perfil",
    user,
    active: "perfil",
    feedback,
    body,
  });
}
