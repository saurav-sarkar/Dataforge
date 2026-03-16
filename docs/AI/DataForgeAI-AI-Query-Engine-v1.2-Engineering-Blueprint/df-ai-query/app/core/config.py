from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Postgres
    POSTGRES_HOST: str = "postgres"
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = "df_ai"
    POSTGRES_USER: str = "df_ai_user"
    POSTGRES_PASSWORD: str = "df_ai_password"

    # Safety
    DF_AI_MAX_ROWS: int = 5000
    DF_AI_STATEMENT_TIMEOUT_MS: int = 30000

    # Vanna/LLM
    DF_AI_VANNA_MODE: str = "mock"  # mock|openai|azure_openai|ollama
    OPENAI_API_KEY: str | None = None
    AZURE_OPENAI_ENDPOINT: str | None = None
    AZURE_OPENAI_API_KEY: str | None = None
    AZURE_OPENAI_DEPLOYMENT: str | None = None

    # Optional: route execution to existing DFMiner executor
    DFM_EXECUTOR_URL: str | None = None

    LOG_LEVEL: str = "INFO"

    @property
    def sqlalchemy_url(self) -> str:
        return (
            f"postgresql+psycopg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

settings = Settings()
