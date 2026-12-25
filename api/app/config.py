from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    database_url: str
    jwt_secret: str
    access_token_expire_minutes: int = 60
    engine_url: str = "http://127.0.0.1:8080"
    engine_timeout_seconds: float = 3.0
    allow_registration: bool = False

    model_config = SettingsConfigDict(env_file="../.env", extra="ignore")

    web_dist_dir: str | None = None

settings = Settings()