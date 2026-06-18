from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    youtube_api_key: str = ""
    youtube_channel_id: str = ""

    google_client_id: str = ""
    google_client_secret: str = ""
    google_refresh_token: str = ""

    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "youtube_etl"
    postgres_user: str = "airflow"
    postgres_password: str = "airflow"

    airbyte_url: str = "http://localhost:8000"
    airbyte_client_id: str = ""
    airbyte_client_secret: str = ""
    airbyte_connection_id: str = ""

    @property
    def postgres_dsn(self) -> str:
        return (
            f"postgresql://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


settings = Settings()
