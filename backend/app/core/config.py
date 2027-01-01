from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


def _is_local_proxy_url(url: str) -> bool:
    return any(
        host in url
        for host in (
            "litellm:4000",
            "127.0.0.1:4000",
            "localhost:4000",
            "127.0.0.1:4001",
            "localhost:4001",
            "host.docker.internal:4000",
            "host.docker.internal:4001",
        )
    )


class Settings(BaseSettings):
    app_name: str
    environment: str
    debug: bool
    log_level: str
    database_url: str
    auto_run_migrations: bool = False
    jwt_secret: str
    jwt_algorithm: str
    jwt_verification_expire_minutes: int
    jwt_access_expire_minutes: int = 60
    jwt_refresh_expire_minutes: int = 10080
    backend_url: str
    frontend_url: str = "http://localhost:3000"
    smtp_enabled: bool
    smtp_host: str
    smtp_port: int
    smtp_use_tls: bool
    smtp_user: str = ""
    smtp_username: str = ""
    smtp_password: str
    smtp_from_name: str
    smtp_from_email: str
    integration_encryption_key: str = ""
    discord_app_id: str = ""
    discord_client_id: str = ""
    discord_client_secret: str = ""
    discord_redirect_uri: str = ""
    discord_bot_token: str = ""
    discord_public_key: str = ""
    clickup_client_id: str = ""
    clickup_client_secret: str = ""
    clickup_redirect_uri: str = ""
    notion_client_id: str = ""
    notion_client_secret: str = ""
    NOTION_AUTH_URL: str = ""
    slack_client_id: str = ""
    slack_client_secret: str = ""
    slack_redirect_uri: str = ""
    google_client_id: str = ""
    google_client_secret: str = ""
    google_chat_redirect_uri: str = ""
    google_workspace_redirect_uri: str = ""
    llm_provider: str = "nvidia"
    nvidia_api_key: str = ""
    nvidia_base_url: str = "https://integrate.api.nvidia.com/v1"
    openrouter_api_key: str = ""
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    llm_base_url: str = ""
    llm_api_key: str = ""
    llm_router_model: str = "nvidia/nemotron-3.5-lightning-30b-a3b"
    llm_chat_model: str = "nvidia/nemotron-3.5-super-vl-120b-a12b"
    llm_router_disable_thinking: bool = True
    rag_numeric_citations: bool = True
    rag_hybrid_search: bool = False
    rag_rerank: bool = True
    rag_chunk_context: bool = True
    rag_decompose: bool = False
    rag_nomic_prefixes: bool = True
    rag_math_tool: bool = True
    embedding_base_url: str = ""
    embedding_api_key: str = ""
    embedding_model: str = "nvidia/nemotron-3.5-embed-1b"
    embedding_dim: int = Field(default=1024, ge=1, le=8192)
    embedding_send_input_type: bool = False
    embedding_send_truncate: bool = False
    embedding_mrl_truncate: bool = False
    embedding_batch_size: int = Field(default=32, ge=1, le=256)
    llm_timeout_seconds: float = Field(default=30.0, gt=0.0, le=300.0)
    llm_max_retries: int = Field(default=2, ge=0, le=5)

    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @property
    def is_development(self) -> bool:
        return self.environment.lower() in {"development", "dev", "local"}

    @property
    def resolved_llm_base_url(self) -> str:
        return (self.llm_base_url or self.nvidia_base_url).strip()

    @property
    def resolved_llm_api_key(self) -> str:
        if self.llm_api_key.strip():
            return self.llm_api_key.strip()
        url = self.resolved_llm_base_url.lower()
        if "openrouter.ai" in url:
            return self.openrouter_api_key.strip()
        if _is_local_proxy_url(url):
            return "sk-sank-local"
        return self.nvidia_api_key.strip()

    @property
    def resolved_embedding_base_url(self) -> str:
        return (self.embedding_base_url or self.nvidia_base_url).strip()

    @property
    def resolved_embedding_api_key(self) -> str:
        if self.embedding_api_key.strip():
            return self.embedding_api_key.strip()
        url = self.resolved_embedding_base_url.lower()
        if "openrouter.ai" in url:
            return self.openrouter_api_key.strip()
        if _is_local_proxy_url(url):
            return "sk-sank-local"
        return self.nvidia_api_key.strip()


settings = Settings()
