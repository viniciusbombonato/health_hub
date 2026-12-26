# Guia de Configuração: Evolution API (WhatsApp) + Google Meet

Este guia explica passo a passo como configurar as duas integrações do Health Hub em produção (Render ou VPS).

---

## Parte 1: Evolution API (WhatsApp)

A **Evolution API** é um serviço gratuito e open-source que conecta um número de WhatsApp (via QR Code) e expõe uma API REST para o Health Hub enviar mensagens.

### Opção A — Subir na Railway / VPS com Docker (Mais simples)
Se você tiver um servidor Docker (VPS, Railway, EasyPanel ou Render Docker):

1. Suba o container oficial da Evolution API (v2):
   ```bash
   docker run -d \
     --name evolution-api \
     -p 8080:8080 \
     -e AUTHENTICATION_API_KEY=sua_chave_secreta_aqui \
     atendai/evolution-api:latest
   ```
   *(Em plataformas como Railway ou Render, basta criar um serviço **Docker Image** apontando para `atendai/evolution-api:latest` e definir a variável de ambiente `AUTHENTICATION_API_KEY`.)*

2. **Criar uma instância e ler o QR Code:**
   - Acesse a URL do seu serviço Evolution API no navegador: `https://sua-evolution-api.com/manager`
   - Faça login com a `AUTHENTICATION_API_KEY` que você definiu.
   - Clique em **+ Instance**, dê o nome `healthhub` (ou outro sem espaços) e clique em **Create**.
   - Clique em **Connect** para gerar o **QR Code** e escaneie com o WhatsApp do consultório (em *Aparelhos conectados* no celular).

3. **Configurar no Health Hub (Backend no Render → Environment):**
   - `EVOLUTION_API_URL` = `https://sua-evolution-api.com` *(sem barra no final)*
   - `EVOLUTION_API_KEY` = `sua_chave_secreta_aqui`
   - `EVOLUTION_INSTANCE` = `healthhub`

> Enquanto essas 3 variáveis não estiverem preenchidas, o Health Hub funciona em **Modo Simulação** (apenas registra o envio nos logs sem expor o telefone).

---

## Parte 2: Google Meet Automático (Google Calendar API via OAuth2)

Para que o Health Hub gere um **link único do Google Meet** para cada sessão e sincronize na agenda da psicóloga:

1. Acesse o [Google Cloud Console](https://console.cloud.google.com/) e crie um projeto (ex.: `Health Hub`).
2. No menu **APIs e Serviços → Biblioteca**, pesquise por **Google Calendar API** e clique em **Ativar**.
3. Vá em **APIs e Serviços → Tela de permissão OAuth**:
   - Escolha **Externo** → Criar.
   - Preencha nome do app (`Health Hub`), e-mail de suporte e salve.
   - Em **Público-alvo / Usuários de teste**, adicione o e-mail Google da psicóloga (necessário enquanto o app estiver em modo de teste).
   - Em **Escopos**, adicione `https://www.googleapis.com/auth/calendar.events`.
4. Vá em **APIs e Serviços → Credenciais → + Criar Credenciais → ID do cliente OAuth**:
   - Tipo de aplicativo: **Aplicativo da Web**.
   - Em **URIs de redirecionamento autorizados**, adicione a URL de callback do seu backend no Render:
     ```
     https://SEU-BACKEND.onrender.com/api/v1/psicologo/integracoes/google/callback
     ```
     *(Em desenvolvimento local: `http://localhost:8000/api/v1/psicologo/integracoes/google/callback`)*
5. Copie o **Client ID** e o **Client Secret** gerados e configure no **Render (Backend → Environment)**:
   - `GOOGLE_CLIENT_ID` = `<seu-client-id>`
   - `GOOGLE_CLIENT_SECRET` = `<seu-client-secret>`
   - `GOOGLE_REDIRECT_URI` = `https://SEU-BACKEND.onrender.com/api/v1/psicologo/integracoes/google/callback`
   - `FRONTEND_URL` = `https://SEU-FRONTEND.onrender.com`
6. **Conectar pelo painel:**
   - Acesse `/painel-psicologo`, clique no botão **Conectar Google Meet** na barra de integrações e autorize com a conta Google da psicóloga.
   - A partir desse momento, toda consulta aprovada ou recorrente receberá um link exclusivo do Google Meet!
