import { escapeHtml } from "../../lib/session";
import { renderLayout } from "../layouts/base";

const DIAS_SEMANA = ["Segunda-feira", "Terça-feira", "Quarta-feira", "Quinta-feira", "Sexta-feira"];

function formatarDataHoraLocal(iso: string, tz: string): { data: string; hora: string } {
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
}

export function renderPacienteDashboard(data: any, feedback?: { type: "success" | "error"; text: string }): string {
  const pac = data.paciente;
  const psi = data.psicologo;
  const prox = data.proxima_consulta;
  const resumo = data.resumo;
  const solPendente = data.solicitacao_horario_pendente;
  const tz = pac.time_zone || "America/Sao_Paulo";

  const proxInfo = prox ? formatarDataHoraLocal(prox.data_hora_inicio, tz) : null;
  const diaFixoLabel =
    pac.dia_semana_fixo !== null && pac.dia_semana_fixo !== undefined
      ? DIAS_SEMANA[pac.dia_semana_fixo] ?? "Não definido"
      : "Não definido";

  const content = `
    <div class="space-y-6">
      ${
        feedback
          ? `<div role="alert" class="alert ${feedback.type === "error" ? "alert-error" : "alert-success"} text-sm">${escapeHtml(feedback.text)}</div>`
          : ""
      }

      <!-- TOPO: Próxima Sessão + Link Google Meet -->
      <section aria-labelledby="next-session-heading">
        <article class="card bg-base-100 border border-base-300 border-l-4 border-l-primary shadow-sm">
          <div class="card-body">
            <div class="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
              <div class="space-y-1">
                <span class="text-xs uppercase tracking-wider font-semibold text-primary">Próxima Sessão</span>
                ${
                  prox && proxInfo
                    ? `
                  <h1 id="next-session-heading" class="text-2xl font-semibold text-slate-900 tabular-nums">
                    ${escapeHtml(proxInfo.data)} às ${escapeHtml(proxInfo.hora)}
                  </h1>
                  <p class="text-sm text-slate-500">
                    Fuso: ${escapeHtml(tz)} &bull; Psicólogo(a): ${escapeHtml(psi?.full_name ?? "Não atribuído")}
                  </p>
                `
                    : `
                  <h1 id="next-session-heading" class="text-xl font-semibold text-slate-700">
                    Nenhuma sessão futura confirmada
                  </h1>
                  <p class="text-sm text-slate-500">Solicite um reagendamento ou aguarde aprovação do seu psicólogo.</p>
                `
                }
              </div>

              ${
                prox?.link_reuniao
                  ? `<a href="${escapeHtml(prox.link_reuniao)}" target="_blank" rel="noopener noreferrer"
                        class="btn btn-primary">
                       Entrar no Google Meet
                     </a>`
                  : ""
              }
            </div>

            ${
              prox
                ? `
              <div class="flex flex-wrap gap-2 pt-4 border-t border-base-200 mt-3">
                <button type="button" class="btn btn-outline btn-sm"
                        hx-on:click="document.getElementById('dlg-reagendar-sessao').showModal()">
                  Remarcar Sessão
                </button>
                <form method="post" action="/paciente/consultas/${prox.id}/cancelar"
                      onsubmit="return confirm('Deseja realmente cancelar esta sessão?');">
                  <button type="submit" class="btn btn-outline btn-error btn-sm">Cancelar Sessão</button>
                </form>
              </div>
            `
                : ""
            }
          </div>
        </article>
      </section>

      <!-- Status Resumido -->
      <section aria-label="Resumo do tratamento" class="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div class="stat bg-base-100 border border-base-300 rounded-box">
          <div class="stat-title text-xs">Sessões Realizadas</div>
          <div class="stat-value text-2xl text-slate-800 tabular-nums">${resumo.consultas_realizadas}</div>
        </div>
        <div class="stat bg-base-100 border border-base-300 rounded-box">
          <div class="stat-title text-xs">Sessões Agendadas</div>
          <div class="stat-value text-2xl text-primary tabular-nums">${resumo.consultas_futuras}</div>
        </div>
        <div class="stat bg-base-100 border border-base-300 rounded-box">
          <div class="stat-title text-xs">Plano de Atendimento</div>
          <div class="stat-value text-xl capitalize text-slate-800">${escapeHtml(pac.tipo_recorrencia ?? "avulso")}</div>
        </div>
      </section>

      <!-- Horário Fixo -->
      <section aria-labelledby="fixed-schedule-heading">
        <article class="card bg-base-100 border border-base-300 shadow-sm">
          <div class="card-body">
            <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
              <div>
                <h2 id="fixed-schedule-heading" class="text-lg font-medium text-slate-900">Horário Fixo</h2>
                <p class="text-sm text-slate-600 mt-1">
                  ${escapeHtml(diaFixoLabel)} às <strong class="tabular-nums">${escapeHtml(pac.horario_fixo ?? "--:--")}</strong>
                  (${escapeHtml(pac.tipo_recorrencia ?? "semanal")})
                </p>
                ${
                  solPendente
                    ? `<p class="text-xs text-warning mt-2 font-medium">
                         Solicitação pendente de aprovação: ${escapeHtml(DIAS_SEMANA[solPendente.novo_dia_semana] ?? "")} às ${escapeHtml(solPendente.novo_horario)} (${escapeHtml(solPendente.novo_tipo_recorrencia)})
                       </p>`
                    : ""
                }
              </div>
              <button type="button" class="btn btn-outline btn-sm"
                      hx-on:click="document.getElementById('dlg-horario-fixo').showModal()">
                Remarcar Horário Fixo
              </button>
            </div>
          </div>
        </article>
      </section>
    </div>

    ${
      prox
        ? `
      <dialog id="dlg-reagendar-sessao" class="modal">
        <div class="modal-box bg-base-100">
          <h3 class="font-semibold text-lg">Solicitar Reagendamento de Sessão</h3>
          <p class="text-xs text-slate-500 mt-1">
            Reagendamentos exigem 24h de antecedência e aprovação do psicólogo responsável.
          </p>
          <form method="post" action="/paciente/consultas/${prox.id}/reagendar" class="space-y-4 mt-4">
            <div class="form-control">
              <label class="label" for="nova-data"><span class="label-text">Nova Data e Hora (hora cheia)</span></label>
              <input id="nova-data" name="data_hora_inicio" type="datetime-local" required class="input input-bordered w-full" />
            </div>
            <div class="modal-action">
              <button type="button" class="btn btn-ghost btn-sm"
                      hx-on:click="document.getElementById('dlg-reagendar-sessao').close()">Cancelar</button>
              <button type="submit" class="btn btn-primary btn-sm">Enviar Solicitação</button>
            </div>
          </form>
        </div>
      </dialog>
    `
        : ""
    }

    <dialog id="dlg-horario-fixo" class="modal">
      <div class="modal-box bg-base-100">
        <h3 class="font-semibold text-lg">Solicitar Alteração de Horário Fixo</h3>
        <p class="text-xs text-slate-500 mt-1">
          A alteração do seu horário fixo semanal/quinzenal será analisada pelo psicólogo responsável.
        </p>
        <form method="post" action="/paciente/horario-fixo/solicitar" class="space-y-3 mt-4">
          <div class="form-control">
            <label class="label"><span class="label-text">Plano</span></label>
            <select name="novo_tipo_recorrencia" class="select select-bordered w-full">
              <option value="semanal">Semanal</option>
              <option value="quinzenal">Quinzenal</option>
            </select>
          </div>
          <div class="form-control">
            <label class="label"><span class="label-text">Dia da Semana</span></label>
            <select name="novo_dia_semana" class="select select-bordered w-full">
              ${DIAS_SEMANA.map((d, i) => `<option value="${i}">${escapeHtml(d)}</option>`).join("")}
            </select>
          </div>
          <div class="form-control">
            <label class="label"><span class="label-text">Horário (08:00 às 17:00)</span></label>
            <select name="novo_horario" class="select select-bordered w-full">
              ${Array.from({ length: 10 }, (_, i) => {
                const h = `${String(i + 8).padStart(2, "0")}:00`;
                return `<option value="${h}">${h}</option>`;
              }).join("")}
            </select>
          </div>
          <div class="form-control">
            <label class="label"><span class="label-text">Justificativa (opcional)</span></label>
            <input name="justificativa" type="text" maxlength="255" class="input input-bordered w-full" />
          </div>
          <div class="modal-action">
            <button type="button" class="btn btn-ghost btn-sm"
                    hx-on:click="document.getElementById('dlg-horario-fixo').close()">Fechar</button>
            <button type="submit" class="btn btn-primary btn-sm">Enviar Pedido</button>
          </div>
        </form>
      </div>
    </dialog>
  `;

  return renderLayout({
    title: "Painel do Paciente",
    user: { full_name: pac.full_name, tipo: "paciente", time_zone: tz },
    navItems: [{ label: "Meu Painel", href: "/painel-paciente", active: true }],
    content,
  });
}
