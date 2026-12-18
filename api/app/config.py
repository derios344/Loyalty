from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    database_url: str
    jwt_secret: str
    access_token_expire_minutes: int = 60
    engine_url: str = "http://localhost:8080"

    model_config = SettingsConfigDict(env_file="../.env", extra="ignore")

settings = Settings()