from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configurações centralizadas da aplicação Health Hub."""

    PERSISTENCE_BACKEND: str = "sqlalchemy"  # "sqlalchemy" | "nocodebackend"
    DATABASE_URL: str = "sqlite:///health_hub.db"

    # NoCodeBackend (homologação / produção alternativa)
    NOCODEBACKEND_BASE_URL: str = "https://api.nocodebackend.com"
    NOCODEBACKEND_INSTANCE: str = "778170_health_hub"
    NOCODEBACKEND_API_KEY: str = ""

    # Segurança e Autenticação JWT
    SECRET_KEY: str = "health_hub_dev_secret_key_change_in_production_32bytes"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24

    # Chave Fernet para criptografia LGPD (se vazia em dev, deriva determinística local)
    LGPD_FERNET_KEY: str = ""

    # Integração WhatsApp (Evolution API)
    EVOLUTION_API_URL: str = ""
    EVOLUTION_API_KEY: str = ""
    EVOLUTION_INSTANCE: str = ""
    REMINDER_LEAD_HOURS: int = 24

    # Google Meet / Calendar (OAuth2)
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    GOOGLE_REDIRECT_URI: str = ""
    MEET_FALLBACK_URL: str = "https://meet.google.com/lookup/health-hub-sessao"
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"
    FRONTEND_URL: str = "https://health-hub-1-7oxn.onrender.com"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
