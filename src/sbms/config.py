from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="SBMS_", env_file=".env", extra="ignore")

    database_url: str = "sqlite:///.sbms/sbms.db"
    data_dir: Path = Path(".sbms")
    embedding_provider: str = "fastembed"  # fastembed, openai, or none
    embedding_model: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    embedding_base_url: str = "https://api.openai.com/v1"
    embedding_api_key: str = ""
    api_key: str = ""
    max_upload_bytes: int = Field(default=20 * 1024 * 1024, gt=0)
    max_package_bytes: int = Field(default=50 * 1024 * 1024, gt=0)
    max_package_files: int = Field(default=2000, gt=0)
