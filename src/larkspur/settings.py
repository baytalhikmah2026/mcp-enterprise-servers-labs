"""The data room's settings, read from environment variables that start with LARKSPUR_.

Values come from, in this order (a later source wins):
  1. the defaults below
  2. .env in the project folder (optional, never committed)
  3. ~/.config/larkspur/larkspur.env (secrets, outside the repository)
  4. real environment variables

Show the current settings:  uv run python -m larkspur.settings
"""
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

SECRETS_FILE = Path.home() / ".config" / "larkspur" / "larkspur.env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="LARKSPUR_",
        env_file=(".env", SECRETS_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    dataroom_dir: Path = Path("dataroom")
    notes_key: SecretStr = SecretStr("")
    # Lab 4: the local AI model
    ollama_host: str = "http://127.0.0.1:11434"
    chat_model: str = "llama3.2:3b"
    embed_model: str = "nomic-embed-text:v1.5"
    # Lab 8: tools
    max_doc_chars: int = 6000
    notes_dir: Path = Path("var/notes")
    # Lab 9: the agent (and since Lab 11, the longest answer it may write, in tokens)
    agent_max_tokens: int = 400
    agent_max_steps: int = 6


if __name__ == "__main__":
    settings = Settings()
    for name, value in settings.model_dump().items():
        print(f"{name:<14} {value!r}")
