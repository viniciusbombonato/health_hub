import { renderLayout } from "../layouts/base";

export function renderLandingPage(): string {
  const content = `
    <!-- Frente A: Hero Showcase (Apple-style Parallax + Liquid Glass) -->
    <section class="hh-landing-hero">
      <div style="max-width: 960px; margin: 0 auto; position: relative; z-index: 2;">
        <div class="hh-glass-chip" style="margin-bottom: 1.5rem;">
          <span style="display: inline-block; width: 7px; height: 7px; border-radius: 9999px; background-color: #16a34a;"></span>
          Agendamento &amp; Gestão de Pacientes para Psicólogos
        </div>

        <h1 class="hh-hero-title">
          Sua agenda clínica organizada com <span>calma, clareza e privacidade.</span>
        </h1>

        <p class="hh-hero-sub">
          Gerencie consultas recorrentes semanais e quinzenais, confirme sessões no WhatsApp sem ler conversas,
          proteja prontuários em Markdown com criptografia LGPD e acompanhe seu consultório em um único lugar.
        </p>

        <div style="display: flex; flex-wrap: wrap; justify-content: center; gap: 0.85rem; margin-top: 2rem;">
          <a href="/login" class="hh-clay-btn-primary hh-specular">
            Acessar Painel
          </a>
          <a href="#como-funciona" class="hh-glass-pill">
            Como funciona &darr;
          </a>
        </div>
      </div>

      <!-- Layered HTML/CSS App Mockup (Hero Parallax) -->
      <div class="hh-hero-stage">
        <div class="hh-float-badge hh-parallax-float" style="top: 18%; left: -18px; z-index: 3;">
          <span style="display: inline-flex; width: 22px; height: 22px; border-radius: 9999px; align-items: center; justify-content: center; background-color: #dcfce7; color: #15803d; font-size: 12px;">&#10003;</span>
          Confirmação em 1 clique &bull; Sem ler conversas
        </div>

        <div class="hh-float-badge hh-parallax-float" style="bottom: 16%; right: -16px; z-index: 3;">
          <span style="display: inline-flex; width: 22px; height: 22px; border-radius: 9999px; align-items: center; justify-content: center; background-color: #f0fdfa; color: #0f766e; font-size: 12px;">&#127757;</span>
          Fuso horário automático (BR, PT, US, JP...)
        </div>

        <div class="hh-mockup-frame hh-specular hh-parallax-main">
          <!-- Window Top Bar -->
          <div style="display: flex; align-items: center; justify-content: space-between; padding: 0.5rem 0.75rem 0.85rem; border-bottom: 1px solid rgba(15,23,42,0.06);">
            <div style="display: flex; gap: 6px; align-items: center;">
              <span style="width: 10px; height: 10px; border-radius: 9999px; background-color: #fca5a5;"></span>
              <span style="width: 10px; height: 10px; border-radius: 9999px; background-color: #fcd34d;"></span>
              <span style="width: 10px; height: 10px; border-radius: 9999px; background-color: #86efac;"></span>
              <span style="margin-left: 0.6rem; font-size: 0.75rem; font-weight: 600; color: #475569;">Health Hub &mdash; Agenda Semanal</span>
            </div>
            <div style="display: flex; gap: 0.4rem;">
              <span style="padding: 2px 9px; border-radius: 9999px; background-color: #16a34a; color: #fff; font-size: 0.68rem; font-weight: 600;">Home</span>
              <span style="padding: 2px 9px; border-radius: 9999px; background-color: #f1f5f9; color: #475569; font-size: 0.68rem;">Insights</span>
              <span style="padding: 2px 9px; border-radius: 9999px; background-color: #f1f5f9; color: #475569; font-size: 0.68rem;">Pacientes</span>
            </div>
          </div>

          <!-- Mockup Calendar Grid -->
          <div style="padding: 1rem 0.4rem 0.25rem; overflow-x: auto;">
            <div style="display: grid; grid-template-columns: 58px repeat(5, minmax(115px, 1fr)); gap: 0.45rem; font-size: 0.72rem;">
              <div></div>
              <div style="text-align: center; font-weight: 600; color: #334155; padding: 0.35rem; background: #f8fafc; border-radius: 0.5rem;">Seg</div>
              <div style="text-align: center; font-weight: 600; color: #334155; padding: 0.35rem; background: #f8fafc; border-radius: 0.5rem;">Ter</div>
              <div style="text-align: center; font-weight: 600; color: #334155; padding: 0.35rem; background: #f8fafc; border-radius: 0.5rem;">Qua</div>
              <div style="text-align: center; font-weight: 600; color: #334155; padding: 0.35rem; background: #f8fafc; border-radius: 0.5rem;">Qui</div>
              <div style="text-align: center; font-weight: 600; color: #334155; padding: 0.35rem; background: #f8fafc; border-radius: 0.5rem;">Sex</div>

              <div style="text-align: center; color: #64748b; font-weight: 500; padding-top: 0.6rem;">09:00</div>
              <div class="hh-cal-confirmada" style="padding: 0.45rem; border-radius: 0.5rem;">
                <div style="font-weight: 600;">Ana Beatriz</div>
                <div style="font-size: 0.65rem; opacity: 0.85;">semanal &bull; confirmada</div>
              </div>
              <div style="background: rgba(248,250,252,0.7); border-radius: 0.5rem;"></div>
              <div class="hh-cal-realizada" style="padding: 0.45rem; border-radius: 0.5rem;">
                <div style="font-weight: 600;">Camila M.</div>
                <div style="font-size: 0.65rem; opacity: 0.85;">semanal &bull; realizada</div>
              </div>
              <div class="hh-cal-projetada" style="padding: 0.45rem; border-radius: 0.5rem;">
                <div style="font-weight: 600;">Juliana R.</div>
                <div style="font-size: 0.65rem; opacity: 0.85;">prevista (fixo)</div>
              </div>
              <div style="background: rgba(248,250,252,0.7); border-radius: 0.5rem;"></div>

              <div style="text-align: center; color: #64748b; font-weight: 500; padding-top: 0.6rem;">10:00</div>
              <div style="background: rgba(248,250,252,0.7); border-radius: 0.5rem;"></div>
              <div class="hh-cal-pendente" style="padding: 0.45rem; border-radius: 0.5rem;">
                <div style="font-weight: 600;">Mariana C.</div>
                <div style="font-size: 0.65rem; opacity: 0.85;">quinzenal &bull; pendente</div>
              </div>
              <div style="background: rgba(248,250,252,0.7); border-radius: 0.5rem;"></div>
              <div class="hh-cal-confirmada" style="padding: 0.45rem; border-radius: 0.5rem;">
                <div style="font-weight: 600;">Thiago A.</div>
                <div style="font-size: 0.65rem; opacity: 0.85;">semanal &bull; confirmada</div>
              </div>
              <div class="hh-cal-projetada" style="padding: 0.45rem; border-radius: 0.5rem;">
                <div style="font-weight: 600;">Fernanda L.</div>
                <div style="font-size: 0.65rem; opacity: 0.85;">quinzenal &bull; prevista</div>
              </div>

              <div style="text-align: center; color: #64748b; font-weight: 500; padding-top: 0.6rem;">14:00</div>
              <div class="hh-cal-confirmada" style="padding: 0.45rem; border-radius: 0.5rem;">
                <div style="font-weight: 600;">Lucas F.</div>
                <div style="font-size: 0.65rem; opacity: 0.85;">semanal &bull; confirmada</div>
              </div>
              <div style="background: rgba(248,250,252,0.7); border-radius: 0.5rem;"></div>
              <div class="hh-cal-projetada" style="padding: 0.45rem; border-radius: 0.5rem;">
                <div style="font-weight: 600;">Mateus A.</div>
                <div style="font-size: 0.65rem; opacity: 0.85;">prevista (fixo)</div>
              </div>
              <div style="background: rgba(248,250,252,0.7); border-radius: 0.5rem;"></div>
              <div class="hh-cal-realizada" style="padding: 0.45rem; border-radius: 0.5rem;">
                <div style="font-weight: 600;">Gabriel S.</div>
                <div style="font-size: 0.65rem; opacity: 0.85;">semanal &bull; realizada</div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- Scrollytelling Text Reveal -->
    <section class="hh-reveal-section" aria-label="Propósito do Health Hub">
      <p class="hh-reveal-line">Menos tempo trocando mensagens para confirmar horários.</p>
      <p class="hh-reveal-line">Mais presença e tranquilidade em cada atendimento.</p>
      <p class="hh-reveal-line">Cada paciente enxerga sua sessão no próprio fuso horário.</p>
      <p class="hh-reveal-line" style="color: #0f766e;">E seus prontuários ficam protegidos com criptografia LGPD.</p>
    </section>

    <!-- Sticky Showcase: 4 Funcionalidades Reais -->
    <section id="como-funciona" class="hh-showcase-section" aria-labelledby="showcase-heading">
      <div style="text-align: center; max-width: 720px; margin: 0 auto 3rem;">
        <span class="hh-glass-chip">Fluxo completo</span>
        <h2 id="showcase-heading" style="font-size: clamp(1.8rem, 3.5vw, 2.75rem); font-weight: 700; letter-spacing: -0.03em; color: #0f172a; margin-top: 0.85rem;">
          Tudo o que o consultório precisa, sem excesso visual.
        </h2>
      </div>

      <div class="hh-sticky-grid">
        <!-- Steps -->
        <div style="display: flex; flex-direction: column; gap: 1rem;">
          <div class="hh-sticky-step active hh-specular" data-step="0" role="button" tabindex="0">
            <div style="font-size: 0.72rem; font-weight: 700; color: #0f766e; text-transform: uppercase; letter-spacing: 0.06em;">01 &bull; Agenda</div>
            <h3 style="font-size: 1.15rem; font-weight: 700; color: #0f172a; margin-top: 0.25rem;">Agenda Semanal Recorrente</h3>
            <p style="font-size: 0.9rem; color: #475569; margin-top: 0.4rem; line-height: 1.55;">
              Pacientes com horário fixo semanal ou quinzenal aparecem automaticamente nas semanas futuras do calendário, sem poluir o banco de dados. Envie confirmação ou atualize o status direto pelo pop-up.
            </p>
          </div>

          <div class="hh-sticky-step hh-specular" data-step="1" role="button" tabindex="0">
            <div style="font-size: 0.72rem; font-weight: 700; color: #16a34a; text-transform: uppercase; letter-spacing: 0.06em;">02 &bull; WhatsApp</div>
            <h3 style="font-size: 1.15rem; font-weight: 700; color: #0f172a; margin-top: 0.25rem;">Confirmação Automática (24h &amp; 2h)</h3>
            <p style="font-size: 0.9rem; color: #475569; margin-top: 0.4rem; line-height: 1.55;">
              O sistema envia mensagem curta 1 dia antes pedindo confirmação com link assinado de 1 clique e um lembrete simples 2 horas antes — sem ler nenhuma conversa privada do psicólogo.
            </p>
          </div>

          <div class="hh-sticky-step hh-specular" data-step="2" role="button" tabindex="0">
            <div style="font-size: 0.72rem; font-weight: 700; color: #0f766e; text-transform: uppercase; letter-spacing: 0.06em;">03 &bull; Prontuários</div>
            <h3 style="font-size: 1.15rem; font-weight: 700; color: #0f172a; margin-top: 0.25rem;">Relatórios em Markdown &amp; Impressão A4</h3>
            <p style="font-size: 0.9rem; color: #475569; margin-top: 0.4rem; line-height: 1.55;">
              Crie relatórios a partir de um template personalizável com nome do paciente e data (dd/mm/yyyy), visualize renderizado em outra aba e imprima em folha clínica limpa. Tudo cifrado com Fernet (LGPD).
            </p>
          </div>

          <div class="hh-sticky-step hh-specular" data-step="3" role="button" tabindex="0">
            <div style="font-size: 0.72rem; font-weight: 700; color: #9333ea; text-transform: uppercase; letter-spacing: 0.06em;">04 &bull; Gestão</div>
            <h3 style="font-size: 1.15rem; font-weight: 700; color: #0f172a; margin-top: 0.25rem;">Insights &amp; Portal do Paciente</h3>
            <p style="font-size: 0.9rem; color: #475569; margin-top: 0.4rem; line-height: 1.55;">
              Acompanhe metas mensais, ocupação por dia da semana, conquistas reais e ofereça ao paciente um painel simples para consultar sua próxima sessão, remarcar ou solicitar novo horário fixo.
            </p>
          </div>
        </div>

        <!-- Sticky Mockup Viewport -->
        <div class="hh-sticky-viewport">
          <div style="display: flex; flex-wrap: wrap; gap: 0.4rem; margin-bottom: 0.75rem; justify-content: center;">
            <button type="button" class="hh-mockup-tab active" data-tab="0">Agenda</button>
            <button type="button" class="hh-mockup-tab" data-tab="1">WhatsApp</button>
            <button type="button" class="hh-mockup-tab" data-tab="2">Prontuário</button>
            <button type="button" class="hh-mockup-tab" data-tab="3">Insights</button>
          </div>

          <div class="hh-mockup-frame hh-specular" style="min-height: 360px; padding: 1.35rem;">
            <!-- Screen 0: Agenda Recorrente -->
            <div class="hh-mockup-screen active" data-screen="0">
              <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem;">
                <div>
                  <div style="font-size: 0.72rem; font-weight: 700; color: #0f766e; text-transform: uppercase;">Recorrência Projetada</div>
                  <div style="font-size: 1.05rem; font-weight: 700; color: #0f172a;">Próxima semana &bull; Horários fixos</div>
                </div>
                <span class="hh-cal-projetada" style="font-size: 0.68rem; font-weight: 600; padding: 3px 9px; border-radius: 9999px;">Prevista</span>
              </div>
              <div style="display: flex; flex-direction: column; gap: 0.65rem;">
                <div class="hh-cal-projetada" style="padding: 0.85rem; border-radius: 0.85rem; display: flex; justify-content: space-between; align-items: center; gap: 0.75rem;">
                  <div>
                    <div style="font-weight: 700; font-size: 0.88rem;">Ana Beatriz Silva</div>
                    <div style="font-size: 0.75rem; opacity: 0.85;">Segunda às 09:00 &bull; Semanal</div>
                  </div>
                  <span style="background: #16a34a; color: #fff; padding: 0.35rem 0.7rem; border-radius: 0.5rem; font-size: 0.72rem; font-weight: 600;">Enviar confirmação</span>
                </div>
                <div class="hh-cal-confirmada" style="padding: 0.85rem; border-radius: 0.85rem; display: flex; justify-content: space-between; align-items: center;">
                  <div>
                    <div style="font-weight: 700; font-size: 0.88rem;">Lucas Ferreira (PT)</div>
                    <div style="font-size: 0.75rem; opacity: 0.85;">Segunda às 14:00 &bull; Confirmada</div>
                  </div>
                  <span style="font-size: 0.72rem; font-weight: 700;">&#10003; OK</span>
                </div>
                <div class="hh-cal-pendente" style="padding: 0.85rem; border-radius: 0.85rem; display: flex; justify-content: space-between; align-items: center;">
                  <div>
                    <div style="font-weight: 700; font-size: 0.88rem;">Mariana Costa (US)</div>
                    <div style="font-size: 0.75rem; opacity: 0.85;">Terça às 10:00 &bull; Quinzenal (Pendente)</div>
                  </div>
                  <span style="font-size: 0.72rem; font-weight: 700;">Aprovar</span>
                </div>
                <div style="font-size: 0.74rem; color: #64748b; background: #f8fafc; padding: 0.65rem 0.85rem; border-radius: 0.65rem; border: 1px solid #e2e8f0;">
                  Passe o mouse em <strong>Enviar confirmação</strong> para pré-visualizar a mensagem antes do envio.
                </div>
              </div>
            </div>

            <!-- Screen 1: WhatsApp Não Invasivo -->
            <div class="hh-mockup-screen" data-screen="1">
              <div style="font-size: 0.72rem; font-weight: 700; color: #16a34a; text-transform: uppercase; margin-bottom: 0.25rem;">Evolution API &bull; Sem leitura de conversas</div>
              <div style="font-size: 1.05rem; font-weight: 700; color: #0f172a; margin-bottom: 1rem;">Automação em 2 momentos</div>
              <div style="display: flex; flex-direction: column; gap: 0.85rem;">
                <div style="background: #dcfce7; border: 1px solid #86efac; border-radius: 1rem; padding: 0.9rem; font-size: 0.82rem; color: #14532d; line-height: 1.5;">
                  <div style="font-weight: 700; font-size: 0.72rem; text-transform: uppercase; margin-bottom: 0.25rem;">1 dia antes &mdash; Confirmação</div>
                  Olá, Ana Beatriz! Sua sessão é amanhã às 09:00. Pode confirmar sua presença?
                  <div style="margin-top: 0.45rem; font-weight: 600; color: #0f766e; text-decoration: underline;">Confirmar em 1 clique &rarr;</div>
                </div>
                <div style="background: #f0fdfa; border: 1px solid #99f6e4; border-radius: 1rem; padding: 0.9rem; font-size: 0.82rem; color: #134e4a; line-height: 1.5;">
                  <div style="font-weight: 700; font-size: 0.72rem; text-transform: uppercase; margin-bottom: 0.25rem;">2 horas antes &mdash; Lembrete</div>
                  Olá, Ana Beatriz! Lembrete: sua sessão começa em 2 horas, hoje às 09:00. Até breve!
                </div>
                <div style="font-size: 0.74rem; color: #475569; padding: 0.5rem 0.25rem;">
                  O link assinado (JWT válido por 72h) atualiza apenas o status daquela consulta para <strong>confirmada</strong>.
                </div>
              </div>
            </div>

            <!-- Screen 2: Prontuário Markdown -->
            <div class="hh-mockup-screen" data-screen="2">
              <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.85rem;">
                <div>
                  <div style="font-size: 0.72rem; font-weight: 700; color: #0f766e; text-transform: uppercase;">Markdown &bull; LGPD Fernet</div>
                  <div style="font-size: 1.05rem; font-weight: 700; color: #0f172a;">Relatório Clínico Formatado</div>
                </div>
                <span style="border: 1px solid #cbd5e1; border-radius: 0.5rem; padding: 3px 9px; font-size: 0.7rem; font-weight: 600; color: #334155;">A4</span>
              </div>
              <div style="background: #ffffff; border: 1px solid #e2e8f0; border-radius: 0.9rem; padding: 1rem; font-size: 0.8rem; color: #334155; line-height: 1.55;">
                <div style="font-weight: 700; font-size: 1rem; color: #0f172a; margin-bottom: 0.4rem;"># Relatório Clínico</div>
                <div>&bull; <strong>Paciente:</strong> Ana Beatriz Silva</div>
                <div>&bull; <strong>Data:</strong> 01/01/2027</div>
                <div style="margin-top: 0.75rem; font-weight: 700; color: #0f766e; border-bottom: 1px solid #e2e8f0; padding-bottom: 0.2rem;">## Queixa / Demanda Principal</div>
                <p style="margin-top: 0.3rem;">Organização de rotina e manejo de ansiedade no ambiente profissional.</p>
                <div style="margin-top: 0.65rem; font-weight: 700; color: #0f766e; border-bottom: 1px solid #e2e8f0; padding-bottom: 0.2rem;">## Anotações da Sessão</div>
                <p style="margin-top: 0.3rem;">Salvo criptografado no banco e pronto para impressão A4 limpa.</p>
              </div>
            </div>

            <!-- Screen 3: Insights Gamificados -->
            <div class="hh-mockup-screen" data-screen="3">
              <div style="background: linear-gradient(135deg, #0f766e 0%, #0d9488 55%, #16a34a 100%); border-radius: 1rem; padding: 1rem; color: #fff; margin-bottom: 0.9rem;">
                <div style="font-size: 0.68rem; text-transform: uppercase; letter-spacing: 0.06em; opacity: 0.9;">Jornada Clínica</div>
                <div style="font-size: 1.1rem; font-weight: 700;">Metas, Conquistas &amp; Infográfico</div>
                <div style="height: 8px; background: rgba(0,0,0,0.22); border-radius: 9999px; margin-top: 0.65rem; overflow: hidden;">
                  <div style="width: 72%; height: 100%; background: #fde047; border-radius: 9999px;"></div>
                </div>
              </div>
              <div style="display: grid; grid-template-columns: repeat(2, 1fr); gap: 0.65rem;">
                <div style="background: #fff; border: 1px solid #e2e8f0; border-top: 3px solid #0284c7; border-radius: 0.75rem; padding: 0.75rem;">
                  <div style="font-size: 0.7rem; color: #64748b;">Ocupação Semanal</div>
                  <div style="display: flex; align-items: end; gap: 6px; height: 48px; margin-top: 0.4rem;">
                    <div style="flex: 1; height: 65%; background: #0f766e; border-radius: 4px;"></div>
                    <div style="flex: 1; height: 85%; background: #0284c7; border-radius: 4px;"></div>
                    <div style="flex: 1; height: 55%; background: #7c3aed; border-radius: 4px;"></div>
                    <div style="flex: 1; height: 95%; background: #d97706; border-radius: 4px;"></div>
                    <div style="flex: 1; height: 70%; background: #16a34a; border-radius: 4px;"></div>
                  </div>
                </div>
                <div style="background: #ecfdf5; border: 1px solid #6ee7b7; border-radius: 0.75rem; padding: 0.75rem;">
                  <div style="font-size: 0.7rem; color: #065f46; font-weight: 600;">Conquistas Reais</div>
                  <div style="margin-top: 0.45rem; font-size: 0.78rem; color: #0f172a; display: flex; flex-direction: column; gap: 0.25rem;">
                    <span>&#10003; Primeiros passos</span>
                    <span>&#10003; Consultório ativo</span>
                    <span>&#10003; Prontuário em dia</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- Bento Grid de Recursos -->
    <section id="recursos" class="hh-bento-section" aria-labelledby="recursos-heading">
      <div id="privacidade" style="text-align: center; max-width: 720px; margin: 0 auto 2.5rem;">
        <span class="hh-glass-chip">Projetado para a rotina real</span>
        <h2 id="recursos-heading" style="font-size: clamp(1.75rem, 3.2vw, 2.5rem); font-weight: 700; letter-spacing: -0.03em; color: #0f172a; margin-top: 0.85rem;">
          Simples no dia a dia. Rigoroso na privacidade.
        </h2>
      </div>

      <div class="hh-bento-grid">
        <article class="hh-bento-card hh-bento-span-7 hh-clay-card hh-specular">
          <div class="hh-bento-icon">&#128274;</div>
          <h3 style="font-size: 1.2rem; font-weight: 700; color: #0f172a;">Criptografia em repouso &amp; LGPD</h3>
          <p style="font-size: 0.9rem; color: #475569; line-height: 1.6;">
            Todos os relatórios clínicos são cifrados com Fernet antes de chegar ao banco de dados, acessíveis exclusivamente ao psicólogo responsável. Telefones são mascarados nos logs operacionais.
          </p>
        </article>

        <article class="hh-bento-card hh-bento-span-5 hh-clay-card hh-specular">
          <div class="hh-bento-icon">&#127760;</div>
          <h3 style="font-size: 1.2rem; font-weight: 700; color: #0f172a;">Atendimento Internacional</h3>
          <p style="font-size: 0.9rem; color: #475569; line-height: 1.6;">
            Suporte nativo a fusos horários IANA (Brasil, Portugal, EUA, Canadá, Europa, Japão e mais). Cada pessoa vê sua sessão na hora local correta.
          </p>
        </article>

        <article class="hh-bento-card hh-bento-span-4 hh-clay-card hh-specular">
          <div class="hh-bento-icon">&#9881;</div>
          <h3 style="font-size: 1.1rem; font-weight: 700; color: #0f172a;">Configurações sob medida</h3>
          <p style="font-size: 0.88rem; color: #475569; line-height: 1.55;">
            Gerencie a conexão Evolution API, personalize templates de relatório em Markdown e ajuste as mensagens automáticas direto pela engrenagem do painel.
          </p>
        </article>

        <article class="hh-bento-card hh-bento-span-4 hh-clay-card hh-specular">
          <div class="hh-bento-icon">&#128279;</div>
          <h3 style="font-size: 1.1rem; font-weight: 700; color: #0f172a;">Confirmação não invasiva</h3>
          <p style="font-size: 0.88rem; color: #475569; line-height: 1.55;">
            Sem webhooks lendo mensagens recebidas. O paciente confirma a consulta por um link único assinado (JWT válido por 72h).
          </p>
        </article>

        <article class="hh-bento-card hh-bento-span-4 hh-clay-card hh-specular">
          <div class="hh-bento-icon">&#128100;</div>
          <h3 style="font-size: 1.1rem; font-weight: 700; color: #0f172a;">Onboarding em segundos</h3>
          <p style="font-size: 0.88rem; color: #475569; line-height: 1.55;">
            Ao cadastrar um novo paciente, o Health Hub gera login e senha temporária aleatória de 12 caracteres com mensagem de boas-vindas pronta para envio.
          </p>
        </article>
      </div>
    </section>

    <!-- CTA Final -->
    <section style="max-width: 900px; margin: 0 auto; padding: 1.5rem 1.25rem 5.5rem;">
      <div class="hh-clay-card hh-specular" style="padding: 3rem 2rem; text-align: center;">
        <h2 style="font-size: clamp(1.6rem, 3vw, 2.25rem); font-weight: 700; letter-spacing: -0.025em; color: #0f172a;">
          Pronto para simplificar sua rotina clínica?
        </h2>
        <p style="font-size: 0.98rem; color: #475569; max-width: 540px; margin: 0.85rem auto 1.75rem; line-height: 1.6;">
          Acesse seu painel para gerenciar agenda semanal, confirmações, pacientes e prontuários em Markdown.
        </p>
        <a href="/login" class="hh-clay-btn-primary hh-specular">
          Entrar no Health Hub
        </a>
      </div>
    </section>
  `;

  return renderLayout({
    title: "Agendamento e Gestão Clínica",
    isLanding: true,
    content,
  });
}
