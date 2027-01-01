from datetime import datetime, timedelta, timezone
import secrets
import string
from typing import Optional
import bcrypt
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer

from app.core.config import settings
from app.db.store import DataStore, UserDTO, get_store
from app.models.user import UserType

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

_PASSWORD_ALPHABET = string.ascii_letters + string.digits + "!@#$%&*"


def gerar_senha_aleatoria_12() -> str:
    """Gera senha aleatória criptograficamente segura com exatamente 12 caracteres."""
    # Garante presença de maiúscula, minúscula, dígito e símbolo
    chars = [
        secrets.choice(string.ascii_uppercase),
        secrets.choice(string.ascii_lowercase),
        secrets.choice(string.digits),
        secrets.choice("!@#$%&*"),
    ]
    chars.extend(secrets.choice(_PASSWORD_ALPHABET) for _ in range(8))
    secrets.SystemRandom().shuffle(chars)
    return "".join(chars)


def gerar_hash_senha(senha: str) -> str:
    """Gera hash bcrypt unidirecional da senha."""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(senha.encode("utf-8"), salt).decode("utf-8")


def verificar_senha(senha_pura: str, senha_hash: Optional[str]) -> bool:
    """Verifica senha em texto puro contra hash bcrypt."""
    if not senha_pura or not senha_hash:
        return False
    try:
        return bcrypt.checkpw(senha_pura.encode("utf-8"), senha_hash.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def criar_token_jwt(dados: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Gera JWT assinado com expiração."""
    payload = dados.copy()
    exp = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    payload.update({"exp": exp})
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decodificar_token_jwt(token: str) -> dict:
    """Decodifica e valida assinatura/expiração do JWT."""
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="O token de acesso expirou. Faça login novamente.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token de acesso inválido.",
            headers={"WWW-Authenticate": "Bearer"},
        )


def get_current_user(
    token: str = Depends(oauth2_scheme),
    store: DataStore = Depends(get_store),
) -> UserDTO:
    """Dependência FastAPI que retorna o usuário autenticado via DataStore."""
    payload = decodificar_token_jwt(token)
    username = payload.get("sub")
    if not username:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido: usuário ausente.",
        )
    user = store.get_user_by_username(username)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuário não encontrado.",
        )
    return user


def require_psicologo(current_user: UserDTO = Depends(get_current_user)) -> UserDTO:
    """Garante acesso exclusivo a usuários com papel psicólogo."""
    if current_user.tipo != UserType.Psicologo:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acesso restrito a psicólogos.",
        )
    return current_user


def require_paciente(current_user: UserDTO = Depends(get_current_user)) -> UserDTO:
    """Garante acesso exclusivo a usuários com papel paciente."""
    if current_user.tipo != UserType.Paciente:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acesso restrito a pacientes.",
        )
    return current_user
