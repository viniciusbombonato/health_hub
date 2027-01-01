from contextlib import asynccontextmanager
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect, text

from app.api.v1.router import api_router
from app.core.config import settings
from app.db.engine import Base, engine
from app.db.seed import seed_initial_data
from app.db.store import create_store
from app.services.scheduler import iniciar_agendador, parar_agendador

logger = logging.getLogger("health_hub.main")


def _garantir_colunas_integracoes() -> None:
    """Adiciona colunas novas de integração em bancos já existentes sem quebrar o startup."""
    insp = inspect(engine)
    migracoes = [
        ("users", "google_refresh_token_cifrado", "TEXT"),
        ("consultas", "google_event_id", "VARCHAR(255)"),
        ("consultas", "lembrete_2h_enviado", "BOOLEAN DEFAULT FALSE"),
    ]
    with engine.begin() as conn:
        for tabela, coluna, tipo_sql in migracoes:
            if insp.has_table(tabela):
                colunas = {c["name"] for c in insp.get_columns(tabela)}
                if coluna not in colunas:
                    conn.execute(text(f"ALTER TABLE {tabela} ADD COLUMN {coluna} {tipo_sql}"))


@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.PERSISTENCE_BACKEND.lower() != "nocodebackend":
        Base.metadata.create_all(bind=engine)
        _garantir_colunas_integracoes()
    store, db = create_store()
    try:
        seed_initial_data(store)
    except Exception as exc:
        logger.warning("Seed inicial ignorado/adiado no startup: %s: %s", type(exc).__name__, exc)
    finally:
        if db is not None:
            db.close()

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
    store, db = create_store()
    try:
        admin = store.get_user_by_username("admin")
        pacientes_count = len(store.list_pacientes_by_psicologo(admin.id)) if admin else 0
        return {
            "status": "ok",
            "persistence": settings.PERSISTENCE_BACKEND,
            "db_connected": True,
            "seeded": admin is not None,
            "pacientes_count": pacientes_count,
        }
    except Exception as exc:
        return {
            "status": "degraded",
            "persistence": settings.PERSISTENCE_BACKEND,
            "db_connected": False,
            "error": f"{type(exc).__name__}: {exc}",
        }
    finally:
        if db is not None:
            db.close()
