from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str
    environment: str
    debug: bool
    log_level: str
    database_url: str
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
    discord_client_id: str = ""
    discord_client_secret: str = ""
    discord_redirect_uri: str = ""
    discord_bot_token: str = ""
    clickup_client_id: str = ""
    clickup_client_secret: str = ""
    clickup_redirect_uri: str = ""
    notion_client_id: str = ""
    notion_client_secret: str = ""
    notion_redirect_uri: str = ""
    slack_client_id: str = ""
    slack_client_secret: str = ""
    slack_redirect_uri: str = ""
    google_client_id: str = ""
    google_client_secret: str = ""
    gmail_redirect_uri: str = ""
    google_drive_redirect_uri: str = ""
    microsoft_client_id: str = ""
    microsoft_client_secret: str = ""
    outlook_redirect_uri: str = ""
    sharepoint_redirect_uri: str = ""

    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


    @property
    def is_development(self) -> bool:
        return self.environment.lower() in {"development", "dev", "local"}


settings = Settings()
