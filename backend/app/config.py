from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    mongo_uri: str = "mongodb://localhost:27017"
    mongo_db: str = "techpath"

    jwt_secret: str  # required, no default
    jwt_expire_minutes: int = 1440

    # Supported providers: "gemini", "groq", "anthropic"
    llm_provider: str = "gemini"
    llm_api_key: str = ""
    anthropic_api_key: str = ""
    llm_model: str = "gemini-3.5-flash-lite"

    embed_provider: str = "local"  # "local" (sentence-transformers) or "gemini" (low-RAM cloud)
    embed_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    chroma_path: str = "./chroma_store"
    uploads_dir: str = "./uploads"
    chunk_size: int = 800
    chunk_overlap: int = 120
    top_k: int = 5
    max_retries: int = 2
    max_distance: float = 0.65  # cosine distance cut-off
    allow_general_fallback: bool = True

    allowed_origins: str = "http://localhost:5173,http://localhost:3000"
    rate_limit_per_minute: int = 20

    admin_email: str = "admin@techpath.ai"
    admin_password: str = "Admin@12345"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    def resolved_llm_api_key(self) -> str:
        """Return the configured LLM API key, supporting legacy ANTHROPIC_API_KEY."""
        return self.llm_api_key or self.anthropic_api_key

    def cors_origins(self) -> list[str]:
        return [o.strip() for o in self.allowed_origins.split(",") if o.strip()]


settings = Settings()
