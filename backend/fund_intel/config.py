from pathlib import Path

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Database — defaults match the dev docker-compose Postgres service
    database_url: str = "postgresql+asyncpg://fund_intel:postgres@localhost:5432/fund_intel"
    sync_database_url: str = "postgresql+psycopg://fund_intel:postgres@localhost:5432/fund_intel"

    upload_dir: str = str(Path(__file__).resolve().parent.parent / "uploads")

    # Anthropic
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-4-5-20250514"
    anthropic_max_tokens: int = 2048

    # Metrics
    risk_free_rate: float = 0.0

    # Server
    cors_origins: list[str] = ["http://localhost:3000"]
    max_upload_size_mb: int = 50

    # Rate limit / cost control
    max_nl_queries_per_day: int = 500

    # Optional Redis (shared state for rate limiter + NL budget across replicas).
    # When empty, slowapi uses in-memory storage and NL budget uses a process-local counter.
    redis_url: str = ""

    # Environment flag drives log format (dev = console, prod = JSON)
    environment: str = "dev"

    model_config = {"env_prefix": "FUND_INTEL_", "env_file": ".env", "extra": "ignore"}

    def validate_api_key(self) -> None:
        """Validate that the Anthropic API key is set. Call before NL query usage."""
        if not self.anthropic_api_key:
            raise ValueError(
                "FUND_INTEL_ANTHROPIC_API_KEY is not set. "
                "Set it in your environment or .env file to use the NL query feature."
            )


settings = Settings()
