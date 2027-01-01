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

function fmtDateBr(isoDate: string): string {
  const parts = isoDate.split("-");
  if (parts.length !== 3) return isoDate;
  return `${parts[2]}/${parts[1]}/${parts[0]}`;
}

function escapeAttr(str: string): string {
  return escapeHtml(str).replace(/'/g, "&#39;");
}

export function renderMarkdownToHtml(md: string): string {
  const lines = md.replace(/\r\n/g, "\n").split("\n");
  const out: string[] = [];
  let inUl = false;
  let inOl = false;

  const closeLists = () => {
    if (inUl) {
      out.push("</ul>");
      inUl = false;
    }
    if (inOl) {
      out.push("</ol>");
      inOl = false;
    }
  };

  const formatInline = (raw: string): string => {
    let s = escapeHtml(raw);
    s = s.replace(/`([^`]+)`/g, "<code>$1</code>");
    s = s.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
    s = s.replace(/\*([^*]+)\*/g, "<em>$1</em>");
    return s;
  };

  for (const line of lines) {
    const trimmed = line.trim();
    if (!trimmed) {
      closeLists();
      continue;
    }
    if (/^---+$/.test(trimmed)) {
      closeLists();
      out.push("<hr />");
      continue;
    }
    const h3 = trimmed.match(/^###\s+(.+)$/);
    if (h3) {
      closeLists();
      out.push(`<h3>${formatInline(h3[1])}</h3>`);
      continue;
    }
    const h2 = trimmed.match(/^##\s+(.+)$/);
    if (h2) {
      closeLists();
      out.push(`<h2>${formatInline(h2[1])}</h2>`);
      continue;
    }
    const h1 = trimmed.match(/^#\s+(.+)$/);
    if (h1) {
      closeLists();
      out.push(`<h1>${formatInline(h1[1])}</h1>`);
      continue;
    }
    const bq = trimmed.match(/^>\s+(.+)$/);
    if (bq) {
      closeLists();
      out.push(`<blockquote>${formatInline(bq[1])}</blockquote>`);
      continue;
    }
    const ul = trimmed.match(/^[-*]\s+(.+)$/);
    if (ul) {
      if (inOl) {
        out.push("</ol>");
        inOl = false;
      }
      if (!inUl) {
        out.push("<ul>");
        inUl = true;
      }
      out.push(`<li>${formatInline(ul[1])}</li>`);
      continue;
    }
    const ol = trimmed.match(/^\d+\.\s+(.+)$/);
    if (ol) {
      if (inUl) {
        out.push("</ul>");
        inUl = false;
      }
      if (!inOl) {
        out.push("<ol>");
        inOl = true;
      }
      out.push(`<li>${formatInline(ol[1])}</li>`);
      continue;
    }
    closeLists();
    out.push(`<p>${formatInline(trimmed)}</p>`);
  }
  closeLists();
  return out.join("\n");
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
          const tipoSessao = c.tipo_recorrencia ? String(c.tipo_recorrencia) : "avulso";
          if (c.is_projetada) {
            const f = fmtLocal(c.data_hora_inicio, tz);
            const previewMsg = c.mensagem_confirmacao_preview ?? "";
            return `
            <div class="w-full p-1.5 rounded hh-cal-projetada text-xs space-y-1 shadow-xs">
              <button type="button"
                      data-pac="${escapeAttr(c.paciente_nome ?? "Paciente")}"
                      data-pac-id="${escapeAttr(String(c.paciente_id))}"
                      data-iso="${escapeAttr(c.data_hora_inicio)}"
                      data-data="${escapeAttr(f.data)}"
                      data-hora="${escapeAttr(f.hora)}"
                      data-tipo="${escapeAttr(tipoSessao)}"
                      data-msg="${escapeAttr(previewMsg)}"
                      data-week="${escapeAttr(homeData.week_start)}"
                      onclick="abrirModalProjetada(this)"
                      class="w-full text-left hover:opacity-85 transition cursor-pointer space-y-0.5">
                <div class="font-semibold truncate">${escapeHtml(c.paciente_nome ?? "Paciente")}</div>
                <div class="text-[10px] opacity-85 capitalize">${escapeHtml(tipoSessao)} &bull; prevista (fixo)</div>
              </button>
              <form method="post" action="/psicologo/consultas/projetada/enviar-confirmacao" class="pt-0.5">
                <input type="hidden" name="paciente_id" value="${escapeAttr(String(c.paciente_id))}" />
                <input type="hidden" name="data_hora_inicio" value="${escapeAttr(c.data_hora_inicio)}" />
                <input type="hidden" name="week_start" value="${escapeAttr(homeData.week_start)}" />
                <button type="submit"
                        data-preview-msg="${escapeAttr(previewMsg)}"
                        title="${escapeAttr(previewMsg)}"
                        onmouseenter="mostrarPreviewMensagem(this)"
                        onmouseleave="ocultarPreviewMensagem()"
                        onfocus="mostrarPreviewMensagem(this)"
                        onblur="ocultarPreviewMensagem()"
                        style="width: 100%; font-size: 10px; line-height: 1.25; padding: 3px 6px; border-radius: 4px; background-color: #16a34a; color: #ffffff; border: none; cursor: pointer; font-weight: 600;">
                  Enviar confirmação
                </button>
              </form>
            </div>`;
          }
          let calClass = "hh-cal-confirmada";
          if (c.status === "pendente_aprovacao") calClass = "hh-cal-pendente";
          else if (c.status === "realizada") calClass = "hh-cal-realizada";
          else if (c.status === "cancelada" || c.status === "recusada") calClass = "hh-cal-cancelada";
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
  const weekStartBr = fmtDateBr(homeData.week_start);
  const diasComData = DIAS_SEMANA_CURTO.map((d, idx) => {
    const dt = new Date(weekDate);
    dt.setUTCDate(dt.getUTCDate() + idx);
    const dd = String(dt.getUTCDate()).padStart(2, "0");
    const mm = String(dt.getUTCMonth() + 1).padStart(2, "0");
    return `${d} (${dd}/${mm})`;
  });

  const content = `
    <div class="space-y-6">
      ${
        banner
          ? `<div role="alert" class="alert ${banner.type === "error" ? "alert-error" : "alert-success"} text-sm">${escapeHtml(banner.text)}</div>`
          : ""
      }

      <!-- Barra de Integrações (Evolution API) -->
      <section aria-label="Integrações" class="flex flex-wrap items-center justify-between gap-3 bg-base-100 border border-base-300 rounded-lg px-4 py-2.5 text-xs">
        <div class="flex flex-wrap items-center gap-4">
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
      </section>

      <!-- TOPO: data e hora da próxima reunião -->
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
                Agenda Semanal (${escapeHtml(weekStartBr)})
              </h1>
              <div class="flex flex-wrap gap-2 mt-1 text-[11px] font-medium">
                <span class="px-2 py-0.5 rounded hh-cal-confirmada">Confirmada</span>
                <span class="px-2 py-0.5 rounded hh-cal-projetada">Recorrente Prevista</span>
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
                  ${diasComData.map((d) => `<th scope="col" class="text-center">${escapeHtml(d)}</th>`).join("")}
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

    <script>
      function abrirModalProjetada(btn) {
        const box = document.getElementById("modal-box");
        const dlg = document.getElementById("modal-root");
        if (!box || !dlg) return;
        const pac = btn.getAttribute("data-pac") || "Paciente";
        const pacId = btn.getAttribute("data-pac-id") || "";
        const iso = btn.getAttribute("data-iso") || "";
        const data = btn.getAttribute("data-data") || "";
        const hora = btn.getAttribute("data-hora") || "";
        const tipo = btn.getAttribute("data-tipo") || "semanal";
        const msg = btn.getAttribute("data-msg") || "";
        const week = btn.getAttribute("data-week") || "";
        box.innerHTML =
          '<div class="space-y-4">' +
            '<header class="flex items-start justify-between gap-3">' +
              '<div>' +
                '<span class="badge badge-success badge-sm text-white mb-1">Recorrência Fixa Prevista</span>' +
                '<h2 class="text-lg font-semibold text-slate-900"></h2>' +
                '<p class="text-xs text-slate-500 mt-0.5"></p>' +
              '</div>' +
              '<button type="button" class="btn btn-sm btn-circle btn-ghost" onclick="document.getElementById(\\'modal-root\\').close()">✕</button>' +
            '</header>' +
            '<div class="text-xs text-slate-700 bg-base-200 p-3 rounded space-y-1.5">' +
              '<p><strong>Plano:</strong> <span id="proj-tipo" class="capitalize"></span></p>' +
              '<p>Esta sessão foi projetada automaticamente a partir do horário fixo do paciente.</p>' +
            '</div>' +
            '<div class="text-xs bg-base-100 border border-base-300 rounded p-3 space-y-1">' +
              '<p class="font-semibold text-slate-700">Mensagem padrão de confirmação:</p>' +
              '<p id="proj-msg" class="text-slate-600 whitespace-pre-wrap"></p>' +
            '</div>' +
            '<div class="flex flex-wrap justify-between items-center gap-2">' +
              '<div class="flex flex-wrap gap-2">' +
                '<form method="post" action="/psicologo/consultas/projetada/enviar-confirmacao">' +
                  '<input type="hidden" name="paciente_id" id="proj-in-pac-1" />' +
                  '<input type="hidden" name="data_hora_inicio" id="proj-in-iso-1" />' +
                  '<input type="hidden" name="week_start" id="proj-in-week-1" />' +
                  '<button type="submit" id="proj-btn-enviar" class="btn btn-success btn-sm text-white" onmouseenter="mostrarPreviewMensagem(this)" onmouseleave="ocultarPreviewMensagem()">Enviar mensagem de confirmação</button>' +
                '</form>' +
                '<form method="post" action="/psicologo/consultas/projetada/enviar-confirmacao">' +
                  '<input type="hidden" name="paciente_id" id="proj-in-pac-2" />' +
                  '<input type="hidden" name="data_hora_inicio" id="proj-in-iso-2" />' +
                  '<input type="hidden" name="week_start" id="proj-in-week-2" />' +
                  '<input type="hidden" name="apenas_confirmar" value="true" />' +
                  '<button type="submit" class="btn btn-outline btn-primary btn-sm">Confirmar sessão na agenda</button>' +
                '</form>' +
              '</div>' +
              '<button type="button" class="btn btn-ghost btn-sm" onclick="document.getElementById(\\'modal-root\\').close()">Fechar</button>' +
            '</div>' +
          '</div>';
        box.querySelector("h2").textContent = pac;
        box.querySelector("header p").textContent = data + " às " + hora;
        box.querySelector("#proj-tipo").textContent = tipo;
        box.querySelector("#proj-msg").textContent = msg;
        box.querySelector("#proj-in-pac-1").value = pacId;
        box.querySelector("#proj-in-iso-1").value = iso;
        box.querySelector("#proj-in-week-1").value = week;
        box.querySelector("#proj-in-pac-2").value = pacId;
        box.querySelector("#proj-in-iso-2").value = iso;
        box.querySelector("#proj-in-week-2").value = week;
        box.querySelector("#proj-btn-enviar").setAttribute("data-preview-msg", msg);
        if (!dlg.open) dlg.showModal();
      }
    </script>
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
      </div>

      <div class="border border-base-300 bg-base-50 p-3 rounded space-y-2">
        <p class="text-xs font-semibold text-slate-700">Atualizar Status da Consulta</p>
        <div class="flex flex-wrap gap-2">
          ${
            c.status !== "confirmada"
              ? `
            <form method="post" action="/psicologo/consultas/${c.id}/status">
              <input type="hidden" name="status" value="confirmada" />
              <button type="submit" class="btn btn-success btn-sm text-white">Confirmar Consulta</button>
            </form>`
              : ""
          }
          ${
            c.status !== "realizada"
              ? `
            <form method="post" action="/psicologo/consultas/${c.id}/status">
              <input type="hidden" name="status" value="realizada" />
              <button type="submit" class="btn btn-primary btn-sm">Marcar como Realizada</button>
            </form>`
              : ""
          }
          ${
            c.status === "confirmada" || c.status === "realizada"
              ? `<span class="text-xs text-slate-500 self-center">Status atual: <strong class="capitalize">${escapeHtml(c.status)}</strong></span>`
              : ""
          }
        </div>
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
  const gam = insights.gamificacao ?? {
    xp_total: 0,
    nivel: 1,
    xp_no_nivel: 0,
    xp_proximo_nivel: 250,
    titulo_nivel: "Clínico Iniciante",
    conquistas: [],
  };
  const xpPct = Math.min(100, Math.round((gam.xp_no_nivel / Math.max(1, gam.xp_proximo_nivel)) * 100));
  const metaSemanal = Math.max(1, insights.meta_semanal_sessoes ?? 10);
  const pctSemanal = Math.min(100, Math.round(((insights.atendimentos_semana ?? 0) / metaSemanal) * 100));
  const sessoesMes = insights.sessoes_mes ?? 0;
  const metaMensal = Math.max(1, insights.meta_mensal_sessoes ?? 40);
  const pctMensal = Math.min(100, Math.round((sessoesMes / metaMensal) * 100));

  // Infográfico: rosca SVG de distribuição por status
  const realizadas = insights.realizadas_total ?? 0;
  const confirmadas = insights.confirmadas_futuras ?? 0;
  const pendentes = insights.pendencias_aprovacao ?? 0;
  const canceladas = insights.canceladas_total ?? 0;
  const totalStatus = Math.max(1, realizadas + confirmadas + pendentes + canceladas);
  const circ = 2 * Math.PI * 52; // r=52 -> ~326.73
  const segs = [
    { label: "Realizadas", count: realizadas, color: "#0f766e" },
    { label: "Confirmadas", count: confirmadas, color: "#16a34a" },
    { label: "Pendentes", count: pendentes, color: "#9333ea" },
    { label: "Canceladas", count: canceladas, color: "#ea580c" },
  ];
  let offsetAcc = 0;
  const donutSlices = segs
    .filter((s) => s.count > 0)
    .map((s) => {
      const len = (s.count / totalStatus) * circ;
      const slice = `<circle cx="70" cy="70" r="52" fill="none" stroke="${s.color}" stroke-width="18"
        stroke-dasharray="${len.toFixed(2)} ${(circ - len).toFixed(2)}"
        stroke-dashoffset="${(-offsetAcc).toFixed(2)}"
        transform="rotate(-90 70 70)" />`;
      offsetAcc += len;
      return slice;
    })
    .join("");

  // Ocupação por dia da semana
  const diasOcup = insights.ocupacao_dias_semana ?? [
    { dia: "Seg", count: 0 },
    { dia: "Ter", count: 0 },
    { dia: "Qua", count: 0 },
    { dia: "Qui", count: 0 },
    { dia: "Sex", count: 0 },
  ];
  const maxDia = Math.max(1, ...diasOcup.map((d: any) => d.count));
  const diaColors = ["#0f766e", "#0284c7", "#7c3aed", "#d97706", "#16a34a"];
  const diasBarsHtml = diasOcup
    .map((d: any, i: number) => {
      const hPct = Math.max(8, Math.round((d.count / maxDia) * 100));
      return `
      <div class="flex-1 flex flex-col items-center gap-1.5">
        <span class="text-xs font-bold tabular-nums text-slate-700">${d.count}</span>
        <div style="width: 100%; max-width: 44px; height: 7rem; background-color: #f1f5f9; border-radius: 0.5rem;" class="flex items-end p-1 overflow-hidden">
          <div style="height: ${hPct}%; background-color: ${diaColors[i % diaColors.length]}; border-radius: 0.375rem;"
               class="w-full transition-all"></div>
        </div>
        <span class="text-xs font-medium text-slate-600">${escapeHtml(d.dia)}</span>
      </div>`;
    })
    .join("");

  // Distribuição de planos
  const planos = insights.distribuicao_planos ?? { semanal: 0, quinzenal: 0, avulso: 0 };
  const totalPlanos = Math.max(1, planos.semanal + planos.quinzenal + planos.avulso);
  const pctSem = Math.round((planos.semanal / totalPlanos) * 100);
  const pctQuin = Math.round((planos.quinzenal / totalPlanos) * 100);
  const pctAvu = Math.max(0, 100 - pctSem - pctQuin);

  // Conquistas
  const conquistasHtml = (gam.conquistas ?? [])
    .map(
      (c: any) => `
      <div style="border-radius: 0.75rem; ${
        c.desbloqueada
          ? "background: linear-gradient(135deg, #ecfdf5 0%, #f0fdfa 100%); border: 1px solid #6ee7b7;"
          : "background-color: #f8fafc; border: 1px solid #e2e8f0; opacity: 0.78;"
      }" class="p-3.5 space-y-2">
        <div class="flex items-start justify-between gap-2">
          <div class="flex items-center gap-2">
            <span class="text-2xl" aria-hidden="true">${c.icone}</span>
            <div>
              <h3 class="text-sm font-semibold text-slate-900">${escapeHtml(c.titulo)}</h3>
              <p class="text-xs text-slate-500">${escapeHtml(c.descricao)}</p>
            </div>
          </div>
          <span class="badge badge-xs ${c.desbloqueada ? "badge-success text-white" : "badge-ghost"}">
            ${c.desbloqueada ? "Desbloqueada" : `${c.progresso}/${c.meta}`}
          </span>
        </div>
        <div style="height: 0.375rem; background-color: #e2e8f0; border-radius: 9999px;" class="w-full overflow-hidden">
          <div style="width: ${Math.min(100, Math.round((c.progresso / Math.max(1, c.meta)) * 100))}%; background-color: ${
            c.desbloqueada ? "#16a34a" : "#94a3b8"
          }; height: 100%; border-radius: 9999px;"></div>
        </div>
      </div>`
    )
    .join("");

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
      <div class="flex justify-between text-sm py-1.5 border-b border-base-200 last:border-0">
        <span class="tabular-nums font-medium text-slate-700">${escapeHtml(item.horario)}</span>
        <span class="badge badge-primary badge-outline badge-sm tabular-nums">${item.count} sessões</span>
      </div>`
    )
    .join("");

  const content = `
    <div class="space-y-6">
      <header class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 class="text-2xl font-semibold text-slate-900">Insights &amp; Conquistas do Consultório</h1>
          <p class="text-sm text-slate-500">Infográfico clínico, metas de atendimento e marcos protegidos pela LGPD.</p>
        </div>
      </header>

      <!-- Banner Gamificado: Nível & XP -->
      <section aria-label="Nível clínico"
               style="background: linear-gradient(135deg, #0f766e 0%, #0d9488 50%, #16a34a 100%); border-radius: 1rem;"
               class="p-5 text-white shadow-md">
        <div class="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
          <div class="flex items-center gap-4">
            <div style="width: 3.5rem; height: 3.5rem; border-radius: 0.875rem; background-color: rgba(255,255,255,0.2); border: 1px solid rgba(255,255,255,0.35);"
                 class="flex flex-col items-center justify-center shrink-0">
              <span class="text-[10px] uppercase tracking-wider opacity-90">Nível</span>
              <span class="text-2xl font-bold leading-none tabular-nums">${gam.nivel}</span>
            </div>
            <div>
              <span style="color: #d1fae5;" class="text-xs uppercase tracking-wider font-semibold">Jornada Clínica</span>
              <h2 class="text-xl font-bold">${escapeHtml(gam.titulo_nivel)}</h2>
              <p style="color: #ecfdf5;" class="text-xs">Total acumulado: <strong class="tabular-nums">${gam.xp_total} XP</strong></p>
            </div>
          </div>
          <div style="min-width: 240px;" class="w-full md:w-72 space-y-1.5">
            <div class="flex justify-between text-xs font-medium">
              <span>Progresso para Nível ${gam.nivel + 1}</span>
              <span class="tabular-nums">${gam.xp_no_nivel} / ${gam.xp_proximo_nivel} XP</span>
            </div>
            <div style="height: 0.75rem; background-color: rgba(0,0,0,0.22); border-radius: 9999px;" class="w-full overflow-hidden">
              <div style="width: ${xpPct}%; height: 100%; background-color: #fde047; border-radius: 9999px;"></div>
            </div>
          </div>
        </div>
      </section>

      <!-- Cards Coloridos com Metas -->
      <section class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4" aria-label="Indicadores e metas">
        <div style="border: 1px solid #99f6e4; border-top: 4px solid #0d9488;" class="card bg-base-100 shadow-xs">
          <div class="card-body p-4 space-y-2">
            <div class="flex justify-between items-center">
              <span class="text-xs font-medium text-slate-500">Meta Semanal</span>
              <span style="background-color: #ccfbf1; color: #115e59;" class="badge badge-sm border-0 tabular-nums">${pctSemanal}%</span>
            </div>
            <div style="color: #0f766e;" class="text-2xl font-bold tabular-nums">
              ${insights.atendimentos_semana} <span class="text-sm font-normal text-slate-400">/ ${metaSemanal}</span>
            </div>
            <div style="height: 0.5rem; background-color: #ccfbf1; border-radius: 9999px;" class="w-full overflow-hidden">
              <div style="width: ${pctSemanal}%; height: 100%; background-color: #0f766e; border-radius: 9999px;"></div>
            </div>
          </div>
        </div>

        <div style="border: 1px solid #bae6fd; border-top: 4px solid #0284c7;" class="card bg-base-100 shadow-xs">
          <div class="card-body p-4 space-y-2">
            <div class="flex justify-between items-center">
              <span class="text-xs font-medium text-slate-500">Meta Mensal de Sessões</span>
              <span style="background-color: #e0f2fe; color: #075985;" class="badge badge-sm border-0 tabular-nums">${pctMensal}%</span>
            </div>
            <div style="color: #0369a1;" class="text-2xl font-bold tabular-nums">
              ${sessoesMes} <span class="text-sm font-normal text-slate-400">/ ${metaMensal}</span>
            </div>
            <div style="height: 0.5rem; background-color: #e0f2fe; border-radius: 9999px;" class="w-full overflow-hidden">
              <div style="width: ${pctMensal}%; height: 100%; background-color: #0284c7; border-radius: 9999px;"></div>
            </div>
          </div>
        </div>

        <div style="border: 1px solid #fde68a; border-top: 4px solid #f59e0b;" class="card bg-base-100 shadow-xs">
          <div class="card-body p-4 space-y-1">
            <span class="text-xs font-medium text-slate-500">Pacientes Ativos &amp; Países</span>
            <div style="color: #d97706;" class="text-2xl font-bold tabular-nums">
              ${insights.pacientes_ativos} <span class="text-sm font-normal text-slate-500">ativos</span>
            </div>
            <p class="text-xs text-slate-500">
              🌍 <strong>${insights.total_paises_atendidos}</strong> países atendidos
            </p>
          </div>
        </div>

        <div style="border: 1px solid #e9d5ff; border-top: 4px solid #9333ea;" class="card bg-base-100 shadow-xs">
          <div class="card-body p-4 space-y-1">
            <span class="text-xs font-medium text-slate-500">Taxa de Comparecimento</span>
            <div style="color: #7e22ce;" class="text-2xl font-bold tabular-nums">${insights.taxa_comparecimento}%</div>
            <p class="text-xs text-slate-500">
              Cancelamento: <strong>${insights.taxa_cancelamento}%</strong>
            </p>
          </div>
        </div>
      </section>

      <!-- Infográfico Visual -->
      <section aria-label="Infográfico clínico" class="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <!-- Rosca de Status -->
        <article class="card bg-base-100 border border-base-300 shadow-sm">
          <div class="card-body p-5">
            <h2 class="text-base font-semibold text-slate-900">Distribuição de Sessões</h2>
            <div class="flex items-center gap-5 mt-3">
              <svg width="140" height="140" viewBox="0 0 140 140" class="shrink-0" role="img" aria-label="Gráfico de distribuição de sessões">
                <circle cx="70" cy="70" r="52" fill="none" stroke="#e2e8f0" stroke-width="18" />
                ${donutSlices}
                <text x="70" y="68" text-anchor="middle" font-size="18" font-weight="700" fill="#0f172a">${realizadas + confirmadas + pendentes + canceladas}</text>
                <text x="70" y="84" text-anchor="middle" font-size="10" fill="#64748b">sessões</text>
              </svg>
              <div class="space-y-2 text-xs flex-1">
                ${segs
                  .map(
                    (s) => `
                  <div class="flex items-center justify-between">
                    <span class="flex items-center gap-1.5">
                      <span style="background-color: ${s.color}; width: 0.625rem; height: 0.625rem; border-radius: 9999px;" class="inline-block"></span>
                      ${s.label}
                    </span>
                    <strong class="tabular-nums">${s.count}</strong>
                  </div>`
                  )
                  .join("")}
              </div>
            </div>
          </div>
        </article>

        <!-- Ocupação por Dia da Semana -->
        <article class="card bg-base-100 border border-base-300 shadow-sm">
          <div class="card-body p-5">
            <h2 class="text-base font-semibold text-slate-900">Ocupação por Dia da Semana</h2>
            <div class="flex items-end justify-between gap-2 mt-4">
              ${diasBarsHtml}
            </div>
          </div>
        </article>

        <!-- Planos & Recorrência -->
        <article class="card bg-base-100 border border-base-300 shadow-sm">
          <div class="card-body p-5 space-y-4">
            <h2 class="text-base font-semibold text-slate-900">Perfil de Recorrência</h2>
            <div style="height: 1.25rem; background-color: #f1f5f9; border-radius: 9999px;" class="w-full overflow-hidden flex">
              <div style="width: ${pctSem}%; height: 100%; background-color: #0f766e;" title="Semanal"></div>
              <div style="width: ${pctQuin}%; height: 100%; background-color: #0284c7;" title="Quinzenal"></div>
              <div style="width: ${pctAvu}%; height: 100%; background-color: #f59e0b;" title="Avulso"></div>
            </div>
            <div class="space-y-2 text-xs">
              <div class="flex justify-between items-center">
                <span class="flex items-center gap-1.5"><span style="background-color:#0f766e; width: 0.625rem; height: 0.625rem; border-radius: 9999px;" class="inline-block"></span> Semanal</span>
                <strong class="tabular-nums">${planos.semanal} (${pctSem}%)</strong>
              </div>
              <div class="flex justify-between items-center">
                <span class="flex items-center gap-1.5"><span style="background-color:#0284c7; width: 0.625rem; height: 0.625rem; border-radius: 9999px;" class="inline-block"></span> Quinzenal</span>
                <strong class="tabular-nums">${planos.quinzenal} (${pctQuin}%)</strong>
              </div>
              <div class="flex justify-between items-center">
                <span class="flex items-center gap-1.5"><span style="background-color:#f59e0b; width: 0.625rem; height: 0.625rem; border-radius: 9999px;" class="inline-block"></span> Avulso</span>
                <strong class="tabular-nums">${planos.avulso} (${pctAvu}%)</strong>
              </div>
            </div>
          </div>
        </article>
      </section>

      <!-- Mural de Conquistas -->
      <section aria-labelledby="conquistas-heading" class="card bg-base-100 border border-base-300 shadow-sm">
        <div class="card-body p-5 space-y-4">
          <div class="flex items-center justify-between">
            <h2 id="conquistas-heading" class="text-base font-semibold text-slate-900">Conquistas &amp; Marcos Clínicos</h2>
            <span class="text-xs text-slate-500">
              ${(gam.conquistas ?? []).filter((c: any) => c.desbloqueada).length} de ${(gam.conquistas ?? []).length} desbloqueadas
            </span>
          </div>
          <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
            ${conquistasHtml}
          </div>
        </div>
      </section>

      <!-- Tabelas Detalhadas -->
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
            <h2 class="text-base font-semibold text-slate-900">Horários de Pico</h2>
            <div class="space-y-1">${horariosRows || '<p class="text-sm text-slate-400">Sem dados</p>'}</div>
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
            Relatórios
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

export function renderRelatoriosModal(data: any, tz?: string): string {
  const p = data.paciente;
  const r = data.resumo_sessoes;
  const rels = data.relatorios ?? [];
  const timeZone = tz || "America/Sao_Paulo";
  const fmtCriadoEm = (iso: string) =>
    new Intl.DateTimeFormat("pt-BR", {
      timeZone,
      day: "2-digit",
      month: "2-digit",
      year: "numeric",
    }).format(new Date(iso));

  const relListHtml = rels
    .map(
      (item: any) => `
      <article class="p-3 bg-base-200 rounded border border-base-300 space-y-2">
        <div class="flex flex-wrap justify-between items-center gap-2">
          <div>
            <h4 class="font-semibold text-sm text-slate-900">${escapeHtml(item.titulo)}</h4>
            <span class="text-xs text-slate-500">Criado em ${escapeHtml(fmtCriadoEm(item.criado_em))}</span>
          </div>
          <div class="flex items-center gap-1.5 no-print">
            <a href="/painel-psicologo/pacientes/${p.id}/relatorios/${item.id}"
               target="_blank" rel="noopener noreferrer"
               class="btn btn-outline btn-primary btn-xs">
              Abrir / Ler
            </a>
            <button type="button" class="btn btn-outline btn-error btn-xs"
                    onclick="document.getElementById('del-rel-${item.id}').classList.toggle('hidden')">
              Excluir
            </button>
          </div>
        </div>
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
      <header class="flex items-start justify-between gap-3">
        <div>
          <span class="badge badge-outline badge-xs text-primary">LGPD Criptografado &bull; Markdown</span>
          <h2 class="text-lg font-semibold text-slate-900 mt-1">Relatórios &mdash; ${escapeHtml(p.full_name)}</h2>
          <p class="text-xs text-slate-500">
            Total: ${r.total} &bull; Realizadas: ${r.realizadas} &bull; Confirmadas: ${r.confirmadas} &bull; Canceladas: ${r.canceladas}
          </p>
        </div>
        <button type="button" class="btn btn-ghost btn-xs no-print" hx-on:click="document.getElementById('modal-root').close()">✕</button>
      </header>

      <div class="flex justify-between items-center border-b border-base-200 pb-3 no-print">
        <span class="text-xs text-slate-600">${rels.length} relatório(s) salvo(s)</span>
        <a href="/painel-psicologo/pacientes/${p.id}/relatorios/novo"
           target="_blank" rel="noopener noreferrer"
           class="btn btn-primary btn-sm">
          + Novo relatório
        </a>
      </div>

      <div class="space-y-2 max-h-80 overflow-y-auto">
        ${relListHtml || '<p class="text-xs text-slate-400 py-4 text-center">Nenhum relatório registrado ainda. Clique em "Novo relatório" para criar o primeiro.</p>'}
      </div>
    </div>
  `;
}

export function renderNovoRelatorioPage(
  user: any,
  paciente: any,
  errorMsg?: string,
  customTemplateMd?: string
): string {
  const tz = user?.time_zone || "America/Sao_Paulo";
  const hojeBr = new Intl.DateTimeFormat("pt-BR", {
    timeZone: tz,
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
  }).format(new Date());

  const defaultTemplateMd = `# Relatório Clínico

- **Paciente:** ${paciente.full_name}
- **Data:** ${hojeBr}

## Queixa / Demanda Principal


## Anotações da Sessão


## Encaminhamentos / Observações
`;

  const templateMd = customTemplateMd && customTemplateMd.trim()
    ? customTemplateMd
        .replace(/\{paciente_nome\}/g, paciente.full_name)
        .replace(/\{data\}/g, hojeBr)
        .replace(/\{psicologo_nome\}/g, user?.full_name ?? "")
    : defaultTemplateMd;

  const content = `
    <div class="max-w-5xl mx-auto space-y-6">
      <header class="flex flex-wrap items-center justify-between gap-3">
        <div>
          <span class="badge badge-outline badge-xs text-primary">Markdown &bull; LGPD Criptografado</span>
          <h1 class="text-2xl font-semibold text-slate-900 mt-1">Novo Relatório &mdash; ${escapeHtml(paciente.full_name)}</h1>
          <p class="text-sm text-slate-500">Data do relatório: <strong>${escapeHtml(hojeBr)}</strong></p>
        </div>
        <a href="/painel-psicologo/pacientes" class="btn btn-outline btn-sm">Voltar para Pacientes</a>
      </header>

      ${errorMsg ? `<div role="alert" class="alert alert-error text-sm">${escapeHtml(errorMsg)}</div>` : ""}

      <form method="post" action="/painel-psicologo/pacientes/${paciente.id}/relatorios/novo" class="space-y-4">
        <div class="card bg-base-100 border border-base-300 shadow-sm">
          <div class="card-body p-5 space-y-4">
            <div class="form-control">
              <label class="label py-1" for="rel-titulo"><span class="label-text text-xs font-semibold">Título do Relatório</span></label>
              <input id="rel-titulo" name="titulo" type="text" required
                     value="${escapeHtml(`Relatório de Sessão — ${paciente.full_name} (${hojeBr})`)}"
                     class="input input-bordered input-sm w-full" />
            </div>

            <div class="grid grid-cols-1 lg:grid-cols-2 gap-4">
              <div class="form-control">
                <label class="label py-1" for="rel-md">
                  <span class="label-text text-xs font-semibold">Editor Markdown (Anotações)</span>
                </label>
                <textarea id="rel-md" name="conteudo" required rows="16"
                          oninput="atualizarPreviewMd()"
                          class="textarea textarea-bordered font-mono text-sm w-full leading-relaxed">${escapeHtml(templateMd)}</textarea>
              </div>
              <div class="space-y-1">
                <span class="label-text text-xs font-semibold block py-1">Pré-visualização</span>
                <div id="rel-preview" class="hh-markdown p-4 bg-white border border-base-300 rounded-lg min-h-[360px] max-h-[420px] overflow-y-auto text-sm"></div>
              </div>
            </div>

            <div class="flex justify-end gap-2 pt-2 border-t border-base-200">
              <button type="submit" class="btn btn-primary">Salvar Relatório (Criptografado)</button>
            </div>
          </div>
        </div>
      </form>
    </div>

    <script>
      function escHtml(s) {
        return s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
      }
      function fmtInline(s) {
        return escHtml(s)
          .replace(/\`([^\`]+)\`/g, "<code>$1</code>")
          .replace(/\\*\\*([^*]+)\\*\\*/g, "<strong>$1</strong>")
          .replace(/\\*([^*]+)\\*/g, "<em>$1</em>");
      }
      function mdToHtml(md) {
        const lines = md.replace(/\\r\\n/g, "\\n").split("\\n");
        const out = [];
        let inUl = false;
        let inOl = false;
        const close = () => {
          if (inUl) { out.push("</ul>"); inUl = false; }
          if (inOl) { out.push("</ol>"); inOl = false; }
        };
        for (const line of lines) {
          const t = line.trim();
          if (!t) { close(); continue; }
          if (/^---+$/.test(t)) { close(); out.push("<hr />"); continue; }
          if (t.startsWith("### ")) { close(); out.push("<h3>" + fmtInline(t.slice(4)) + "</h3>"); continue; }
          if (t.startsWith("## ")) { close(); out.push("<h2>" + fmtInline(t.slice(3)) + "</h2>"); continue; }
          if (t.startsWith("# ")) { close(); out.push("<h1>" + fmtInline(t.slice(2)) + "</h1>"); continue; }
          if (t.startsWith("> ")) { close(); out.push("<blockquote>" + fmtInline(t.slice(2)) + "</blockquote>"); continue; }
          if (/^[-*]\\s+/.test(t)) {
            if (inOl) { out.push("</ol>"); inOl = false; }
            if (!inUl) { out.push("<ul>"); inUl = true; }
            out.push("<li>" + fmtInline(t.replace(/^[-*]\\s+/, "")) + "</li>");
            continue;
          }
          if (/^\\d+\\.\\s+/.test(t)) {
            if (inUl) { out.push("</ul>"); inUl = false; }
            if (!inOl) { out.push("<ol>"); inOl = true; }
            out.push("<li>" + fmtInline(t.replace(/^\\d+\\.\\s+/, "")) + "</li>");
            continue;
          }
          close();
          out.push("<p>" + fmtInline(t) + "</p>");
        }
        close();
        return out.join("\\n");
      }
      function atualizarPreviewMd() {
        const ta = document.getElementById("rel-md");
        const pv = document.getElementById("rel-preview");
        if (ta && pv) pv.innerHTML = mdToHtml(ta.value);
      }
      atualizarPreviewMd();
    </script>
  `;

  return renderLayout({
    title: `Novo Relatório — ${paciente.full_name}`,
    user,
    navItems: psicologoNav("pacientes"),
    content,
  });
}

export function renderVisualizarRelatorioPage(
  user: any,
  paciente: any,
  relatorio: any
): string {
  const tz = user?.time_zone || "America/Sao_Paulo";
  const dataBr = new Intl.DateTimeFormat("pt-BR", {
    timeZone: tz,
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
  }).format(new Date(relatorio.criado_em));

  const htmlBody = renderMarkdownToHtml(relatorio.conteudo ?? "");

  const content = `
    <div class="max-w-3xl mx-auto space-y-6">
      <header class="flex flex-wrap items-start justify-between gap-3 no-print">
        <div>
          <span class="badge badge-outline badge-xs text-primary">LGPD Criptografado &bull; Markdown</span>
          <h1 class="text-2xl font-semibold text-slate-900 mt-1">${escapeHtml(relatorio.titulo)}</h1>
          <p class="text-sm text-slate-500">
            Paciente: <strong>${escapeHtml(paciente.full_name)}</strong> &bull; Data: <strong>${escapeHtml(dataBr)}</strong>
          </p>
        </div>
        <div class="flex flex-wrap gap-2">
          <button type="button" class="btn btn-outline btn-sm" onclick="window.print()">Imprimir / PDF</button>
          <a href="/painel-psicologo/pacientes/${paciente.id}/relatorios/novo" class="btn btn-primary btn-sm">+ Novo relatório</a>
          <a href="/painel-psicologo/pacientes" class="btn btn-ghost btn-sm">Voltar</a>
        </div>
      </header>

      <article class="hh-print-sheet card bg-base-100 border border-base-300 shadow-sm">
        <div class="card-body p-6 sm:p-8 space-y-6">
          <div class="print-only" style="border-bottom: 2px solid #0f766e; padding-bottom: 12px; margin-bottom: 18px;">
            <div style="display: flex; justify-content: space-between; align-items: baseline;">
              <strong style="font-size: 16pt; color: #0f766e;">Health Hub &mdash; Relatório Clínico</strong>
              <span style="font-size: 9.5pt; color: #475569;">Emitido em ${escapeHtml(dataBr)}</span>
            </div>
            <div style="margin-top: 8px; font-size: 10pt; color: #1e293b;">
              <div><strong>Psicólogo(a):</strong> ${escapeHtml(user?.full_name ?? "")}</div>
              <div><strong>Paciente:</strong> ${escapeHtml(paciente.full_name)}</div>
              <div><strong>Título:</strong> ${escapeHtml(relatorio.titulo)}</div>
            </div>
          </div>

          <div class="hh-markdown">
            ${htmlBody}
          </div>

          <div class="print-only" style="border-top: 1px solid #cbd5e1; margin-top: 32px; padding-top: 14px; font-size: 9pt; color: #475569;">
            <div style="margin-top: 28px; width: 280px; border-top: 1px solid #334155; padding-top: 4px; color: #0f172a;">
              ${escapeHtml(user?.full_name ?? "")}
            </div>
            <p style="margin-top: 12px; font-size: 8.5pt; color: #64748b;">
              Documento confidencial protegido pela Lei Geral de Proteção de Dados (LGPD). Uso exclusivo para acompanhamento clínico.
            </p>
          </div>
        </div>
      </article>
    </div>
  `;

  return renderLayout({
    title: `${relatorio.titulo} — Relatório`,
    user,
    navItems: psicologoNav("pacientes"),
    content,
  });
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
