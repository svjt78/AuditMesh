from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    APP_NAME: str = "AuditMesh"
    DATA_DIR: str = "/data"
    CORS_ORIGINS: str = "http://localhost:3024"

    # LLM
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-3.5-turbo"
    ENABLE_LLM_EXPLANATIONS: bool = True

    # Ports
    FRONTEND_PORT: int = 3024
    BACKEND_PORT: int = 8024

    # Seed & Drift
    SEED: int = 42
    DRIFT_MODE: str = "none"  # none | seasonal | shock

    # Observability
    PROMETHEUS_ENABLED: bool = True

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",")]

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
