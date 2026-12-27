"""Application configuration.

All secrets and environment-specific values are read from environment
variables (optionally loaded from a local ``.env`` file). Nothing sensitive is
hard-coded and ``.env`` is excluded from version control.
"""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def _env_bool(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


class Settings:
    """Runtime settings, evaluated lazily so tests and scripts can override env vars."""

    @property
    def app_name(self) -> str:
        return os.getenv("APP_NAME", "NexusERP Intelligence")

    @property
    def app_version(self) -> str:
        return "1.0.0"

    @property
    def company_name(self) -> str:
        return os.getenv("COMPANY_NAME", "Nexus Manufacturing & Distribution")

    @property
    def base_dir(self) -> Path:
        return BASE_DIR

    @property
    def data_dir(self) -> Path:
        return Path(os.getenv("DATA_DIR", str(BASE_DIR / "data")))

    @property
    def raw_dir(self) -> Path:
        return self.data_dir / "raw"

    @property
    def processed_dir(self) -> Path:
        return self.data_dir / "processed"

    @property
    def reports_dir(self) -> Path:
        return self.data_dir / "reports"

    @property
    def logs_dir(self) -> Path:
        return self.data_dir / "logs"

    @property
    def database_url(self) -> str:
        url = (os.getenv("DATABASE_URL") or "").strip()
        if url:
            if url.startswith("sqlite:///") and not url.startswith("sqlite:////"):
                candidate = Path(url.replace("sqlite:///", "", 1))
                if not candidate.is_absolute():
                    url = f"sqlite:///{(BASE_DIR / candidate).as_posix()}"
            return url
        return f"sqlite:///{(self.data_dir / 'erp.db').as_posix()}"

    @property
    def db_path(self) -> Path | None:
        url = self.database_url
        if url.startswith("sqlite:///"):
            return Path(url.replace("sqlite:///", "", 1))
        return None

    # ------------------------------------------------------------------ LLM
    @property
    def openai_api_key(self) -> str:
        return (os.getenv("OPENAI_API_KEY") or "").strip()

    @property
    def openai_base_url(self) -> str | None:
        value = (os.getenv("OPENAI_BASE_URL") or "").strip()
        return value or None

    @property
    def llm_model(self) -> str:
        return os.getenv("LLM_MODEL", "gpt-4o-mini")

    @property
    def llm_temperature(self) -> float:
        return float(os.getenv("LLM_TEMPERATURE", "0.2"))

    @property
    def llm_max_tokens(self) -> int:
        return int(os.getenv("LLM_MAX_TOKENS", "900"))

    @property
    def llm_timeout(self) -> float:
        return float(os.getenv("LLM_TIMEOUT", "45"))

    @property
    def llm_mode(self) -> str:
        return os.getenv("LLM_MODE", "auto").strip().lower()

    @property
    def llm_configured(self) -> bool:
        return bool(self.openai_api_key) and self.llm_mode != "offline"

    @property
    def llm_status_label(self) -> str:
        if self.llm_configured:
            return f"LLM online · {self.llm_model}"
        return "Demo mode · no API key"

    # ------------------------------------------------------------------ Auth
    @property
    def auth_enabled(self) -> bool:
        return _env_bool("AUTH_ENABLED", True)

    # -------------------------------------------------------------- Dataset
    @property
    def data_start(self) -> str:
        return os.getenv("DATA_START", "2023-01-01")

    @property
    def data_end(self) -> str:
        return os.getenv("DATA_END", "2026-11-30")

    @property
    def random_seed(self) -> int:
        return int(os.getenv("RANDOM_SEED", "42"))

    @property
    def log_level(self) -> str:
        return os.getenv("LOG_LEVEL", "INFO").upper()

    def ensure_dirs(self) -> None:
        for path in (
            self.data_dir,
            self.raw_dir,
            self.processed_dir,
            self.reports_dir,
            self.logs_dir,
        ):
            path.mkdir(parents=True, exist_ok=True)


settings = Settings()
