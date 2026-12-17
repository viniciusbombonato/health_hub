import base64
import hashlib
from cryptography.fernet import Fernet
from app.core.config import settings


def _get_fernet() -> Fernet:
    """Retorna instância Fernet configurada via LGPD_FERNET_KEY ou derivada do SECRET_KEY em dev."""
    raw_key = settings.LGPD_FERNET_KEY.strip()
    if raw_key:
        key_bytes = raw_key.encode("utf-8")
    else:
        digest = hashlib.sha256(settings.SECRET_KEY.encode("utf-8")).digest()
        key_bytes = base64.urlsafe_b64encode(digest)
    return Fernet(key_bytes)


def cifrar_texto_lgpd(texto_plano: str) -> str:
    """Cifra conteúdo clínico sensível antes de persistir no banco de dados."""
    if not texto_plano:
        return ""
    return _get_fernet().encrypt(texto_plano.encode("utf-8")).decode("utf-8")


def decifrar_texto_lgpd(texto_cifrado: str) -> str:
    """Decifra conteúdo clínico apenas em memória para o psicólogo autorizado."""
    if not texto_cifrado:
        return ""
    return _get_fernet().decrypt(texto_cifrado.encode("utf-8")).decode("utf-8")


def mascarar_telefone(telefone: str) -> str:
    """Mascara telefone para logs compatíveis com LGPD (ex: +5511****8888)."""
    if len(telefone) <= 6:
        return "***"
    return f"{telefone[:5]}****{telefone[-4:]}"
