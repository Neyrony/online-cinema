from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    POSTGRES_DB: str
    POSTGRES_USER: str
    POSTGRES_PASSWORD: str
    POSTGRES_HOST: str
    POSTGRES_PORT: int = 5432
    POSTGRES_ECHO: bool = False

    JWT_ACCESS_SECRET_KEY: str
    JWT_REFRESH_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    MAILPIT_HOST: str
    MAILPIT_PORT: int = 1025
    MAILPIT_START_TLS: bool = False
    MAILPIT_USERNAME: str | None = None
    MAILPIT_PASSWORD: str | None = None
    MAILPIT_FROM_EMAIL: str = "noreply@onlinecinema.com"

    S3_ENDPOINT_URL: str
    S3_PUBLIC_URL: str
    S3_ACCESS_KEY: str
    S3_SECRET_KEY: str
    S3_BUCKET_NAME: str

    ACTIVATION_TOKEN_EXPIRE_DAYS: int
    RESET_PASSWORD_TOKEN_EXPIRE_MINUTES: int

    MONGO_INITDB_ROOT_USERNAME: str
    MONGO_INITDB_ROOT_PASSWORD: str
    MONGO_INITDB_DATABASE: str
    MONGO_INITDB_HOST: str
    MONGO_INITDB_PORT: int = 27017

    REDIS_HOST: str
    REDIS_PORT: int = 6379
    REDIS_PASSWORD: str

    model_config = SettingsConfigDict(
        case_sensitive=True,
        extra="ignore",
        env_file=".env",
    )

    @property
    def postgres_database_url(self):
        return (
            f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    @property
    def mongo_database_url(self):
        return (
            f"mongodb://{self.MONGO_INITDB_ROOT_USERNAME}"
            f":{self.MONGO_INITDB_ROOT_PASSWORD}"
            f"@{self.MONGO_INITDB_HOST}"
            f":{self.MONGO_INITDB_PORT}"
            f"/?authSource=admin"
        )

    @property
    def celery_broker_url(self) -> str:
        return f"redis://:{self.REDIS_PASSWORD}@{self.REDIS_HOST}:{self.REDIS_PORT}/0"

    @property
    def celery_backend_url(self) -> str:
        return f"redis://:{self.REDIS_PASSWORD}@{self.REDIS_HOST}:{self.REDIS_PORT}/1"


settings = Settings()
