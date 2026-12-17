from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import settings
from app.db.engine import Base, SessionLocal, engine
from app.db.seed import seed_initial_data
from app.services.scheduler import iniciar_agendador, parar_agendador


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_initial_data(db)
    iniciar_agendador()
    yield
    parar_agendador()


app = FastAPI(
    title="Health Hub REST API",
    description="API REST desacoplada de gestão clínica psicológica com LGPD e Evolution API",
    version="0.4.0",
    lifespan=lifespan,
)

origins = [o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "ok", "persistence": settings.PERSISTENCE_BACKEND}
