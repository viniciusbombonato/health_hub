from datetime import date, datetime, time, timedelta, timezone
import re
from typing import Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
import phonenumbers
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from fastapi.responses import RedirectResponse

from app.core.config import settings
from app.core.crypto import cifrar_texto_lgpd, decifrar_texto_lgpd
from app.core.security import (
    criar_token_jwt,
    decodificar_token_jwt,
    gerar_hash_senha,
    gerar_senha_aleatoria_12,
    require_psicologo,
)
from app.db.store import ConsultaDTO, DataStore, UserDTO, get_store
from app.models.consulta import Status
from app.models.solicitacao_horario import StatusSolicitacao
from app.models.user import RecorrenciaTipo, UserType
from app.schemas.domain import (
    ConfiguracaoTemplatesUpdate,
    ConfiguracaoWhatsappUpdate,
    ConfirmarProjetadaRequest,
    ConsultaOut,
    ConsultaReagendarRequest,
    ConsultaStatusUpdateRequest,
    EnviarBoasVindasRequest,
    PacienteCreateByPsicologo,
    PacienteCreatedResponse,
    PacienteUpdateByPsicologo,
    PerfilPsicologoUpdate,
    RecusarRequest,
    RelatorioCreate,
    RelatorioOut,
    SugerirHorariosRequest,
    UserOut,
)
from app.services.agendamento import (
    regenerar_consultas_recorrentes,
    resolver_link_meet,
    validar_regras_agendamento,
)
from app.services.configuracoes import obter_configuracao_efetiva, obter_templates_padrao
from app.services.insights import calcular_insights_psicologo
from app.services.meet import (
    atualizar_evento_meet,
    cancelar_evento_meet,
    criar_evento_meet,
    gerar_url_autorizacao_google,
    google_oauth_configurado,
    trocar_codigo_por_refresh_token,
)
from app.services.whatsapp import (
    enviar_mensagem_whatsapp,
    formatar_mensagem_confirmacao_prevista,
    gerar_link_confirmacao_consulta,
    notificar_consulta_cancelada,
    notificar_consulta_confirmada,
    notificar_consulta_reagendada,
    notificar_consulta_recusada,
    notificar_horario_fixo_decisao,
    notificar_sugestao_horarios,
    processar_lembrete_consulta,
    verificar_status_evolution,
)

router = APIRouter(prefix="/psicologo", tags=["Psicólogo"])


def _validar_telefone_e164(phone: str) -> str:
    try:
        parsed = phonenumbers.parse(phone, None)
        if not phonenumbers.is_valid_number(parsed):
            raise ValueError("Número inválido")
        return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Telefone inválido. Utilize formato internacional E.164 (ex: +5511999998888).",
        )


def _validar_fuso(tz: str) -> str:
    try:
        ZoneInfo(tz)
        return tz
    except ZoneInfoNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Fuso horário IANA inválido: {tz}",
        )


def _gerar_username_unico(store: DataStore, full_name: str) -> str:
    base = re.sub(r"[^a-z0-9]+", ".", full_name.lower()).strip(".")[:22] or "paciente"
    candidato = base
    sufixo = 1
    while store.get_user_by_username(candidato):
        candidato = f"{base[:20]}.{sufixo}"
        sufixo += 1
    return candidato


@router.get("/home")
def psicologo_home(
    week_start: Optional[date] = Query(default=None),
    current_user: UserDTO = Depends(require_psicologo),
    store: DataStore = Depends(get_store),
):
    fuso = ZoneInfo(current_user.time_zone)
    agora_utc = datetime.now(timezone.utc)
    hoje_local = datetime.now(fuso).date()

    if week_start is None:
        inicio_semana_date = hoje_local - timedelta(days=hoje_local.weekday())
    else:
        inicio_semana_date = week_start - timedelta(days=week_start.weekday())

    inicio_semana_utc = datetime.combine(inicio_semana_date, time(0, 0), tzinfo=fuso).astimezone(timezone.utc)
    fim_semana_utc = inicio_semana_utc + timedelta(days=7)

    todas_consultas = store.list_consultas(psicologa_id=current_user.id)
    pacientes_map = {p.id: p for p in store.list_pacientes_by_psicologo(current_user.id)}

    proxima = next(
        (
            c
            for c in todas_consultas
            if c.status == Status.CONFIRMADA and c.data_hora_inicio >= agora_utc
        ),
        None,
    )

    agenda = [
        c
        for c in todas_consultas
        if inicio_semana_utc <= c.data_hora_inicio < fim_semana_utc
    ]

    solicitacoes_horario = store.list_solicitacoes(
        psicologa_id=current_user.id, status=StatusSolicitacao.PENDENTE
    )

    def _serialize_consulta(c: ConsultaDTO) -> dict:
        d = ConsultaOut.model_validate(c).model_dump()
        pac = pacientes_map.get(c.paciente_id)
        d["paciente_nome"] = pac.full_name if pac else None
        d["tipo_recorrencia"] = pac.tipo_recorrencia.value if pac and pac.tipo_recorrencia else "avulso"
        d["is_projetada"] = False
        return d

    inicio_semana_atual = hoje_local - timedelta(days=hoje_local.weekday())
    agenda_serializada = [_serialize_consulta(c) for c in agenda]
    cfg_efetiva = obter_configuracao_efetiva(store, current_user.id)

    slots_ocupados_utc = {
        c.data_hora_inicio
        for c in agenda
        if c.status in (Status.CONFIRMADA, Status.PENDENTE_APROVACAO, Status.REALIZADA)
    }
    pacientes_com_sessao_semana = {
        c.paciente_id
        for c in agenda
        if c.status in (Status.CONFIRMADA, Status.PENDENTE_APROVACAO, Status.REALIZADA)
    }
    slots_cancelados_paciente = {
        (c.paciente_id, c.data_hora_inicio)
        for c in agenda
        if c.status in (Status.CANCELADA, Status.RECUSADA)
    }

    for pac in pacientes_map.values():
        if not pac.ativo:
            continue
        if pac.tipo_recorrencia not in (RecorrenciaTipo.SEMANAL, RecorrenciaTipo.QUINZENAL):
            continue
        if pac.dia_semana_fixo is None or not pac.horario_fixo:
            continue
        if pac.id in pacientes_com_sessao_semana:
            continue

        data_alvo = inicio_semana_date + timedelta(days=pac.dia_semana_fixo)
        if data_alvo < hoje_local:
            continue

        if pac.tipo_recorrencia == RecorrenciaTipo.QUINZENAL:
            consultas_pac = [
                c
                for c in todas_consultas
                if c.paciente_id == pac.id
                and c.status in (Status.CONFIRMADA, Status.REALIZADA)
            ]
            if consultas_pac:
                ancora_local = max(c.data_hora_inicio for c in consultas_pac).astimezone(fuso).date()
                ancora_semana = ancora_local - timedelta(days=ancora_local.weekday())
            else:
                ancora_semana = inicio_semana_atual
            diff_semanas = (inicio_semana_date - ancora_semana).days // 7
            if diff_semanas % 2 != 0:
                continue

        try:
            parts = pac.horario_fixo.split(":")
            hora_int = int(parts[0])
            min_int = int(parts[1]) if len(parts) > 1 else 0
        except (ValueError, IndexError):
            continue

        inicio_local = datetime.combine(data_alvo, time(hora_int, min_int), tzinfo=fuso)
        inicio_utc = inicio_local.astimezone(timezone.utc)
        fim_utc = inicio_utc + timedelta(minutes=50)

        if inicio_utc in slots_ocupados_utc or (pac.id, inicio_utc) in slots_cancelados_paciente:
            continue

        slots_ocupados_utc.add(inicio_utc)
        msg_preview = formatar_mensagem_confirmacao_prevista(
            inicio_utc,
            pac,
            current_user,
            link_confirmacao="(link de confirmação 1-clique)",
            template=cfg_efetiva["template_msg_confirmacao_prevista"],
        )
        agenda_serializada.append(
            {
                "id": None,
                "paciente_id": pac.id,
                "psicologa_id": current_user.id,
                "data_hora_inicio": inicio_utc.isoformat(),
                "data_hora_fim": fim_utc.isoformat(),
                "status": Status.CONFIRMADA.value,
                "link_reuniao": None,
                "google_event_id": None,
                "lembrete_enviado": False,
                "lembrete_2h_enviado": False,
                "justificativa_recusa": None,
                "reagendamento_de_id": None,
                "paciente_nome": pac.full_name,
                "psicologa_nome": current_user.full_name,
                "tipo_recorrencia": pac.tipo_recorrencia.value,
                "is_projetada": True,
                "mensagem_confirmacao_preview": msg_preview,
            }
        )

    return {
        "week_start": inicio_semana_date.isoformat(),
        "time_zone": current_user.time_zone,
        "proxima_consulta": _serialize_consulta(proxima) if proxima else None,
        "agenda_semana": agenda_serializada,
        "solicitacoes_horario_pendentes": [
            {
                "id": s.id,
                "paciente_id": s.paciente_id,
                "paciente_nome": (
                    pacientes_map[s.paciente_id].full_name
                    if s.paciente_id in pacientes_map
                    else None
                ),
                "novo_tipo_recorrencia": s.novo_tipo_recorrencia.value,
                "novo_dia_semana": s.novo_dia_semana,
                "novo_horario": s.novo_horario,
                "justificativa": s.justificativa,
            }
            for s in solicitacoes_horario
        ],
    }


@router.get("/consultas/{consulta_id}")
def detalhe_consulta(
    consulta_id: int,
    current_user: UserDTO = Depends(require_psicologo),
    store: DataStore = Depends(get_store),
):
    c = store.get_consulta_by_id(consulta_id)
    if not c or c.psicologa_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Consulta não encontrada.")
    pac = store.get_user_by_id(c.paciente_id)
    return {
        "consulta": ConsultaOut.model_validate(c).model_dump(),
        "paciente": UserOut.model_validate(pac).model_dump() if pac else None,
    }


@router.patch("/consultas/{consulta_id}/reagendar", response_model=ConsultaOut)
def reagendar_consulta_psicologo(
    consulta_id: int,
    payload: ConsultaReagendarRequest,
    background_tasks: BackgroundTasks,
    current_user: UserDTO = Depends(require_psicologo),
    store: DataStore = Depends(get_store),
):
    c = store.get_consulta_by_id(consulta_id)
    if not c or c.psicologa_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Consulta não encontrada.")

    fim_utc = validar_regras_agendamento(
        store=store,
        psicologa=current_user,
        data_hora_inicio_solicitada=payload.data_hora_inicio,
        consulta_id_ignorar=c.id,
        exigir_antecedencia=False,
    )
    atualizada = store.update_consulta(
        c.id,
        {
            "data_hora_inicio": payload.data_hora_inicio.astimezone(timezone.utc),
            "data_hora_fim": fim_utc,
            "status": Status.CONFIRMADA,
        },
    )
    paciente = store.get_user_by_id(c.paciente_id)
    if paciente and atualizada:
        if atualizada.google_event_id:
            novo_link = atualizar_evento_meet(atualizada, paciente, current_user)
            if novo_link:
                atualizada = store.update_consulta(atualizada.id, {"link_reuniao": novo_link}) or atualizada
        else:
            meet_link, event_id = criar_evento_meet(
                atualizada,
                paciente,
                current_user,
                fallback_link=atualizada.link_reuniao or resolver_link_meet(paciente),
            )
            if event_id or meet_link != atualizada.link_reuniao:
                atualizada = (
                    store.update_consulta(
                        atualizada.id, {"link_reuniao": meet_link, "google_event_id": event_id}
                    )
                    or atualizada
                )
        background_tasks.add_task(notificar_consulta_reagendada, atualizada, paciente, current_user)
    return ConsultaOut.model_validate(atualizada)


@router.post("/consultas/{consulta_id}/cancelar", response_model=ConsultaOut)
def cancelar_consulta_psicologo(
    consulta_id: int,
    background_tasks: BackgroundTasks,
    current_user: UserDTO = Depends(require_psicologo),
    store: DataStore = Depends(get_store),
):
    c = store.get_consulta_by_id(consulta_id)
    if not c or c.psicologa_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Consulta não encontrada.")
    cancelar_evento_meet(c, current_user)
    atualizada = store.update_consulta(c.id, {"status": Status.CANCELADA})
    paciente = store.get_user_by_id(c.paciente_id)
    if paciente and atualizada:
        background_tasks.add_task(
            notificar_consulta_cancelada, atualizada, paciente, current_user.full_name
        )
    return ConsultaOut.model_validate(atualizada)


@router.post("/consultas/{consulta_id}/aprovar", response_model=ConsultaOut)
def aprovar_consulta(
    consulta_id: int,
    background_tasks: BackgroundTasks,
    current_user: UserDTO = Depends(require_psicologo),
    store: DataStore = Depends(get_store),
):
    c = store.get_consulta_by_id(consulta_id)
    if not c or c.psicologa_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Consulta não encontrada.")

    paciente = store.get_user_by_id(c.paciente_id)
    updates: dict = {"status": Status.CONFIRMADA}
    if paciente and not c.google_event_id:
        meet_link, event_id = criar_evento_meet(
            c, paciente, current_user, fallback_link=c.link_reuniao or resolver_link_meet(paciente)
        )
        updates["link_reuniao"] = meet_link
        if event_id:
            updates["google_event_id"] = event_id

    atualizada = store.update_consulta(c.id, updates)
    if c.reagendamento_de_id:
        original = store.get_consulta_by_id(c.reagendamento_de_id)
        if original:
            cancelar_evento_meet(original, current_user)
            store.update_consulta(original.id, {"status": Status.CANCELADA})

    if paciente and atualizada:
        background_tasks.add_task(notificar_consulta_confirmada, atualizada, paciente, current_user)
    return ConsultaOut.model_validate(atualizada)


@router.post("/consultas/{consulta_id}/recusar", response_model=ConsultaOut)
def recusar_consulta(
    consulta_id: int,
    payload: RecusarRequest,
    background_tasks: BackgroundTasks,
    current_user: UserDTO = Depends(require_psicologo),
    store: DataStore = Depends(get_store),
):
    c = store.get_consulta_by_id(consulta_id)
    if not c or c.psicologa_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Consulta não encontrada.")
    cancelar_evento_meet(c, current_user)
    atualizada = store.update_consulta(
        c.id, {"status": Status.RECUSADA, "justificativa_recusa": payload.justificativa}
    )
    paciente = store.get_user_by_id(c.paciente_id)
    if paciente and atualizada:
        background_tasks.add_task(
            notificar_consulta_recusada, atualizada, paciente, current_user, payload.justificativa
        )
    return ConsultaOut.model_validate(atualizada)


@router.post("/consultas/projetada/enviar-confirmacao")
def enviar_confirmacao_consulta_projetada(
    payload: ConfirmarProjetadaRequest,
    current_user: UserDTO = Depends(require_psicologo),
    store: DataStore = Depends(get_store),
):
    paciente = store.get_user_by_id(payload.paciente_id)
    if (
        not paciente
        or paciente.tipo != UserType.Paciente
        or paciente.psicologo_responsavel_id != current_user.id
    ):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Paciente não encontrado.")

    inicio_utc = (
        payload.data_hora_inicio.replace(tzinfo=timezone.utc)
        if payload.data_hora_inicio.tzinfo is None
        else payload.data_hora_inicio.astimezone(timezone.utc)
    )
    fim_utc = inicio_utc + timedelta(minutes=50)

    existentes = store.list_consultas(psicologa_id=current_user.id, paciente_id=paciente.id)
    consulta = next(
        (
            c
            for c in existentes
            if c.data_hora_inicio == inicio_utc
            and c.status not in (Status.CANCELADA, Status.RECUSADA)
        ),
        None,
    )

    status_inicial = Status.CONFIRMADA if payload.apenas_confirmar else Status.PENDENTE_APROVACAO
    if not consulta:
        consulta = store.create_consulta(
            {
                "psicologa_id": current_user.id,
                "paciente_id": paciente.id,
                "data_hora_inicio": inicio_utc,
                "data_hora_fim": fim_utc,
                "status": status_inicial,
                "link_reuniao": resolver_link_meet(paciente),
            }
        )

    if payload.apenas_confirmar:
        consulta = store.update_consulta(consulta.id, {"status": Status.CONFIRMADA}) or consulta
        return {"status": "confirmada", "consulta": ConsultaOut.model_validate(consulta).model_dump()}

    cfg = obter_configuracao_efetiva(store, current_user.id)
    link = gerar_link_confirmacao_consulta(consulta.id, paciente.id)
    msg = formatar_mensagem_confirmacao_prevista(
        consulta.data_hora_inicio,
        paciente,
        current_user,
        link_confirmacao=link,
        template=cfg["template_msg_confirmacao_prevista"],
    )
    enviado = enviar_mensagem_whatsapp(paciente.phone, msg, evo_cfg=cfg)
    if not enviado:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Falha ao enviar confirmação pela Evolution API.",
        )
    consulta = store.update_consulta(consulta.id, {"lembrete_enviado": True}) or consulta
    return {
        "status": "enviada",
        "consulta": ConsultaOut.model_validate(consulta).model_dump(),
        "mensagem_enviada": msg,
        "link_confirmacao": link,
    }


@router.patch("/consultas/{consulta_id}/status", response_model=ConsultaOut)
def atualizar_status_consulta(
    consulta_id: int,
    payload: ConsultaStatusUpdateRequest,
    current_user: UserDTO = Depends(require_psicologo),
    store: DataStore = Depends(get_store),
):
    if payload.status not in (Status.CONFIRMADA, Status.REALIZADA):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Status permitido apenas: confirmada ou realizada.",
        )
    c = store.get_consulta_by_id(consulta_id)
    if not c or c.psicologa_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Consulta não encontrada.")
    atualizada = store.update_consulta(c.id, {"status": payload.status})
    return ConsultaOut.model_validate(atualizada)


@router.post("/consultas/{consulta_id}/lembrete")
def enviar_lembrete_manual(
    consulta_id: int,
    current_user: UserDTO = Depends(require_psicologo),
    store: DataStore = Depends(get_store),
):
    c = store.get_consulta_by_id(consulta_id)
    if not c or c.psicologa_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Consulta não encontrada.")
    paciente = store.get_user_by_id(c.paciente_id)
    if not paciente:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Paciente não encontrado.")
    cfg = obter_configuracao_efetiva(store, current_user.id)
    enviado = processar_lembrete_consulta(c, paciente, current_user, cfg=cfg)
    if not enviado:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Falha ao enviar lembrete pela Evolution API.",
        )
    store.update_consulta(c.id, {"lembrete_enviado": True})
    return {"status": "enviado", "consulta_id": c.id}


@router.post("/consultas/{consulta_id}/sugerir-horarios")
def sugerir_horarios_consulta(
    consulta_id: int,
    payload: SugerirHorariosRequest,
    current_user: UserDTO = Depends(require_psicologo),
    store: DataStore = Depends(get_store),
):
    c = store.get_consulta_by_id(consulta_id)
    if not c or c.psicologa_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Consulta não encontrada.")
    paciente = store.get_user_by_id(c.paciente_id)
    if not paciente:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Paciente não encontrado.")

    op1 = payload.opcao_1.replace(tzinfo=timezone.utc) if payload.opcao_1.tzinfo is None else payload.opcao_1.astimezone(timezone.utc)
    op2 = payload.opcao_2.replace(tzinfo=timezone.utc) if payload.opcao_2.tzinfo is None else payload.opcao_2.astimezone(timezone.utc)

    enviado = notificar_sugestao_horarios(
        paciente, current_user, op1, op2, payload.mensagem_extra
    )
    if not enviado:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Falha ao enviar sugestão de horários pela Evolution API.",
        )
    store.update_consulta(
        c.id,
        {
            "status": Status.RECUSADA,
            "justificativa_recusa": "Novos horários sugeridos via WhatsApp.",
        },
    )
    return {"status": "sugestoes_enviadas", "consulta_id": c.id}


@router.get("/insights")
def obter_insights(
    current_user: UserDTO = Depends(require_psicologo),
    store: DataStore = Depends(get_store),
):
    return calcular_insights_psicologo(store, current_user)


@router.get("/pacientes")
def listar_pacientes(
    q: Optional[str] = Query(default=None),
    ativo: Optional[bool] = Query(default=None),
    current_user: UserDTO = Depends(require_psicologo),
    store: DataStore = Depends(get_store),
):
    pacientes = store.list_pacientes_by_psicologo(current_user.id, q=q, ativo=ativo)
    todas_consultas = store.list_consultas(psicologa_id=current_user.id)
    agora_utc = datetime.now(timezone.utc)

    resultado = []
    for p in pacientes:
        proxima = next(
            (
                c
                for c in todas_consultas
                if c.paciente_id == p.id
                and c.status == Status.CONFIRMADA
                and c.data_hora_inicio >= agora_utc
            ),
            None,
        )
        rel_count = len(store.list_relatorios(p.id, psicologa_id=current_user.id))
        item = UserOut.model_validate(p).model_dump()
        item["proxima_consulta"] = ConsultaOut.model_validate(proxima).model_dump() if proxima else None
        item["total_relatorios"] = rel_count
        resultado.append(item)
    return resultado


@router.post("/pacientes", response_model=PacienteCreatedResponse, status_code=status.HTTP_201_CREATED)
def cadastrar_paciente(
    payload: PacienteCreateByPsicologo,
    current_user: UserDTO = Depends(require_psicologo),
    store: DataStore = Depends(get_store),
):
    phone_e164 = _validar_telefone_e164(payload.phone)
    fuso = _validar_fuso(payload.time_zone)

    if store.get_user_by_phone(phone_e164):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Telefone já cadastrado.")

    username = payload.username or _gerar_username_unico(store, payload.full_name)
    if store.get_user_by_username(username):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username já cadastrado.")

    senha_gerada = gerar_senha_aleatoria_12()
    paciente = store.create_user(
        {
            "tipo": UserType.Paciente,
            "full_name": payload.full_name.strip(),
            "username": username,
            "password_hash": gerar_hash_senha(senha_gerada),
            "age": payload.age,
            "country": payload.country.upper(),
            "time_zone": fuso,
            "phone": phone_e164,
            "ativo": True,
            "tipo_recorrencia": payload.tipo_recorrencia,
            "dia_semana_fixo": payload.dia_semana_fixo,
            "horario_fixo": payload.horario_fixo,
            "link_meet_padrao": payload.link_meet_padrao,
            "psicologo_responsavel_id": current_user.id,
        }
    )

    if paciente.dia_semana_fixo is not None and paciente.horario_fixo:
        regenerar_consultas_recorrentes(store, paciente, current_user, semanas_horizonte=4)

    mensagem = (
        f"Olá, {paciente.full_name}! Seu acesso ao Health Hub foi criado.\n"
        f"Acesse o sistema e entre com:\n"
        f"Usuário: {paciente.username}\n"
        f"Senha temporária: {senha_gerada}\n"
        f"Recomendamos alterar sua senha após o primeiro acesso."
    )
    return PacienteCreatedResponse(
        paciente=UserOut.model_validate(paciente),
        generated_password=senha_gerada,
        onboarding_message=mensagem,
    )


@router.patch("/pacientes/{paciente_id}", response_model=UserOut)
def editar_paciente(
    paciente_id: int,
    payload: PacienteUpdateByPsicologo,
    current_user: UserDTO = Depends(require_psicologo),
    store: DataStore = Depends(get_store),
):
    paciente = store.get_user_by_id(paciente_id)
    if (
        not paciente
        or paciente.tipo != UserType.Paciente
        or paciente.psicologo_responsavel_id != current_user.id
    ):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Paciente não encontrado.")

    data = payload.model_dump(exclude_unset=True)
    if "phone" in data:
        data["phone"] = _validar_telefone_e164(data["phone"])
    if "time_zone" in data:
        data["time_zone"] = _validar_fuso(data["time_zone"])
    if "country" in data and data["country"]:
        data["country"] = data["country"].upper()

    atualizado = store.update_user(paciente.id, data)
    return UserOut.model_validate(atualizado)


@router.post("/pacientes/{paciente_id}/enviar-boas-vindas")
def enviar_boas_vindas_paciente(
    paciente_id: int,
    payload: EnviarBoasVindasRequest,
    current_user: UserDTO = Depends(require_psicologo),
    store: DataStore = Depends(get_store),
):
    paciente = store.get_user_by_id(paciente_id)
    if (
        not paciente
        or paciente.tipo != UserType.Paciente
        or paciente.psicologo_responsavel_id != current_user.id
    ):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Paciente não encontrado.")
    cfg = obter_configuracao_efetiva(store, current_user.id)
    enviado = enviar_mensagem_whatsapp(paciente.phone, payload.mensagem, evo_cfg=cfg)
    if not enviado:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Falha ao enviar mensagem de boas-vindas via Evolution API.",
        )
    return {"status": "enviada", "paciente_id": paciente.id}


@router.get("/integracoes/status")
def status_integracoes(
    current_user: UserDTO = Depends(require_psicologo),
    store: DataStore = Depends(get_store),
):
    cfg = obter_configuracao_efetiva(store, current_user.id)
    return {
        "evolution": verificar_status_evolution(cfg),
        "google_meet": {
            "configurado": google_oauth_configurado(),
            "conectado": bool(current_user.google_refresh_token_cifrado),
        },
    }


@router.get("/configuracoes")
def obter_configuracoes(
    current_user: UserDTO = Depends(require_psicologo),
    store: DataStore = Depends(get_store),
):
    cfg = obter_configuracao_efetiva(store, current_user.id)
    return {
        "evolution_api_url": cfg["evolution_api_url"],
        "evolution_instance": cfg["evolution_instance"],
        "evolution_api_key_configurada": cfg["evolution_api_key_configurada"],
        "evolution_status": verificar_status_evolution(cfg),
        "template_relatorio_md": cfg["template_relatorio_md"],
        "template_msg_confirmacao_1d": cfg["template_msg_confirmacao_1d"],
        "template_msg_lembrete_2h": cfg["template_msg_lembrete_2h"],
        "template_msg_confirmacao_prevista": cfg["template_msg_confirmacao_prevista"],
        "defaults": obter_templates_padrao(),
    }


@router.put("/configuracoes/whatsapp")
def salvar_configuracoes_whatsapp(
    payload: ConfiguracaoWhatsappUpdate,
    current_user: UserDTO = Depends(require_psicologo),
    store: DataStore = Depends(get_store),
):
    updates: dict = {
        "evolution_api_url": payload.evolution_api_url.strip().rstrip("/"),
        "evolution_instance": payload.evolution_instance.strip(),
    }
    if payload.evolution_api_key is not None and payload.evolution_api_key.strip():
        updates["evolution_api_key_cifrada"] = cifrar_texto_lgpd(payload.evolution_api_key.strip())
    store.upsert_configuracao(current_user.id, updates)
    cfg = obter_configuracao_efetiva(store, current_user.id)
    return {
        "status": "salvo",
        "evolution_api_url": cfg["evolution_api_url"],
        "evolution_instance": cfg["evolution_instance"],
        "evolution_api_key_configurada": cfg["evolution_api_key_configurada"],
        "evolution_status": verificar_status_evolution(cfg),
    }


@router.post("/configuracoes/whatsapp/testar")
def testar_configuracoes_whatsapp(
    current_user: UserDTO = Depends(require_psicologo),
    store: DataStore = Depends(get_store),
):
    cfg = obter_configuracao_efetiva(store, current_user.id)
    return verificar_status_evolution(cfg)


@router.put("/configuracoes/templates")
def salvar_configuracoes_templates(
    payload: ConfiguracaoTemplatesUpdate,
    current_user: UserDTO = Depends(require_psicologo),
    store: DataStore = Depends(get_store),
):
    if payload.restaurar_padroes:
        updates: dict = {
            "template_relatorio_md": None,
            "template_msg_confirmacao_1d": None,
            "template_msg_lembrete_2h": None,
            "template_msg_confirmacao_prevista": None,
        }
    else:
        updates = {}
        if payload.template_relatorio_md is not None:
            updates["template_relatorio_md"] = payload.template_relatorio_md.strip() or None
        if payload.template_msg_confirmacao_1d is not None:
            updates["template_msg_confirmacao_1d"] = payload.template_msg_confirmacao_1d.strip() or None
        if payload.template_msg_lembrete_2h is not None:
            updates["template_msg_lembrete_2h"] = payload.template_msg_lembrete_2h.strip() or None
        if payload.template_msg_confirmacao_prevista is not None:
            updates["template_msg_confirmacao_prevista"] = (
                payload.template_msg_confirmacao_prevista.strip() or None
            )
    store.upsert_configuracao(current_user.id, updates)
    cfg = obter_configuracao_efetiva(store, current_user.id)
    return {
        "status": "restaurado" if payload.restaurar_padroes else "salvo",
        "template_relatorio_md": cfg["template_relatorio_md"],
        "template_msg_confirmacao_1d": cfg["template_msg_confirmacao_1d"],
        "template_msg_lembrete_2h": cfg["template_msg_lembrete_2h"],
        "template_msg_confirmacao_prevista": cfg["template_msg_confirmacao_prevista"],
        "defaults": obter_templates_padrao(),
    }


@router.patch("/perfil", response_model=UserOut)
def atualizar_perfil_psicologo(
    payload: PerfilPsicologoUpdate,
    current_user: UserDTO = Depends(require_psicologo),
    store: DataStore = Depends(get_store),
):
    data = payload.model_dump(exclude_unset=True)
    if "full_name" in data and data["full_name"] is not None:
        data["full_name"] = data["full_name"].strip()
    if "phone" in data and data["phone"] is not None:
        data["phone"] = _validar_telefone_e164(data["phone"])
    if "time_zone" in data and data["time_zone"] is not None:
        data["time_zone"] = _validar_fuso(data["time_zone"])
    if "country" in data and data["country"]:
        data["country"] = data["country"].upper()
    atualizado = store.update_user(current_user.id, data)
    return UserOut.model_validate(atualizado)


@router.get("/integracoes/google/connect")
def conectar_google_meet(current_user: UserDTO = Depends(require_psicologo)):
    if not google_oauth_configurado():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Credenciais OAuth2 do Google (GOOGLE_CLIENT_ID / SECRET / REDIRECT_URI) não configuradas.",
        )
    state = criar_token_jwt(
        {"sub": str(current_user.id), "purpose": "google_oauth"},
        expires_delta=timedelta(minutes=15),
    )
    return {"auth_url": gerar_url_autorizacao_google(state)}


@router.get("/integracoes/google/callback")
def callback_google_meet(
    code: str = Query(...),
    state: str = Query(...),
    store: DataStore = Depends(get_store),
):
    try:
        payload = decodificar_token_jwt(state)
        if payload.get("purpose") != "google_oauth":
            raise ValueError("State inválido")
        psicologo_id = int(payload["sub"])
        refresh_token = trocar_codigo_por_refresh_token(code)
        store.update_user(
            psicologo_id,
            {"google_refresh_token_cifrado": cifrar_texto_lgpd(refresh_token)},
        )
        return RedirectResponse(f"{settings.FRONTEND_URL.rstrip('/')}/painel-psicologo?google=conectado")
    except Exception:
        return RedirectResponse(f"{settings.FRONTEND_URL.rstrip('/')}/painel-psicologo?google=erro")


@router.post("/horario-fixo/{solicitacao_id}/aprovar")
def aprovar_horario_fixo(
    solicitacao_id: int,
    background_tasks: BackgroundTasks,
    current_user: UserDTO = Depends(require_psicologo),
    store: DataStore = Depends(get_store),
):
    sol = store.get_solicitacao_by_id(solicitacao_id)
    if not sol or sol.psicologa_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Solicitação não encontrada.")

    paciente = store.get_user_by_id(sol.paciente_id)
    if not paciente:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Paciente não encontrado.")

    paciente = store.update_user(
        paciente.id,
        {
            "tipo_recorrencia": sol.novo_tipo_recorrencia,
            "dia_semana_fixo": sol.novo_dia_semana,
            "horario_fixo": sol.novo_horario,
        },
    )
    store.update_solicitacao(
        sol.id,
        {"status": StatusSolicitacao.APROVADA, "decidido_em": datetime.now(timezone.utc)},
    )

    criadas = regenerar_consultas_recorrentes(store, paciente, current_user, semanas_horizonte=4)  # type: ignore
    background_tasks.add_task(
        notificar_horario_fixo_decisao, paciente, current_user, True, None
    )
    return {"status": "aprovada", "consultas_geradas": len(criadas)}


@router.post("/horario-fixo/{solicitacao_id}/recusar")
def recusar_horario_fixo(
    solicitacao_id: int,
    payload: RecusarRequest,
    background_tasks: BackgroundTasks,
    current_user: UserDTO = Depends(require_psicologo),
    store: DataStore = Depends(get_store),
):
    sol = store.get_solicitacao_by_id(solicitacao_id)
    if not sol or sol.psicologa_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Solicitação não encontrada.")
    store.update_solicitacao(
        sol.id,
        {
            "status": StatusSolicitacao.RECUSADA,
            "justificativa": payload.justificativa,
            "decidido_em": datetime.now(timezone.utc),
        },
    )
    paciente = store.get_user_by_id(sol.paciente_id)
    if paciente:
        background_tasks.add_task(
            notificar_horario_fixo_decisao,
            paciente,
            current_user,
            False,
            payload.justificativa,
        )
    return {"status": "recusada"}


@router.get("/pacientes/{paciente_id}/relatorios")
def listar_relatorios_paciente(
    paciente_id: int,
    current_user: UserDTO = Depends(require_psicologo),
    store: DataStore = Depends(get_store),
):
    paciente = store.get_user_by_id(paciente_id)
    if (
        not paciente
        or paciente.tipo != UserType.Paciente
        or paciente.psicologo_responsavel_id != current_user.id
    ):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Paciente não encontrado.")

    consultas = store.list_consultas(paciente_id=paciente.id)
    relatorios = store.list_relatorios(paciente.id, psicologa_id=current_user.id)

    return {
        "paciente": UserOut.model_validate(paciente).model_dump(),
        "resumo_sessoes": {
            "total": len(consultas),
            "realizadas": sum(1 for c in consultas if c.status == Status.REALIZADA),
            "confirmadas": sum(1 for c in consultas if c.status == Status.CONFIRMADA),
            "canceladas": sum(1 for c in consultas if c.status == Status.CANCELADA),
        },
        "relatorios": [
            RelatorioOut(
                id=r.id,
                paciente_id=r.paciente_id,
                psicologa_id=r.psicologa_id,
                consulta_id=r.consulta_id,
                titulo=r.titulo,
                conteudo=decifrar_texto_lgpd(r.conteudo_criptografado),
                criado_em=r.criado_em,
                atualizado_em=r.atualizado_em,
            ).model_dump()
            for r in relatorios
        ],
    }


@router.post("/pacientes/{paciente_id}/relatorios", response_model=RelatorioOut, status_code=status.HTTP_201_CREATED)
def criar_relatorio_paciente(
    paciente_id: int,
    payload: RelatorioCreate,
    current_user: UserDTO = Depends(require_psicologo),
    store: DataStore = Depends(get_store),
):
    paciente = store.get_user_by_id(paciente_id)
    if (
        not paciente
        or paciente.tipo != UserType.Paciente
        or paciente.psicologo_responsavel_id != current_user.id
    ):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Paciente não encontrado.")

    relatorio = store.create_relatorio(
        {
            "paciente_id": paciente.id,
            "psicologa_id": current_user.id,
            "consulta_id": payload.consulta_id,
            "titulo": payload.titulo.strip(),
            "conteudo_criptografado": cifrar_texto_lgpd(payload.conteudo),
        }
    )

    return RelatorioOut(
        id=relatorio.id,
        paciente_id=relatorio.paciente_id,
        psicologa_id=relatorio.psicologa_id,
        consulta_id=relatorio.consulta_id,
        titulo=relatorio.titulo,
        conteudo=payload.conteudo,
        criado_em=relatorio.criado_em,
        atualizado_em=relatorio.atualizado_em,
    )


@router.delete("/pacientes/{paciente_id}/relatorios/{relatorio_id}")
def excluir_relatorio_paciente(
    paciente_id: int,
    relatorio_id: int,
    current_user: UserDTO = Depends(require_psicologo),
    store: DataStore = Depends(get_store),
):
    paciente = store.get_user_by_id(paciente_id)
    if (
        not paciente
        or paciente.tipo != UserType.Paciente
        or paciente.psicologo_responsavel_id != current_user.id
    ):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Paciente não encontrado.")

    rels = store.list_relatorios(paciente.id, psicologa_id=current_user.id)
    if not any(r.id == relatorio_id for r in rels):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Relatório não encontrado.")

    store.delete_relatorio(relatorio_id)
    return {"status": "excluido", "relatorio_id": relatorio_id}
