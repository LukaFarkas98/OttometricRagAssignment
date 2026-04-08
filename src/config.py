from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    app_name: str = "Local Email RAG"
    data_dir: Path = Field(default=PROJECT_ROOT / "data")
    vector_dir: Path = Field(default=PROJECT_ROOT / "data" / "vector_store")
    sample_email_dir: Path = Field(default=PROJECT_ROOT / "data" / "sample_emails")
    metrics_dir: Path = Field(default=PROJECT_ROOT / "data" / "metrics")

    embedding_model_name: str = "BAAI/bge-small-en-v1.5"
    llm_provider: str = "ollama"
    ollama_base_url: str = "http://localhost:11434"
    llm_model_name: str = "phi3:mini"

    chroma_collection_name: str = "emails"
    default_top_k: int = 5
    chunk_size: int = 1200
    chunk_overlap: int = 150

    gmail_credentials_file: Path = Field(default=PROJECT_ROOT / "credentials.json")
    gmail_token_file: Path = Field(default=PROJECT_ROOT / "token.json")
    gmail_query: str = ""
    drive_token_file: Path = Field(default=PROJECT_ROOT / "token_drive.json")
    drive_query: str = "trashed=false"


settings = Settings()
