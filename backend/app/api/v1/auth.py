from fastapi import APIRouter, Depends, HTTPException, status

from app.core.security import (
    criar_token_jwt,
    gerar_hash_senha,
    get_current_user,
    verificar_senha,
)
from app.db.store import DataStore, UserDTO, get_store
from app.schemas.domain import ChangePasswordRequest, LoginRequest, TokenResponse, UserOut

router = APIRouter(prefix="/auth", tags=["Autenticação"])


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, store: DataStore = Depends(get_store)):
    user = store.get_user_by_username(payload.username)
    if not user or not verificar_senha(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuário ou senha inválidos.",
        )
    token = criar_token_jwt({"sub": user.username, "tipo": user.tipo.value, "uid": user.id})
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut)
def me(current_user: UserDTO = Depends(get_current_user)):
    return UserOut.model_validate(current_user)


@router.post("/change-password")
def change_password(
    payload: ChangePasswordRequest,
    current_user: UserDTO = Depends(get_current_user),
    store: DataStore = Depends(get_store),
):
    if not verificar_senha(payload.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Senha atual incorreta.",
        )
    store.update_user(current_user.id, {"password_hash": gerar_hash_senha(payload.new_password)})
    return {"message": "Senha alterada com sucesso."}
