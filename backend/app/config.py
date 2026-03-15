from pydantic_settings import BaseSettings
from pathlib import Path


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://whr@localhost:5432/research_idea"
    redis_url: str = "redis://localhost:6379/0"
    debug: bool = True
    data_dir: Path = Path("./data")

    # LLM API Keys
    openai_api_key: str = ""
    anthropic_api_key: str = ""
    gemini_api_key: str = ""

    # Encryption key for storing API keys in DB
    encryption_key: str = "change-me-in-production"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}

    @property
    def papers_dir(self) -> Path:
        d = self.data_dir / "papers"
        d.mkdir(parents=True, exist_ok=True)
        return d


settings = Settings()
