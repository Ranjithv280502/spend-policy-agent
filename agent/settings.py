"""Runtime settings for the spend-policy agent."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Env-driven config: Nvidia NIM, gates, and optional Postgres/gateway."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    nvidia_api_key: str = ""
    nvidia_base_url: str = "https://integrate.api.nvidia.com/v1"
    nvidia_model: str = "meta/llama-3.3-70b-instruct"
    mock_llm: bool = False
    postgres_dsn: str = ""
    gateway_url: str = "http://localhost:8080"
    gateway_email: str = "engineer@example.com"
    agent_password: str = "demo123"
    github_token: str = ""
    github_owner: str = "Ranjithv280502"
    github_repo: str = "spend-policy-agent"
    confidence_threshold: float = 0.75
    human_gate_amount: float = 500.0
    max_react_steps: int = 4
    live_mcp: bool = False

    @property
    def project_root(self) -> Path:
        """Repo root containing data/ and skills/."""
        return Path(__file__).resolve().parent.parent


@lru_cache
def get_settings() -> Settings:
    """Cached settings instance."""
    return Settings()
