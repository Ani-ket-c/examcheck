"""ExamCheck — Configuration via environment variables."""

from pathlib import Path
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # --- app ---
    app_name: str = "ExamCheck"
    debug: bool = False
    secret_key: str = "CHANGE-ME-in-production-use-a-real-secret"
    access_token_expire_minutes: int = 480  # 8 hours

    # --- database ---
    database_url: str = "sqlite:///./examcheck.db"

    # --- storage ---
    storage_root: Path = Path("./storage")
    page_render_dpi: int = 150
    max_upload_mb: int = 50

    # --- pipeline ---
    pipeline_mode: str = "simple"  # simple | agentic
    ocr_provider: str = "paddle"  # paddle | mock (demo fixtures only)

    # --- LLM ---
    llm_provider: str = "ollama"  # ollama | mock
    llm_model: str = "gemma4:12b"
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_timeout_seconds: int = 180
    ollama_num_gpu: int = 0
    groq_api_key: str = ""
    groq_base_url: str = "https://api.groq.com/openai/v1"
    groq_model: str = "openai/gpt-oss-20b"
    groq_timeout_seconds: int = 120

    # --- adapter slot for supervisor's existing LLM backend ---
    # ADAPTER_SLOT: Set these when integrating the supervisor's code.
    # supervisor_llm_endpoint: str = ""
    # supervisor_llm_api_key: str = ""

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}


@lru_cache()
def get_settings() -> Settings:
    return Settings()
