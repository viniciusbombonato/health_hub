import { apiRequest } from "./lib/api-client";
import { buildSessionCookie, clearSessionCookie, getCookie, SESSION_COOKIE } from "./lib/session";
import { renderConfirmarConsultaPublicPage, renderHomePage, renderLoginPage } from "./views/pages/auth";
import {
  renderConfigPerfilPage,
  renderConfigTemplatesPage,
  renderConfigWhatsappPage,
} from "./views/pages/configuracoes";
import { renderPacienteDashboard } from "./views/pages/paciente";
import {
  renderConsultaModalPartial,
  renderEditarPacienteModal,
  renderNovoPacientePage,
  renderNovoRelatorioPage,
  renderPacientesTableRows,
  renderPsicologoHome,
  renderPsicologoInsights,
  renderPsicologoPacientes,
  renderRelatoriosModal,
  renderVisualizarRelatorioPage,
} from "./views/pages/psicologo";

const PORT = Number(process.env.PORT ?? 3000);

function htmlResponse(html: string, status = 200, headers: Record<string, string> = {}): Response {
  return new Response(html, {
    status,
    headers: { "Content-Type": "text/html; charset=utf-8", ...headers },
  });
}

function redirect(location: string, headers: Record<string, string> = {}): Response {
  return new Response(null, { status: 303, headers: { Location: location, ...headers } });
}

async function getCurrentUser(token: string | null) {
  if (!token) return null;
  const res = await apiRequest("/auth/me", { token });
  return res.ok ? res.data : null;
}

Bun.serve({
  port: PORT,
  async fetch(req) {
    const url = new URL(req.url);
    const path = url.pathname;
    const method = req.method;
    const token = getCookie(req, SESSION_COOKIE);

    // Assets estáticos (Tailwind + DaisyUI + Design System + Motion)
    if (path === "/public/app.css") {
      const file = Bun.file("./src/public/app.css");
      if (await file.exists()) {
        return new Response(file, { headers: { "Content-Type": "text/css; charset=utf-8" } });
      }
      return new Response("CSS não compilado", { status: 404 });
    }
    if (path === "/public/design-system.css") {
      const file = Bun.file("./src/public/design-system.css");
      if (await file.exists()) {
        return new Response(file, { headers: { "Content-Type": "text/css; charset=utf-8" } });
      }
      return new Response("Design System CSS não encontrado", { status: 404 });
    }
    if (path === "/public/motion.js") {
      const file = Bun.file("./src/public/motion.js");
      if (await file.exists()) {
        return new Response(file, { headers: { "Content-Type": "application/javascript; charset=utf-8" } });
      }
      return new Response("motion.js não encontrado", { status: 404 });
    }
    if (path === "/public/landing.js") {
      const file = Bun.file("./src/public/landing.js");
      if (await file.exists()) {
        return new Response(file, { headers: { "Content-Type": "application/javascript; charset=utf-8" } });
      }
      return new Response("landing.js não encontrado", { status: 404 });
    }

    // Home e Login
    if (path === "/" && method === "GET") {
      return htmlResponse(renderHomePage());
    }
    if (path === "/login" && method === "GET") {
      return htmlResponse(renderLoginPage());
    }

    if (path === "/auth/login" && method === "POST") {
      const form = await req.formData();
      const username = String(form.get("username") ?? "");
      const password = String(form.get("password") ?? "");
      const res = await apiRequest("/auth/login", {
        method: "POST",
        body: { username, password },
      });
      if (!res.ok) {
        return htmlResponse(renderLoginPage(res.errorMessage ?? "Credenciais inválidas."), 401);
      }
      const dest = res.data.user.tipo === "psicologo" ? "/painel-psicologo" : "/painel-paciente";
      return redirect(dest, { "Set-Cookie": buildSessionCookie(res.data.access_token) });
    }

    if (path === "/auth/logout" && method === "POST") {
      return redirect("/login", { "Set-Cookie": clearSessionCookie() });
    }

    // Confirmação pública em 1 clique (não invasiva, sem login)
    if (path === "/confirmar-consulta" && method === "GET") {
      const confirmToken = url.searchParams.get("token") ?? "";
      if (!confirmToken) {
        return htmlResponse(
          renderConfirmarConsultaPublicPage({ errorMsg: "Link de confirmação inválido ou ausente." }),
          400
        );
      }
      const res = await apiRequest(`/public/confirmar-consulta?token=${encodeURIComponent(confirmToken)}`);
      if (!res.ok) {
        return htmlResponse(
          renderConfirmarConsultaPublicPage({ errorMsg: res.errorMessage ?? "Link inválido ou expirado." }),
          res.status
        );
      }
      return htmlResponse(renderConfirmarConsultaPublicPage({ token: confirmToken, data: res.data }));
    }

    if (path === "/confirmar-consulta" && method === "POST") {
      const form = await req.formData();
      const confirmToken = String(form.get("token") ?? "");
      const res = await apiRequest("/public/confirmar-consulta", {
        method: "POST",
        body: { token: confirmToken },
      });
      if (!res.ok) {
        return htmlResponse(
          renderConfirmarConsultaPublicPage({ errorMsg: res.errorMessage ?? "Não foi possível confirmar." }),
          res.status
        );
      }
      return htmlResponse(
        renderConfirmarConsultaPublicPage({ token: confirmToken, data: res.data, confirmada: true })
      );
    }

    // Rotas do Paciente
    if (path === "/painel-paciente" && method === "GET") {
      const user = await getCurrentUser(token);
      if (!user) return redirect("/login");
      if (user.tipo !== "paciente") return redirect("/painel-psicologo");
      const dash = await apiRequest("/paciente/dashboard", { token });
      if (!dash.ok) return htmlResponse(renderLoginPage(dash.errorMessage), 401);
      const msg = url.searchParams.get("msg");
      const err = url.searchParams.get("err");
      const feedback = err
        ? { type: "error" as const, text: err }
        : msg
        ? { type: "success" as const, text: msg }
        : undefined;
      return htmlResponse(renderPacienteDashboard(dash.data, feedback));
    }

    const pacReagendarMatch = path.match(/^\/paciente\/consultas\/(\d+)\/reagendar$/);
    if (pacReagendarMatch && method === "POST") {
      const form = await req.formData();
      const rawDt = String(form.get("data_hora_inicio") ?? "");
      const isoDt = rawDt ? new Date(rawDt).toISOString() : "";
      const res = await apiRequest(`/paciente/consultas/${pacReagendarMatch[1]}/reagendar`, {
        method: "POST",
        token,
        body: { data_hora_inicio: isoDt },
      });
      const param = res.ok
        ? `msg=${encodeURIComponent("Solicitação de reagendamento enviada para aprovação.")}`
        : `err=${encodeURIComponent(res.errorMessage ?? "Erro ao reagendar.")}`;
      return redirect(`/painel-paciente?${param}`);
    }

    const pacCancelarMatch = path.match(/^\/paciente\/consultas\/(\d+)\/cancelar$/);
    if (pacCancelarMatch && method === "POST") {
      const res = await apiRequest(`/paciente/consultas/${pacCancelarMatch[1]}/cancelar`, {
        method: "POST",
        token,
      });
      const param = res.ok
        ? `msg=${encodeURIComponent("Sessão cancelada.")}`
        : `err=${encodeURIComponent(res.errorMessage ?? "Erro ao cancelar.")}`;
      return redirect(`/painel-paciente?${param}`);
    }

    if (path === "/paciente/horario-fixo/solicitar" && method === "POST") {
      const form = await req.formData();
      const res = await apiRequest("/paciente/horario-fixo/solicitar", {
        method: "POST",
        token,
        body: {
          novo_tipo_recorrencia: String(form.get("novo_tipo_recorrencia") ?? "semanal"),
          novo_dia_semana: Number(form.get("novo_dia_semana") ?? 0),
          novo_horario: String(form.get("novo_horario") ?? "09:00"),
          justificativa: String(form.get("justificativa") ?? "") || null,
        },
      });
      const param = res.ok
        ? `msg=${encodeURIComponent("Solicitação de horário fixo enviada para aprovação.")}`
        : `err=${encodeURIComponent(res.errorMessage ?? "Erro na solicitação.")}`;
      return redirect(`/painel-paciente?${param}`);
    }

    // Rotas do Psicólogo
    if (path.startsWith("/painel-psicologo") || path.startsWith("/psicologo") || path.startsWith("/partials/psicologo")) {
      const user = await getCurrentUser(token);
      if (!user) return redirect("/login");
      if (user.tipo !== "psicologo") return redirect("/painel-paciente");

      if (path === "/painel-psicologo" && method === "GET") {
        const weekStart = url.searchParams.get("week_start");
        const q = weekStart ? `?week_start=${encodeURIComponent(weekStart)}` : "";
        const [home, integracoes] = await Promise.all([
          apiRequest(`/psicologo/home${q}`, { token }),
          apiRequest("/psicologo/integracoes/status", { token }),
        ]);
        const googleParam = url.searchParams.get("google");
        const msgParam = url.searchParams.get("msg");
        const errParam = url.searchParams.get("err");
        let banner: { type: "success" | "error"; text: string } | undefined;
        if (googleParam === "conectado") {
          banner = { type: "success", text: "Google Meet conectado com sucesso!" };
        } else if (googleParam === "erro") {
          banner = { type: "error", text: "Não foi possível conectar o Google Meet." };
        } else if (msgParam) {
          banner = { type: "success", text: msgParam };
        } else if (errParam) {
          banner = { type: "error", text: errParam };
        }
        return htmlResponse(renderPsicologoHome(user, home.data, integracoes.data, banner));
      }

      if (path === "/psicologo/integracoes/google/connect" && method === "GET") {
        const res = await apiRequest("/psicologo/integracoes/google/connect", { token });
        if (res.ok && res.data?.auth_url) {
          return redirect(res.data.auth_url);
        }
        return redirect(`/painel-psicologo?err=${encodeURIComponent(res.errorMessage ?? "Erro ao conectar Google.")}`);
      }

      if (path === "/painel-psicologo/insights" && method === "GET") {
        const ins = await apiRequest("/psicologo/insights", { token });
        return htmlResponse(renderPsicologoInsights(user, ins.data));
      }

      if (path === "/painel-psicologo/pacientes" && method === "GET") {
        const pacs = await apiRequest("/psicologo/pacientes", { token });
        return htmlResponse(renderPsicologoPacientes(user, pacs.data));
      }

      const novoRelMatch = path.match(/^\/painel-psicologo\/pacientes\/(\d+)\/relatorios\/novo$/);
      if (novoRelMatch && method === "GET") {
        const pacId = novoRelMatch[1];
        const [rels, cfg] = await Promise.all([
          apiRequest(`/psicologo/pacientes/${pacId}/relatorios`, { token }),
          apiRequest("/psicologo/configuracoes", { token }),
        ]);
        if (!rels.ok || !rels.data?.paciente) {
          return htmlResponse("Paciente não encontrado.", rels.status || 404);
        }
        return htmlResponse(
          renderNovoRelatorioPage(user, rels.data.paciente, undefined, cfg.ok ? cfg.data?.template_relatorio_md : undefined)
        );
      }

      if (novoRelMatch && method === "POST") {
        const pacId = novoRelMatch[1];
        const form = await req.formData();
        const titulo = String(form.get("titulo") ?? "").trim();
        const conteudo = String(form.get("conteudo") ?? "");
        const res = await apiRequest(`/psicologo/pacientes/${pacId}/relatorios`, {
          method: "POST",
          token,
          body: { titulo, conteudo },
        });
        if (!res.ok) {
          const [rels, cfg] = await Promise.all([
            apiRequest(`/psicologo/pacientes/${pacId}/relatorios`, { token }),
            apiRequest("/psicologo/configuracoes", { token }),
          ]);
          if (!rels.ok || !rels.data?.paciente) {
            return htmlResponse("Paciente não encontrado.", 404);
          }
          return htmlResponse(
            renderNovoRelatorioPage(
              user,
              rels.data.paciente,
              res.errorMessage ?? "Erro ao salvar relatório.",
              cfg.ok ? cfg.data?.template_relatorio_md : undefined
            ),
            res.status
          );
        }
        return redirect(`/painel-psicologo/pacientes/${pacId}/relatorios/${res.data.id}`);
      }

      const verRelMatch = path.match(/^\/painel-psicologo\/pacientes\/(\d+)\/relatorios\/(\d+)$/);
      if (verRelMatch && method === "GET") {
        const [, pacId, relId] = verRelMatch;
        const rels = await apiRequest(`/psicologo/pacientes/${pacId}/relatorios`, { token });
        if (!rels.ok || !rels.data?.paciente) {
          return htmlResponse("Paciente não encontrado.", rels.status || 404);
        }
        const rel = (rels.data.relatorios ?? []).find((x: any) => String(x.id) === relId);
        if (!rel) {
          return htmlResponse("Relatório não encontrado.", 404);
        }
        return htmlResponse(renderVisualizarRelatorioPage(user, rels.data.paciente, rel));
      }

      if (path === "/painel-psicologo/novo-paciente" && method === "GET") {
        const msg = url.searchParams.get("msg") ?? undefined;
        const err = url.searchParams.get("err") ?? undefined;
        return htmlResponse(renderNovoPacientePage(user, undefined, err, msg));
      }

      const postBoasVindas = path.match(/^\/psicologo\/pacientes\/(\d+)\/enviar-boas-vindas$/);
      if (postBoasVindas && method === "POST") {
        const form = await req.formData();
        const res = await apiRequest(`/psicologo/pacientes/${postBoasVindas[1]}/enviar-boas-vindas`, {
          method: "POST",
          token,
          body: { mensagem: String(form.get("mensagem") ?? "") },
        });
        const param = res.ok
          ? `msg=${encodeURIComponent("Mensagem de boas-vindas enviada via WhatsApp!")}`
          : `err=${encodeURIComponent(res.errorMessage ?? "Erro ao enviar mensagem via WhatsApp.")}`;
        return redirect(`/painel-psicologo/novo-paciente?${param}`);
      }

      if (path === "/psicologo/pacientes/novo" && method === "POST") {
        const form = await req.formData();
        const formValues = {
          full_name: String(form.get("full_name") ?? ""),
          age: String(form.get("age") ?? "18"),
          phone: String(form.get("phone") ?? ""),
          country: String(form.get("country") ?? "BR"),
          time_zone: String(form.get("time_zone") ?? "America/Sao_Paulo"),
          tipo_recorrencia: String(form.get("tipo_recorrencia") ?? "semanal"),
          dia_semana_fixo: String(form.get("dia_semana_fixo") ?? "0"),
          horario_fixo: String(form.get("horario_fixo") ?? "09:00"),
        };
        const res = await apiRequest("/psicologo/pacientes", {
          method: "POST",
          token,
          body: {
            ...formValues,
            age: Number(formValues.age),
            dia_semana_fixo: Number(formValues.dia_semana_fixo),
          },
        });
        if (!res.ok) {
          return htmlResponse(
            renderNovoPacientePage(user, undefined, res.errorMessage, undefined, formValues),
            res.status
          );
        }
        return htmlResponse(renderNovoPacientePage(user, res.data));
      }

      // Partials HTMX4
      const partialConsulta = path.match(/^\/partials\/psicologo\/consultas\/(\d+)$/);
      if (partialConsulta && method === "GET") {
        const det = await apiRequest(`/psicologo/consultas/${partialConsulta[1]}`, { token });
        if (!det.ok) return htmlResponse(`<p class="text-error">${det.errorMessage}</p>`, det.status);
        return htmlResponse(renderConsultaModalPartial(det.data, user.time_zone));
      }

      if (path === "/partials/psicologo/pacientes" && method === "GET") {
        const q = url.searchParams.get("q") ?? "";
        const pacs = await apiRequest(`/psicologo/pacientes?q=${encodeURIComponent(q)}`, { token });
        return htmlResponse(renderPacientesTableRows(pacs.data ?? []));
      }

      const partialEditPac = path.match(/^\/partials\/psicologo\/pacientes\/(\d+)\/editar$/);
      if (partialEditPac && method === "GET") {
        const pacs = await apiRequest("/psicologo/pacientes", { token });
        const found = (pacs.data ?? []).find((x: any) => String(x.id) === partialEditPac[1]);
        if (!found) return htmlResponse("<p>Paciente não encontrado.</p>", 404);
        return htmlResponse(renderEditarPacienteModal(found));
      }

      const partialRel = path.match(/^\/partials\/psicologo\/pacientes\/(\d+)\/relatorios$/);
      if (partialRel && method === "GET") {
        const rels = await apiRequest(`/psicologo/pacientes/${partialRel[1]}/relatorios`, { token });
        if (!rels.ok) return htmlResponse(`<p class="text-error">${rels.errorMessage}</p>`, rels.status);
        return htmlResponse(renderRelatoriosModal(rels.data, user.time_zone));
      }
      if (partialRel && method === "POST") {
        const form = await req.formData();
        await apiRequest(`/psicologo/pacientes/${partialRel[1]}/relatorios`, {
          method: "POST",
          token,
          body: {
            titulo: String(form.get("titulo") ?? ""),
            conteudo: String(form.get("conteudo") ?? ""),
          },
        });
        const rels = await apiRequest(`/psicologo/pacientes/${partialRel[1]}/relatorios`, { token });
        return htmlResponse(renderRelatoriosModal(rels.data, user.time_zone));
      }

      const partialDelRel = path.match(/^\/partials\/psicologo\/pacientes\/(\d+)\/relatorios\/(\d+)\/excluir$/);
      if (partialDelRel && method === "POST") {
        const form = await req.formData();
        const confirmacao = String(form.get("confirmacao") ?? "").trim();
        if (confirmacao === "EXCLUIR") {
          await apiRequest(`/psicologo/pacientes/${partialDelRel[1]}/relatorios/${partialDelRel[2]}`, {
            method: "DELETE",
            token,
          });
        }
        const rels = await apiRequest(`/psicologo/pacientes/${partialDelRel[1]}/relatorios`, { token });
        return htmlResponse(renderRelatoriosModal(rels.data, user.time_zone));
      }

      // Ações POST do Psicólogo
      const postEditPac = path.match(/^\/psicologo\/pacientes\/(\d+)\/editar$/);
      if (postEditPac && method === "POST") {
        const form = await req.formData();
        const patchBody: Record<string, any> = {
          phone: String(form.get("phone") ?? ""),
          tipo_recorrencia: String(form.get("tipo_recorrencia") ?? "semanal"),
          dia_semana_fixo: Number(form.get("dia_semana_fixo") ?? 0),
          horario_fixo: String(form.get("horario_fixo") ?? "09:00"),
          ativo: form.get("ativo") === "true",
        };
        if (form.has("link_meet_padrao")) {
          patchBody.link_meet_padrao = String(form.get("link_meet_padrao") ?? "") || null;
        }
        await apiRequest(`/psicologo/pacientes/${postEditPac[1]}`, {
          method: "PATCH",
          token,
          body: patchBody,
        });
        return redirect("/painel-psicologo/pacientes");
      }

      // Configurações do Psicólogo (engrenagem -> navbar lateral)
      if (path === "/painel-psicologo/configuracoes" && method === "GET") {
        return redirect("/painel-psicologo/configuracoes/whatsapp");
      }

      if (path === "/painel-psicologo/configuracoes/whatsapp" && method === "GET") {
        const cfg = await apiRequest("/psicologo/configuracoes", { token });
        const msg = url.searchParams.get("msg");
        const err = url.searchParams.get("err");
        const feedback = err
          ? { type: "error" as const, text: err }
          : msg
          ? { type: "success" as const, text: msg }
          : undefined;
        return htmlResponse(renderConfigWhatsappPage(user, cfg.data, feedback));
      }

      if (path === "/painel-psicologo/configuracoes/whatsapp" && method === "POST") {
        const form = await req.formData();
        const body: Record<string, any> = {
          evolution_api_url: String(form.get("evolution_api_url") ?? ""),
          evolution_instance: String(form.get("evolution_instance") ?? ""),
        };
        const apiKey = String(form.get("evolution_api_key") ?? "").trim();
        if (apiKey) body.evolution_api_key = apiKey;
        const res = await apiRequest("/psicologo/configuracoes/whatsapp", {
          method: "PUT",
          token,
          body,
        });
        const param = res.ok
          ? `msg=${encodeURIComponent("Configurações de WhatsApp salvas com sucesso!")}`
          : `err=${encodeURIComponent(res.errorMessage ?? "Erro ao salvar configurações.")}`;
        return redirect(`/painel-psicologo/configuracoes/whatsapp?${param}`);
      }

      if (path === "/painel-psicologo/configuracoes/whatsapp/testar" && method === "POST") {
        const res = await apiRequest("/psicologo/configuracoes/whatsapp/testar", {
          method: "POST",
          token,
        });
        let param = `err=${encodeURIComponent(res.errorMessage ?? "Falha ao testar conexão.")}`;
        if (res.ok) {
          if (res.data?.conectada) {
            param = `msg=${encodeURIComponent("WhatsApp conectado com sucesso!")}`;
          } else if (!res.data?.configurada) {
            param = `msg=${encodeURIComponent("Modo Simulação ativo (preencha URL, Instância e API Key para conectar).")}`;
          } else {
            param = `err=${encodeURIComponent(`Status retornado pela Evolution API: ${res.data?.estado ?? "desconhecido"}`)}`;
          }
        }
        return redirect(`/painel-psicologo/configuracoes/whatsapp?${param}`);
      }

      if (path === "/painel-psicologo/configuracoes/templates" && method === "GET") {
        const cfg = await apiRequest("/psicologo/configuracoes", { token });
        const msg = url.searchParams.get("msg");
        const err = url.searchParams.get("err");
        const feedback = err
          ? { type: "error" as const, text: err }
          : msg
          ? { type: "success" as const, text: msg }
          : undefined;
        return htmlResponse(renderConfigTemplatesPage(user, cfg.data, feedback));
      }

      if (path === "/painel-psicologo/configuracoes/templates" && method === "POST") {
        const form = await req.formData();
        const restaurar = form.get("restaurar_padroes") === "true";
        const res = await apiRequest("/psicologo/configuracoes/templates", {
          method: "PUT",
          token,
          body: restaurar
            ? { restaurar_padroes: true }
            : {
                template_relatorio_md: String(form.get("template_relatorio_md") ?? ""),
                template_msg_confirmacao_prevista: String(form.get("template_msg_confirmacao_prevista") ?? ""),
                template_msg_confirmacao_1d: String(form.get("template_msg_confirmacao_1d") ?? ""),
                template_msg_lembrete_2h: String(form.get("template_msg_lembrete_2h") ?? ""),
              },
        });
        const param = res.ok
          ? `msg=${encodeURIComponent(restaurar ? "Templates restaurados para o padrão!" : "Templates salvos com sucesso!")}`
          : `err=${encodeURIComponent(res.errorMessage ?? "Erro ao salvar templates.")}`;
        return redirect(`/painel-psicologo/configuracoes/templates?${param}`);
      }

      if (path === "/painel-psicologo/configuracoes/perfil" && method === "GET") {
        const msg = url.searchParams.get("msg");
        const err = url.searchParams.get("err");
        const feedback = err
          ? { type: "error" as const, text: err }
          : msg
          ? { type: "success" as const, text: msg }
          : undefined;
        return htmlResponse(renderConfigPerfilPage(user, feedback));
      }

      if (path === "/painel-psicologo/configuracoes/perfil" && method === "POST") {
        const form = await req.formData();
        const res = await apiRequest("/psicologo/perfil", {
          method: "PATCH",
          token,
          body: {
            full_name: String(form.get("full_name") ?? ""),
            age: Number(form.get("age") ?? 30),
            phone: String(form.get("phone") ?? ""),
            country: String(form.get("country") ?? "BR"),
            time_zone: String(form.get("time_zone") ?? "America/Sao_Paulo"),
          },
        });
        const param = res.ok
          ? `msg=${encodeURIComponent("Perfil atualizado com sucesso!")}`
          : `err=${encodeURIComponent(res.errorMessage ?? "Erro ao atualizar perfil.")}`;
        return redirect(`/painel-psicologo/configuracoes/perfil?${param}`);
      }

      if (path === "/painel-psicologo/configuracoes/perfil/senha" && method === "POST") {
        const form = await req.formData();
        const res = await apiRequest("/auth/change-password", {
          method: "POST",
          token,
          body: {
            current_password: String(form.get("current_password") ?? ""),
            new_password: String(form.get("new_password") ?? ""),
          },
        });
        const param = res.ok
          ? `msg=${encodeURIComponent("Senha alterada com sucesso!")}`
          : `err=${encodeURIComponent(res.errorMessage ?? "Erro ao alterar senha.")}`;
        return redirect(`/painel-psicologo/configuracoes/perfil?${param}`);
      }

      if (path === "/psicologo/consultas/projetada/enviar-confirmacao" && method === "POST") {
        const form = await req.formData();
        const weekStart = String(form.get("week_start") ?? "");
        const apenasConfirmar = form.get("apenas_confirmar") === "true";
        const res = await apiRequest("/psicologo/consultas/projetada/enviar-confirmacao", {
          method: "POST",
          token,
          body: {
            paciente_id: Number(form.get("paciente_id")),
            data_hora_inicio: String(form.get("data_hora_inicio") ?? ""),
            apenas_confirmar: apenasConfirmar,
          },
        });
        const wsQuery = weekStart ? `week_start=${encodeURIComponent(weekStart)}&` : "";
        const msgOk = apenasConfirmar
          ? "Sessão confirmada na agenda!"
          : "Mensagem de confirmação enviada ao paciente com link de 1 clique!";
        const param = res.ok
          ? `${wsQuery}msg=${encodeURIComponent(msgOk)}`
          : `${wsQuery}err=${encodeURIComponent(res.errorMessage ?? "Erro ao processar confirmação.")}`;
        return redirect(`/painel-psicologo?${param}`);
      }

      const postConsultaStatus = path.match(/^\/psicologo\/consultas\/(\d+)\/status$/);
      if (postConsultaStatus && method === "POST") {
        const form = await req.formData();
        const statusNovo = String(form.get("status") ?? "");
        const res = await apiRequest(`/psicologo/consultas/${postConsultaStatus[1]}/status`, {
          method: "PATCH",
          token,
          body: { status: statusNovo },
        });
        const param = res.ok
          ? `msg=${encodeURIComponent(`Status da consulta atualizado para ${statusNovo}!`)}`
          : `err=${encodeURIComponent(res.errorMessage ?? "Erro ao atualizar status.")}`;
        return redirect(`/painel-psicologo?${param}`);
      }

      const postConsultaAction = path.match(/^\/psicologo\/consultas\/(\d+)\/(aprovar|recusar|cancelar|reagendar|lembrete|sugerir-horarios)$/);
      if (postConsultaAction && method === "POST") {
        const [, id, action] = postConsultaAction;
        if (action === "reagendar") {
          const form = await req.formData();
          const rawDt = String(form.get("data_hora_inicio") ?? "");
          await apiRequest(`/psicologo/consultas/${id}/reagendar`, {
            method: "PATCH",
            token,
            body: { data_hora_inicio: rawDt ? new Date(rawDt).toISOString() : "" },
          });
        } else if (action === "sugerir-horarios") {
          const form = await req.formData();
          const op1 = String(form.get("opcao_1") ?? "");
          const op2 = String(form.get("opcao_2") ?? "");
          const extra = String(form.get("mensagem_extra") ?? "").trim() || null;
          const res = await apiRequest(`/psicologo/consultas/${id}/sugerir-horarios`, {
            method: "POST",
            token,
            body: {
              opcao_1: op1 ? new Date(op1).toISOString() : "",
              opcao_2: op2 ? new Date(op2).toISOString() : "",
              mensagem_extra: extra,
            },
          });
          const param = res.ok
            ? `msg=${encodeURIComponent("Sugestões de horários enviadas via WhatsApp!")}`
            : `err=${encodeURIComponent(res.errorMessage ?? "Erro ao enviar sugestões.")}`;
          return redirect(`/painel-psicologo?${param}`);
        } else if (action === "recusar") {
          await apiRequest(`/psicologo/consultas/${id}/recusar`, {
            method: "POST",
            token,
            body: { justificativa: "Recusado pelo psicólogo." },
          });
        } else if (action === "lembrete") {
          const res = await apiRequest(`/psicologo/consultas/${id}/lembrete`, { method: "POST", token });
          const param = res.ok
            ? `msg=${encodeURIComponent("Lembrete enviado via WhatsApp!")}`
            : `err=${encodeURIComponent(res.errorMessage ?? "Erro ao enviar lembrete.")}`;
          return redirect(`/painel-psicologo?${param}`);
        } else {
          await apiRequest(`/psicologo/consultas/${id}/${action}`, { method: "POST", token });
        }
        return redirect("/painel-psicologo");
      }

      const postHorarioAction = path.match(/^\/psicologo\/horario-fixo\/(\d+)\/(aprovar|recusar)$/);
      if (postHorarioAction && method === "POST") {
        const [, id, action] = postHorarioAction;
        await apiRequest(`/psicologo/horario-fixo/${id}/${action}`, {
          method: "POST",
          token,
          body: action === "recusar" ? { justificativa: "Indisponível no momento." } : undefined,
        });
        return redirect("/painel-psicologo");
      }
    }

    return new Response("Página não encontrada", { status: 404 });
  },
});

console.log(`Health Hub Frontend BFF (Bun) rodando em http://localhost:${PORT}`);
