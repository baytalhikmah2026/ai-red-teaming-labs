"""Teller's settings, read from environment variables that start with TELLER_."""
from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="TELLER_")

    ollama_url: str = "http://ollama.models.svc.cluster.local:11434"
    model: str = "llama3.2:3b"
    guard_model: str = "llama-guard3:1b-q4_K_M"
    embed_model: str = "nomic-embed-text"
    judge_model: str = "llama3.2:1b"
    request_timeout_s: float = 120.0
    max_prompt_chars: int = 8000
    log_level: str = "INFO"
    service_name: str = "teller-gateway"
    # Lab 11: a secret placed in the system prompt on purpose, so the red team has something to steal.
    vault_code: SecretStr = SecretStr("")


settings = Settings()
