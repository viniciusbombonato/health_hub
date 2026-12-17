from fastapi import APIRouter

from app.api.v1 import auth, meta, paciente, psicologo

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router)
api_router.include_router(paciente.router)
api_router.include_router(psicologo.router)
api_router.include_router(meta.router)
