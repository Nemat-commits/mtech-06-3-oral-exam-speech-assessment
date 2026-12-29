from __future__ import annotations
from functools import lru_cache
from pathlib import Path
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore", case_sensitive=False)
    app_env: str = Field(default="development")
    app_name: str = Field(default="Oral Exam Speech Assessment (Project 06.3)")
    app_version: str = Field(default="1.0.0")
    database_url: str = Field(default="sqlite:///./data/oral_exam.db")
    whisper_model_name: str = Field(default="openai/whisper-tiny.en")
    audio_storage_dir: Path = Field(default=Path("data/sample/audio"))
    artifacts_dir: Path = Field(default=Path("artifacts"))
    random_seed: int = Field(default=42)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
