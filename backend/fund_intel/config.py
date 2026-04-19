from pathlib import Path
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = f"sqlite+aiosqlite:///{Path(__file__).resolve().parent.parent / 'fund_intel.db'}"
    sync_database_url: str = f"sqlite:///{Path(__file__).resolve().parent.parent / 'fund_intel.db'}"
    upload_dir: str = str(Path(__file__).resolve().parent.parent / "uploads")
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-4-5-20250514"
    risk_free_rate: float = 0.0
    cors_origins: list[str] = ["http://localhost:3000"]
    max_upload_size_mb: int = 50

    model_config = {"env_prefix": "FUND_INTEL_", "env_file": ".env"}

    def validate_api_key(self) -> None:
        """Validate that the Anthropic API key is set. Call before NL query usage."""
        if not self.anthropic_api_key:
            raise ValueError(
                "FUND_INTEL_ANTHROPIC_API_KEY is not set. "
                "Set it in your environment or .env file to use the NL query feature."
            )


settings = Settings()
