import { escapeHtml } from "../../lib/session";
import { NavItem, renderLayout } from "../layouts/base";

const DIAS_SEMANA_CURTO = ["Seg", "Ter", "Qua", "Qui", "Sex"];
const DIAS_SEMANA = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta"];

function psicologoNav(active: "home" | "insights" | "pacientes" | "novo"): NavItem[] {
  return [
    { label: "Home", href: "/painel-psicologo", active: active === "home" },
    { label: "Insights", href: "/painel-psicologo/insights", active: active === "insights" },
    { label: "Pacientes", href: "/painel-psicologo/pacientes", active: active === "pacientes" },
    { label: "Novo Paciente", href: "/painel-psicologo/novo-paciente", active: active === "novo" },
  ];
}

function fmtLocal(iso: string, tz: string): { data: string; hora: string; weekday: number; hourNum: number } {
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
  const wdMap: Record<string, number> = { Mon: 0, Tue: 1, Wed: 2, Thu: 3, Fri: 4 };
  const wdStr = new Intl.DateTimeFormat("en-US", { timeZone: tz, weekday: "short" }).format(dt);
  const hourStr = new Intl.DateTimeFormat("en-US", { timeZone: tz, hour: "2-digit", hour12: false }).format(dt);
  return { data, hora, weekday: wdMap[wdStr] ?? -1, hourNum: parseInt(hourStr, 10) };
}

function statusBadgeClass(status: string): string {
  switch (status) {
    case "confirmada":
      return "badge-success text-white";
    case "pendente_aprovacao":
      return "badge-warning";
    case "cancelada":
    case "recusada":
      return "badge-error text-white";
    default:
      return "badge-ghost";
  }
}

export function renderPsicologoHome(
  user: any,
  homeData: any,
  integracoes?: any,
  banner?: { type: "success" | "error"; text: string }
): string {
  const tz = homeData.time_zone || "America/Sao_Paulo";
  const prox = homeData.proxima_consulta;
  const proxFmt = prox ? fmtLocal(prox.data_hora_inicio, tz) : null;
  const agenda = homeData.agenda_semana ?? [];

  // Indexa consultas por dia (0..4) e hora (8..17)
  const cellMap = new Map<string, any[]>();
  for (const c of agenda) {
    const f = fmtLocal(c.data_hora_inicio, tz);
    if (f.weekday >= 0 && f.weekday <= 4) {
      const key = `${f.weekday}-${f.hourNum}`;
      const arr = cellMap.get(key) ?? [];
      arr.push(c);
      cellMap.set(key, arr);
    }
  }

  const rowsHtml = Array.from({ length: 10 }, (_, idx) => {
    const hora = idx + 8;
    const cells = Array.from({ length: 5 }, (__, dia) => {
      const items = cellMap.get(`${dia}-${hora}`) ?? [];
      const buttons = items
        .map((c) => {
          let calClass = "hh-cal-confirmada";
          if (c.status === "pendente_aprovacao") calClass = "hh-cal-pendente";
          else if (c.status === "realizada") calClass = "hh-cal-realizada";
          else if (c.status === "cancelada" || c.status === "recusada") calClass = "hh-cal-cancelada";
          const tipoSessao = c.tipo_recorrencia ? String(c.tipo_recorrencia) : "avulso";
          return `
          <button type="button"
                  hx-get="/partials/psicologo/consultas/${c.id}"
                  hx-target="#modal-box"
                  hx-swap="innerHTML"
                  class="w-full text-left p-1.5 rounded ${calClass} hover:opacity-90 transition text-xs space-y-0.5 cursor-pointer shadow-xs">
            <div class="font-semibold truncate">${escapeHtml(c.paciente_nome ?? "Paciente")}</div>
            <div class="text-[10px] opacity-80 capitalize">${escapeHtml(tipoSessao)} &bull; ${escapeHtml(c.status.replace("_", " "))}</div>
          </button>`;
        })
        .join("");
      return `<td class="align-top p-1.5 border border-base-200 min-w-[130px] h-16">${buttons}</td>`;
    }).join("");

    return `
      <tr>
        <th scope="row" class="text-xs font-medium text-slate-600 tabular-nums w-16 text-center border border-base-200 bg-base-50">
          ${String(hora).padStart(2, "0")}:00
        </th>
        ${cells}
      </tr>`;
  }).join("");

  const pendentesHorario = homeData.solicitacoes_horario_pendentes ?? [];
  const weekDate = new Date(`${homeData.week_start}T12:00:00Z`);
  const prevWeekDate = new Date(weekDate);
  prevWeekDate.setUTCDate(prevWeekDate.getUTCDate() - 7);
  const nextWeekDate = new Date(weekDate);
  nextWeekDate.setUTCDate(nextWeekDate.getUTCDate() + 7);
  const prevWeekStr = prevWeekDate.toISOString().slice(0, 10);
  const nextWeekStr = nextWeekDate.toISOString().slice(0, 10);

  const evo = integracoes?.evolution ?? { configurada: false, conectada: false, estado: "simulacao" };
  const meet = integracoes?.google_meet ?? { configurado: false, conectado: false };

  const content = `
    <div class="space-y-6">
      ${
        banner
          ? `<div role="alert" class="alert ${banner.type === "error" ? "alert-error" : "alert-success"} text-sm">${escapeHtml(banner.text)}</div>`
          : ""
      }

      <!-- Barra de Integrações (Google Meet + Evolution API) -->
      <section aria-label="Integrações" class="flex flex-wrap items-center justify-between gap-3 bg-base-100 border border-base-300 rounded-lg px-4 py-2.5 text-xs">
        <div class="flex flex-wrap items-center gap-4">
          <div class="flex items-center gap-1.5">
            <span class="font-medium text-slate-600">Google Meet:</span>
            ${
              meet.conectado
                ? `<span class="badge badge-success badge-xs text-white">Conectado (links automáticos)</span>`
                : `<span class="badge badge-ghost badge-xs">Desconectado (usando fallback)</span>`
            }
          </div>
          <div class="flex items-center gap-1.5">
            <span class="font-medium text-slate-600">WhatsApp (Evolution API):</span>
            ${
              evo.conectada
                ? `<span class="badge badge-success badge-xs text-white">Conectada</span>`
                : evo.configurada
                ? `<span class="badge badge-warning badge-xs">${escapeHtml(evo.estado)}</span>`
                : `<span class="badge badge-ghost badge-xs">Modo Simulação</span>`
            }
          </div>
        </div>
        ${
          !meet.conectado && meet.configurado
            ? `<a href="/psicologo/integracoes/google/connect" class="btn btn-outline btn-primary btn-xs">Conectar Google Meet</a>`
            : ""
        }
      </section>

      <!-- TOPO: apenas link do Meet, data e hora da próxima reunião -->
      <section aria-label="Próxima reunião">
        <article class="card bg-base-100 border border-base-300 border-l-4 border-l-primary shadow-sm">
          <div class="card-body py-4 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
            ${
              prox && proxFmt
                ? `
              <div>
                <span class="text-xs uppercase tracking-wider font-semibold text-primary">Próxima Reunião</span>
                <p class="text-lg font-semibold text-slate-900 tabular-nums">
                  ${escapeHtml(proxFmt.data)} às ${escapeHtml(proxFmt.hora)}
                  <span class="text-sm font-normal text-slate-500">&mdash; ${escapeHtml(prox.paciente_nome ?? "")}</span>
                </p>
              </div>
              ${
                prox.link_reuniao
                  ? `<a href="${escapeHtml(prox.link_reuniao)}" target="_blank" rel="noopener noreferrer" class="btn btn-primary btn-sm">
                       Entrar no Google Meet
                     </a>`
                  : ""
              }
            `
                : `<p class="text-sm text-slate-500">Nenhuma próxima sessão confirmada.</p>`
            }
          </div>
        </article>
      </section>

      ${
        pendentesHorario.length > 0
          ? `
        <section aria-label="Solicitações de horário fixo pendentes" class="alert bg-base-100 border border-warning/40 shadow-sm">
          <div class="w-full space-y-2">
            <h2 class="text-sm font-semibold text-slate-800">Solicitações de Alteração de Horário Fixo (${pendentesHorario.length})</h2>
            <div class="space-y-2">
              ${pendentesHorario
                .map(
                  (s: any) => `
                <div class="flex flex-wrap items-center justify-between gap-2 text-xs bg-base-200 p-2.5 rounded">
                  <span>
                    <strong>${escapeHtml(s.paciente_nome)}</strong> pediu:
                    ${escapeHtml(DIAS_SEMANA[s.novo_dia_semana] ?? "")} às ${escapeHtml(s.novo_horario)} (${escapeHtml(s.novo_tipo_recorrencia)})
                  </span>
                  <div class="flex gap-1.5">
                    <form method="post" action="/psicologo/horario-fixo/${s.id}/aprovar">
                      <button type="submit" class="btn btn-success btn-xs text-white">Aprovar</button>
                    </form>
                    <form method="post" action="/psicologo/horario-fixo/${s.id}/recusar">
                      <button type="submit" class="btn btn-outline btn-error btn-xs">Recusar</button>
                    </form>
                  </div>
                </div>`
                )
                .join("")}
            </div>
          </div>
        </section>`
          : ""
      }

      <!-- Calendário Semanal -->
      <section aria-labelledby="weekly-cal-heading" class="card bg-base-100 border border-base-300 shadow-sm">
        <div class="card-body p-4 sm:p-6">
          <header class="flex flex-wrap items-center justify-between gap-3 mb-4">
            <div>
              <h1 id="weekly-cal-heading" class="text-lg font-semibold text-slate-900">
                Agenda Semanal (${escapeHtml(homeData.week_start)})
              </h1>
              <div class="flex flex-wrap gap-2 mt-1 text-[11px] font-medium">
                <span class="px-2 py-0.5 rounded hh-cal-confirmada">Confirmada</span>
                <span class="px-2 py-0.5 rounded hh-cal-pendente">Remarcação / Pendente</span>
                <span class="px-2 py-0.5 rounded hh-cal-realizada">Realizada</span>
                <span class="px-2 py-0.5 rounded hh-cal-cancelada">Cancelada</span>
              </div>
            </div>
            <div class="flex items-center gap-1.5">
              <a href="/painel-psicologo?week_start=${escapeHtml(prevWeekStr)}" class="btn btn-outline btn-xs">&larr; Semana Anterior</a>
              <a href="/painel-psicologo" class="btn btn-ghost btn-xs">Hoje</a>
              <a href="/painel-psicologo?week_start=${escapeHtml(nextWeekStr)}" class="btn btn-outline btn-xs">Próxima Semana &rarr;</a>
            </div>
          </header>

          <div class="overflow-x-auto">
            <table class="table table-xs w-full border-collapse">
              <thead>
                <tr class="bg-base-200 text-slate-700">
                  <th scope="col" class="w-16 text-center">Hora</th>
                  ${DIAS_SEMANA_CURTO.map((d) => `<th scope="col" class="text-center">${d}</th>`).join("")}
                </tr>
              </thead>
              <tbody>
                ${rowsHtml}
              </tbody>
            </table>
          </div>
        </div>
      </section>
    </div>
  `;

  return renderLayout({
    title: "Home Psicólogo",
    user,
    navItems: psicologoNav("home"),
    content,
  });
}

export function renderConsultaModalPartial(detail: any, tz: string): string {
  const c = detail.consulta;
  const p = detail.paciente;
  const fmt = fmtLocal(c.data_hora_inicio, tz);

  return `
    <div class="space-y-4">
      <header class="flex items-start justify-between gap-3">
        <div>
          <span class="badge ${statusBadgeClass(c.status)} badge-sm mb-1">${escapeHtml(c.status)}</span>
          <h2 class="text-lg font-semibold text-slate-900">${escapeHtml(p.full_name)}</h2>
          <p class="text-xs text-slate-500">
            ${escapeHtml(fmt.data)} às ${escapeHtml(fmt.hora)} (${escapeHtml(tz)}) &bull; Tel: ${escapeHtml(p.phone)}
          </p>
        </div>
        <button type="button" class="btn btn-sm btn-circle btn-ghost"
                hx-on:click="document.getElementById('modal-root').close()">✕</button>
      </header>

      <div class="text-xs text-slate-700 bg-base-200 p-3 rounded space-y-1">
        <p><strong>Horário:</strong> ${escapeHtml(fmt.data)} às ${escapeHtml(fmt.hora)} (${escapeHtml(tz)})</p>
        <p><strong>Tipo de Sessão:</strong> <span class="capitalize font-medium">${escapeHtml(p.tipo_recorrencia ?? "avulso")}</span></p>
        <p><strong>País / Fuso do Paciente:</strong> ${escapeHtml(p.country)} (${escapeHtml(p.time_zone)})</p>
        ${
          c.link_reuniao
            ? `<p><strong>Meet:</strong> <a href="${escapeHtml(c.link_reuniao)}" target="_blank" class="link link-primary">${escapeHtml(c.link_reuniao)}</a></p>`
            : ""
        }
      </div>

      ${
        c.status === "pendente_aprovacao"
          ? `
        <div class="space-y-3 border border-purple-300 bg-purple-50/70 p-3 rounded">
          <p class="text-xs font-semibold text-purple-950">Solicitação Pendente / Remarcação</p>
          <div class="flex flex-wrap gap-2">
            <form method="post" action="/psicologo/consultas/${c.id}/aprovar">
              <button type="submit" class="btn btn-success btn-sm text-white">
                Aceitar para ${escapeHtml(fmt.data)} às ${escapeHtml(fmt.hora)}
              </button>
            </form>
            <form method="post" action="/psicologo/consultas/${c.id}/recusar">
              <button type="submit" class="btn btn-outline btn-error btn-sm">Recusar</button>
            </form>
          </div>
          <form method="post" action="/psicologo/consultas/${c.id}/sugerir-horarios" class="space-y-2 border-t border-purple-200 pt-2">
            <p class="text-xs font-medium text-purple-900">Ou sugerir outros 2 horários (enviados via WhatsApp):</p>
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-2">
              <input name="opcao_1" type="datetime-local" required class="input input-bordered input-xs w-full bg-white" />
              <input name="opcao_2" type="datetime-local" required class="input input-bordered input-xs w-full bg-white" />
            </div>
            <input name="mensagem_extra" type="text" placeholder="Observação opcional (ex: Tenho disponibilidade nesses dois horários)" class="input input-bordered input-xs w-full bg-white" />
            <button type="submit" class="btn btn-secondary-warm btn-xs">Enviar 2 Sugestões via WhatsApp</button>
          </form>
        </div>`
          : ""
      }

      ${
        c.status === "confirmada"
          ? `
        <div class="flex gap-2">
          <form method="post" action="/psicologo/consultas/${c.id}/lembrete">
            <button type="submit" class="btn btn-outline btn-primary btn-sm">Enviar lembrete no WhatsApp</button>
          </form>
        </div>`
          : ""
      }

      <form method="post" action="/psicologo/consultas/${c.id}/reagendar" class="space-y-3 border-t border-base-200 pt-3">
        <label class="label py-0"><span class="label-text text-xs font-medium">Alterar data/hora desta sessão</span></label>
        <div class="flex flex-wrap gap-2">
          <input name="data_hora_inicio" type="datetime-local" required class="input input-bordered input-sm flex-1" />
          <button type="submit" class="btn btn-primary btn-sm">Salvar Nova Data</button>
        </div>
      </form>

      <div class="flex justify-between items-center border-t border-base-200 pt-3">
        <form method="post" action="/psicologo/consultas/${c.id}/cancelar"
              onsubmit="return confirm('Cancelar esta sessão específica?');">
          <button type="submit" class="btn btn-outline btn-error btn-sm">Cancelar Sessão</button>
        </form>
        <button type="button" class="btn btn-ghost btn-sm"
                hx-on:click="document.getElementById('modal-root').close()">Fechar</button>
      </div>
    </div>
  `;
}

export function renderPsicologoInsights(user: any, insights: any): string {
  const paisesRows = (insights.distribuicao_paises ?? [])
    .map(
      (item: any) => `
      <tr>
        <td class="font-medium">${escapeHtml(item.country)}</td>
        <td class="text-right tabular-nums">${item.count}</td>
      </tr>`
    )
    .join("");

  const horariosRows = (insights.horarios_pico ?? [])
    .map(
      (item: any) => `
      <div class="flex justify-between text-sm py-1 border-b border-base-200 last:border-0">
        <span class="tabular-nums font-medium">${escapeHtml(item.horario)}</span>
        <span class="badge badge-ghost badge-sm tabular-nums">${item.count} sessões</span>
      </div>`
    )
    .join("");

  const content = `
    <div class="space-y-6">
      <header>
        <h1 class="text-2xl font-semibold text-slate-900">Insights do Consultório</h1>
        <p class="text-sm text-slate-500">Métricas agregadas e protegidas pela LGPD.</p>
      </header>

      <section class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4" aria-label="Indicadores principais">
        <div class="stat bg-base-100 border border-base-300 rounded-box">
          <div class="stat-title text-xs">Atendimentos na Semana</div>
          <div class="stat-value text-2xl text-primary tabular-nums">${insights.atendimentos_semana}</div>
        </div>
        <div class="stat bg-base-100 border border-base-300 rounded-box">
          <div class="stat-title text-xs">Pacientes Ativos</div>
          <div class="stat-value text-2xl text-slate-800 tabular-nums">${insights.pacientes_ativos}</div>
        </div>
        <div class="stat bg-base-100 border border-base-300 rounded-box">
          <div class="stat-title text-xs">Países Atendidos</div>
          <div class="stat-value text-2xl text-primary tabular-nums">${insights.total_paises_atendidos}</div>
        </div>
        <div class="stat bg-base-100 border border-base-300 rounded-box">
          <div class="stat-title text-xs">Taxa de Comparecimento</div>
          <div class="stat-value text-2xl text-success tabular-nums">${insights.taxa_comparecimento}%</div>
        </div>
      </section>

      <section class="grid grid-cols-1 md:grid-cols-2 gap-6">
        <article class="card bg-base-100 border border-base-300 shadow-sm">
          <div class="card-body">
            <h2 class="text-base font-semibold text-slate-900">Pacientes Ativos por País</h2>
            <table class="table table-sm mt-2">
              <thead><tr><th>País (ISO)</th><th class="text-right">Pacientes</th></tr></thead>
              <tbody>${paisesRows || '<tr><td colspan="2" class="text-slate-400">Sem dados</td></tr>'}</tbody>
            </table>
          </div>
        </article>

        <article class="card bg-base-100 border border-base-300 shadow-sm">
          <div class="card-body space-y-3">
            <h2 class="text-base font-semibold text-slate-900">Horários de Pico &amp; Status</h2>
            <div class="space-y-1">${horariosRows || '<p class="text-sm text-slate-400">Sem dados</p>'}</div>
            <div class="divider my-1"></div>
            <div class="flex justify-between text-xs text-slate-600">
              <span>Sessões realizadas: <strong>${insights.realizadas_total}</strong></span>
              <span>Canceladas: <strong>${insights.canceladas_total}</strong> (${insights.taxa_cancelamento}%)</span>
              <span>Pendências: <strong>${insights.pendencias_aprovacao}</strong></span>
            </div>
          </div>
        </article>
      </section>
    </div>
  `;

  return renderLayout({
    title: "Insights",
    user,
    navItems: psicologoNav("insights"),
    content,
  });
}

export function renderPacientesTableRows(pacientes: any[]): string {
  if (!pacientes.length) {
    return `<tr><td colspan="5" class="text-center text-sm text-slate-400 py-6">Nenhum paciente encontrado.</td></tr>`;
  }
  return pacientes
    .map((p) => {
      const dia = p.dia_semana_fixo !== null && p.dia_semana_fixo !== undefined ? DIAS_SEMANA[p.dia_semana_fixo] : "-";
      return `
      <tr>
        <td>
          <div class="font-medium text-slate-900">${escapeHtml(p.full_name)}</div>
          <div class="text-xs text-slate-500">@${escapeHtml(p.username)}</div>
        </td>
        <td class="text-xs">
          <span>${escapeHtml(p.country)}</span>
          <div class="text-slate-400">${escapeHtml(p.time_zone)}</div>
        </td>
        <td class="text-xs tabular-nums">
          <span class="capitalize font-medium">${escapeHtml(p.tipo_recorrencia ?? "avulso")}</span>
          <div class="text-slate-500">${escapeHtml(dia)} ${escapeHtml(p.horario_fixo ?? "")}</div>
        </td>
        <td>
          <span class="badge badge-sm ${p.ativo ? "badge-success text-white" : "badge-ghost"}">
            ${p.ativo ? "Ativo" : "Inativo"}
          </span>
        </td>
        <td class="text-right space-x-1">
          <button type="button" class="btn btn-outline btn-xs"
                  hx-get="/partials/psicologo/pacientes/${p.id}/editar"
                  hx-target="#modal-box" hx-swap="innerHTML">
            Editar
          </button>
          <button type="button" class="btn btn-primary btn-xs"
                  hx-get="/partials/psicologo/pacientes/${p.id}/relatorios"
                  hx-target="#modal-box" hx-swap="innerHTML">
            Gerar Relatório
          </button>
        </td>
      </tr>`;
    })
    .join("");
}

export function renderPsicologoPacientes(user: any, pacientes: any[]): string {
  const content = `
    <div class="space-y-6">
      <header class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 class="text-2xl font-semibold text-slate-900">Pacientes</h1>
          <p class="text-sm text-slate-500">Pesquise, edite horários fixos ou gere relatórios clínicos (LGPD).</p>
        </div>
        <div class="flex gap-2">
          <input type="search" name="q" placeholder="Buscar paciente por nome..."
                 class="input input-bordered input-sm w-64"
                 hx-get="/partials/psicologo/pacientes"
                 hx-trigger="keyup changed delay:300ms, search"
                 hx-target="#pacientes-tbody"
                 hx-swap="innerHTML" />
          <a href="/painel-psicologo/novo-paciente" class="btn btn-primary btn-sm">+ Novo</a>
        </div>
      </header>

      <article class="card bg-base-100 border border-base-300 shadow-sm overflow-x-auto">
        <table class="table table-zebra">
          <thead>
            <tr>
              <th>Paciente</th>
              <th>País / Fuso</th>
              <th>Plano &amp; Horário Fixo</th>
              <th>Status</th>
              <th class="text-right">Ações</th>
            </tr>
          </thead>
          <tbody id="pacientes-tbody">
            ${renderPacientesTableRows(pacientes)}
          </tbody>
        </table>
      </article>
    </div>
  `;

  return renderLayout({
    title: "Pacientes",
    user,
    navItems: psicologoNav("pacientes"),
    content,
  });
}

export function renderEditarPacienteModal(p: any): string {
  return `
    <div class="space-y-4">
      <header class="flex items-center justify-between">
        <h2 class="text-lg font-semibold">Editar Paciente: ${escapeHtml(p.full_name)}</h2>
        <button type="button" class="btn btn-sm btn-circle btn-ghost"
                hx-on:click="document.getElementById('modal-root').close()">✕</button>
      </header>
      <form method="post" action="/psicologo/pacientes/${p.id}/editar" class="space-y-3">
        <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div class="form-control">
            <label class="label py-1"><span class="label-text text-xs">Telefone (E.164)</span></label>
            <input name="phone" type="text" value="${escapeHtml(p.phone)}" class="input input-bordered input-sm" required />
          </div>
          <div class="form-control">
            <label class="label py-1"><span class="label-text text-xs">Plano</span></label>
            <select name="tipo_recorrencia" class="select select-bordered select-sm">
              <option value="semanal" ${p.tipo_recorrencia === "semanal" ? "selected" : ""}>Semanal</option>
              <option value="quinzenal" ${p.tipo_recorrencia === "quinzenal" ? "selected" : ""}>Quinzenal</option>
              <option value="avulso" ${p.tipo_recorrencia === "avulso" ? "selected" : ""}>Avulso</option>
            </select>
          </div>
          <div class="form-control">
            <label class="label py-1"><span class="label-text text-xs">Dia Fixo</span></label>
            <select name="dia_semana_fixo" class="select select-bordered select-sm">
              ${DIAS_SEMANA.map(
                (d, i) => `<option value="${i}" ${p.dia_semana_fixo === i ? "selected" : ""}>${d}</option>`
              ).join("")}
            </select>
          </div>
          <div class="form-control">
            <label class="label py-1"><span class="label-text text-xs">Horário Fixo</span></label>
            <select name="horario_fixo" class="select select-bordered select-sm">
              ${Array.from({ length: 10 }, (_, i) => {
                const h = `${String(i + 8).padStart(2, "0")}:00`;
                return `<option value="${h}" ${p.horario_fixo === h ? "selected" : ""}>${h}</option>`;
              }).join("")}
            </select>
          </div>
        </div>
        <div class="form-control">
          <label class="label py-1"><span class="label-text text-xs">Link Google Meet Padrão</span></label>
          <input name="link_meet_padrao" type="url" value="${escapeHtml(p.link_meet_padrao ?? "")}" class="input input-bordered input-sm" />
        </div>
        <div class="form-control">
          <label class="cursor-pointer label justify-start gap-2">
            <input type="checkbox" name="ativo" value="true" ${p.ativo ? "checked" : ""} class="checkbox checkbox-sm checkbox-primary" />
            <span class="label-text text-xs">Paciente Ativo</span>
          </label>
        </div>
        <div class="modal-action">
          <button type="button" class="btn btn-ghost btn-sm"
                  hx-on:click="document.getElementById('modal-root').close()">Cancelar</button>
          <button type="submit" class="btn btn-primary btn-sm">Salvar Alterações</button>
        </div>
      </form>
    </div>
  `;
}

export function renderRelatoriosModal(data: any): string {
  const p = data.paciente;
  const r = data.resumo_sessoes;
  const rels = data.relatorios ?? [];

  const relListHtml = rels
    .map(
      (item: any) => `
      <article class="p-3 bg-base-200 rounded border border-base-300 space-y-2">
        <div class="flex justify-between items-center gap-2">
          <h4 class="font-semibold text-sm text-slate-900">${escapeHtml(item.titulo)}</h4>
          <div class="flex items-center gap-2">
            <span class="text-xs text-slate-600">${escapeHtml(new Date(item.criado_em).toLocaleDateString("pt-BR"))}</span>
            <button type="button" class="btn btn-outline btn-error btn-xs no-print"
                    onclick="document.getElementById('del-rel-${item.id}').classList.toggle('hidden')">
              Excluir
            </button>
          </div>
        </div>
        <p class="text-xs text-slate-800 whitespace-pre-wrap">${escapeHtml(item.conteudo)}</p>
        <form id="del-rel-${item.id}"
              hx-post="/partials/psicologo/pacientes/${p.id}/relatorios/${item.id}/excluir"
              hx-target="#modal-box" hx-swap="innerHTML"
              class="hidden bg-error/10 border border-error/30 rounded p-2 space-y-2 no-print">
          <p class="text-xs text-error font-medium">Para confirmar a exclusão permanente do banco de dados, digite <strong>EXCLUIR</strong>:</p>
          <div class="flex gap-2">
            <input type="text" name="confirmacao" required pattern="EXCLUIR" placeholder="Digite EXCLUIR" class="input input-bordered input-xs flex-1 bg-white" />
            <button type="submit" class="btn btn-error btn-xs text-white">Confirmar Exclusão</button>
          </div>
        </form>
      </article>`
    )
    .join("");

  return `
    <div class="space-y-4">
      <header class="flex items-start justify-between">
        <div>
          <span class="badge badge-outline badge-xs text-primary">LGPD Criptografado</span>
          <h2 class="text-lg font-semibold text-slate-900 mt-1">Relatório Clínico &mdash; ${escapeHtml(p.full_name)}</h2>
          <p class="text-xs text-slate-500">
            Total: ${r.total} &bull; Realizadas: ${r.realizadas} &bull; Confirmadas: ${r.confirmadas} &bull; Canceladas: ${r.canceladas}
          </p>
        </div>
        <div class="flex gap-1 no-print">
          <button type="button" class="btn btn-outline btn-xs" hx-on:click="window.print()">Imprimir / PDF</button>
          <button type="button" class="btn btn-ghost btn-xs" hx-on:click="document.getElementById('modal-root').close()">✕</button>
        </div>
      </header>

      <div class="space-y-2 max-h-60 overflow-y-auto">
        ${relListHtml || '<p class="text-xs text-slate-400">Nenhum relatório registrado ainda.</p>'}
      </div>

      <form hx-post="/partials/psicologo/pacientes/${p.id}/relatorios"
            hx-target="#modal-box" hx-swap="innerHTML"
            class="space-y-2 border-t border-base-200 pt-3 no-print">
        <h3 class="text-xs font-semibold text-slate-700">Adicionar Novo Registro Clínico (Cifrado)</h3>
        <input name="titulo" type="text" required placeholder="Título do registro" class="input input-bordered input-sm w-full" />
        <textarea name="conteudo" required rows="3" placeholder="Evolução e observações clínicas..." class="textarea textarea-bordered textarea-sm w-full"></textarea>
        <div class="flex justify-end">
          <button type="submit" class="btn btn-primary btn-sm">Salvar Relatório</button>
        </div>
      </form>
    </div>
  `;
}

export function renderNovoPacientePage(
  user: any,
  created?: any,
  errorMsg?: string,
  successMsg?: string,
  formValues?: Record<string, string>
): string {
  const onboarding = created?.onboarding_message ?? "";
  const v = formValues ?? {};
  const content = `
    <div class="max-w-2xl mx-auto space-y-6">
      <header>
        <h1 class="text-2xl font-semibold text-slate-900">Cadastrar Novo Paciente</h1>
        <p class="text-sm text-slate-500">O sistema gera automaticamente um login e uma senha aleatória de 12 dígitos.</p>
      </header>

      ${errorMsg ? `<div role="alert" class="alert alert-error text-sm">${escapeHtml(errorMsg)}</div>` : ""}
      ${successMsg ? `<div role="alert" class="alert alert-success text-sm">${escapeHtml(successMsg)}</div>` : ""}

      ${
        created
          ? `
        <dialog id="modal-paciente-criado" class="modal modal-open">
          <div class="modal-box max-w-lg space-y-4">
            <div class="flex items-start justify-between gap-2">
              <div>
                <h2 class="text-lg font-semibold text-success">Paciente adicionado com sucesso!</h2>
                <p class="text-xs text-slate-500">${escapeHtml(created.paciente.full_name)} foi cadastrado(a).</p>
              </div>
              <button type="button" class="btn btn-sm btn-circle btn-ghost"
                      onclick="document.getElementById('modal-paciente-criado').classList.remove('modal-open')">✕</button>
            </div>
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-2 text-sm bg-base-200 p-3 rounded">
              <div><span class="text-slate-500">Usuário:</span> <strong>${escapeHtml(created.paciente.username)}</strong></div>
              <div><span class="text-slate-500">Senha (12 dígitos):</span> <strong class="font-mono">${escapeHtml(created.generated_password)}</strong></div>
            </div>
            <form method="post" action="/psicologo/pacientes/${created.paciente.id}/enviar-boas-vindas" class="space-y-3">
              <div class="form-control">
                <label class="label py-0"><span class="label-text text-xs font-medium">Mensagem formatada (editável antes de enviar):</span></label>
                <textarea id="onboarding-msg" name="mensagem" rows="5" required class="textarea textarea-bordered text-xs w-full">${escapeHtml(onboarding)}</textarea>
              </div>
              <div class="flex flex-wrap items-center justify-between gap-2 pt-1">
                <button type="button" class="btn btn-ghost btn-sm"
                        onclick="navigator.clipboard.writeText(document.getElementById('onboarding-msg').value); this.innerText='Copiado!';">
                  Copiar mensagem
                </button>
                <div class="flex gap-2">
                  <button type="button" class="btn btn-outline btn-sm"
                          onclick="document.getElementById('modal-paciente-criado').classList.remove('modal-open')">Fechar</button>
                  <button type="submit" class="btn btn-primary btn-sm">Enviar via WhatsApp</button>
                </div>
              </div>
            </form>
          </div>
        </dialog>`
          : ""
      }

      <article class="card bg-base-100 border border-base-300 shadow-sm">
        <div class="card-body">
          <form method="post" action="/psicologo/pacientes/novo" class="space-y-4">
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div class="form-control">
                <label class="label py-1"><span class="label-text text-xs font-medium">Nome Completo</span></label>
                <input name="full_name" type="text" required value="${escapeHtml(v.full_name ?? "")}" class="input input-bordered input-sm" />
              </div>
              <div class="form-control">
                <label class="label py-1"><span class="label-text text-xs font-medium">Idade</span></label>
                <input name="age" type="number" min="1" max="120" required value="${escapeHtml(v.age ?? "")}" class="input input-bordered input-sm" />
              </div>
              <div class="form-control">
                <label class="label py-1"><span class="label-text text-xs font-medium">Telefone (E.164)</span></label>
                <input name="phone" type="text" required placeholder="+5511999998888" value="${escapeHtml(v.phone ?? "")}" class="input input-bordered input-sm" />
              </div>
              <div class="form-control">
                <label class="label py-1"><span class="label-text text-xs font-medium">País (ISO 2 letras)</span></label>
                <input name="country" type="text" value="${escapeHtml(v.country ?? "BR")}" maxlength="2" required class="input input-bordered input-sm uppercase" />
              </div>
              <div class="form-control">
                <label class="label py-1"><span class="label-text text-xs font-medium">Fuso Horário IANA</span></label>
                <input name="time_zone" type="text" value="${escapeHtml(v.time_zone ?? "America/Sao_Paulo")}" required class="input input-bordered input-sm" />
              </div>
              <div class="form-control">
                <label class="label py-1"><span class="label-text text-xs font-medium">Plano</span></label>
                <select name="tipo_recorrencia" class="select select-bordered select-sm">
                  <option value="semanal" ${v.tipo_recorrencia === "semanal" ? "selected" : ""}>Semanal</option>
                  <option value="quinzenal" ${v.tipo_recorrencia === "quinzenal" ? "selected" : ""}>Quinzenal</option>
                  <option value="avulso" ${v.tipo_recorrencia === "avulso" ? "selected" : ""}>Avulso</option>
                </select>
              </div>
              <div class="form-control">
                <label class="label py-1"><span class="label-text text-xs font-medium">Dia Fixo</span></label>
                <select name="dia_semana_fixo" class="select select-bordered select-sm">
                  ${DIAS_SEMANA.map((d, i) => `<option value="${i}" ${String(i) === (v.dia_semana_fixo ?? "0") ? "selected" : ""}>${d}</option>`).join("")}
                </select>
              </div>
              <div class="form-control">
                <label class="label py-1"><span class="label-text text-xs font-medium">Horário Fixo</span></label>
                <select name="horario_fixo" class="select select-bordered select-sm">
                  ${Array.from({ length: 10 }, (_, i) => {
                    const h = `${String(i + 8).padStart(2, "0")}:00`;
                    return `<option value="${h}" ${h === (v.horario_fixo ?? "09:00") ? "selected" : ""}>${h}</option>`;
                  }).join("")}
                </select>
              </div>
            </div>
            <div class="flex justify-end pt-2">
              <button type="submit" class="btn btn-primary btn-sm">Cadastrar e Gerar Senha</button>
            </div>
          </form>
        </div>
      </article>
    </div>
  `;

  return renderLayout({
    title: "Novo Paciente",
    user,
    navItems: psicologoNav("novo"),
    content,
  });
}
