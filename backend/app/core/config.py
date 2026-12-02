from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_NAME: str = "Peluqueri-APP API"
    API_V1_STR: str = "/api/v1"
    DATABASE_URL: str = "postgresql://admin:adminpassword@db:5432/peluqueriapp"
    REDIS_URL: str = "redis://redis:6379/0"
    SECRET_KEY: str = "super_secret_jwt_key_peluqueriapp_2026"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 120
    TIMEZONE: str = "America/Bogota"
    UPLOAD_DIR: str = "/app/uploads"
    MAX_IMAGE_BYTES: int = 2 * 1024 * 1024

    GOOGLE_CALENDAR_ID: str = ""
    GOOGLE_CREDENTIALS_FILE: str = ""
    CALENDAR_POLL_SECONDS: int = 5
    CALENDAR_MAX_ATTEMPTS: int = 5

    @property
    def calendar_enabled(self) -> bool:
        return bool(self.GOOGLE_CALENDAR_ID and self.GOOGLE_CREDENTIALS_FILE)

    class Config:
        env_file = ".env"

settings = Settings()