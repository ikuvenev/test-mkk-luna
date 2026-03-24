from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Database
    database_url: str = "postgresql+asyncpg://mkkluna:mkkluna@localhost:5432/mkkluna"

    # RabbitMQ
    rabbitmq_url: str = "amqp://guest:guest@localhost:5672/"

    # API
    api_key: str = "secret-api-key"

    # Outbox
    outbox_poll_interval: float = 1.0
    outbox_batch_size: int = 50

    # Webhook
    webhook_timeout: float = 10.0
    webhook_max_retries: int = 3

    # Retry (exponential: base_delay * multiplier^attempt)
    retry_base_delay_ms: int = 5000
    retry_multiplier: int = 3
    retry_max_attempts: int = 3

    # Logging
    log_level: str = "INFO"
    log_format: str = "json"


settings = Settings()
