from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "postgresql+asyncpg://fifod:fifod@db:5432/fifod"

    # External device API
    DEVICE_API_URL: str = "https://testovoe-fifod.hex.team/api/tferma/v1/device"
    DEVICE_API_TOKEN: str = ""

    # File storage directory
    FILE_DIR: str = "/app/files"

    # JWT Auth
    JWT_SECRET: str = "change-me-in-production-please"
    JWT_EXPIRE_MINUTES: int = 60

    # Cache TTL (seconds)
    CACHE_DEVICES_TTL: int = 30   # how long to cache external device list
    CACHE_FILES_TTL: int = 10     # how long to cache local file list

    # Max concurrent background processing tasks
    MAX_CONCURRENT_TASKS: int = 3

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
