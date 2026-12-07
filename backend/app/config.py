"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(REPO_ROOT / ".env", override=False)


@dataclass(frozen=True, slots=True)
class Settings:
    """Runtime settings for pipeline and web API."""

    llm_base_url: str
    llm_model: str
    llm_api_key: str
    data_dir: Path
    output_dir: Path
    database_url: str
    llm_timeout_seconds: float = 45.0
    llm_max_retries: int = 3
    llm_max_rate_limit_retries: int = 5
    llm_request_delay_seconds: float = 0.0


def _parse_float_env(name: str, default: float) -> float:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    try:
        return max(0.0, float(raw))
    except ValueError:
        return default


def get_settings() -> Settings:
    """Read current settings from environment variables."""
    data_dir = Path(os.getenv("BRASSWORK_DATA_DIR", str(REPO_ROOT / "data")))
    output_dir = Path(os.getenv("BRASSWORK_OUTPUT_DIR", str(REPO_ROOT / "output")))
    db_path = Path(os.getenv("BRASSWORK_DB_PATH", str(REPO_ROOT / "backend" / "brasswork.db")))
    return Settings(
        llm_base_url=os.getenv("LLM_BASE_URL", "").strip(),
        llm_model=os.getenv("LLM_MODEL", "").strip(),
        llm_api_key=os.getenv("LLM_API_KEY", "").strip(),
        data_dir=data_dir,
        output_dir=output_dir,
        database_url=os.getenv("DATABASE_URL", f"sqlite:///{db_path.as_posix()}"),
        llm_request_delay_seconds=_parse_float_env("LLM_REQUEST_DELAY_SECONDS", 0.0),
    )
