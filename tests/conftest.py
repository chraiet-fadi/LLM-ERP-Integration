"""Shared pytest fixtures.

Tests never touch the real database and never call an external LLM:
- the validation dataset has hand-computed expected KPIs (see database.seed.VALIDATION_EXPECTED)
- the full synthetic dataset is generated once per session for sanity/consistency checks
"""
from __future__ import annotations

import os
import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

os.environ["AUTH_ENABLED"] = "false"
os.environ["LLM_MODE"] = "offline"
os.environ["OPENAI_API_KEY"] = ""

from database.connection import dispose_engines, get_engine  # noqa: E402
from database.seed import seed_database, seed_validation_dataset  # noqa: E402
from src.business_intelligence import BusinessIntelligence  # noqa: E402
from src.llm_assistant import ERPAssistant  # noqa: E402
from src.tools import AnalyticsToolkit  # noqa: E402

VALIDATION_AS_OF = date(2025, 6, 30)


@pytest.fixture(scope="session")
def validation_engine(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("validation_db") / "validation.db"
    engine = get_engine(f"sqlite:///{db_path}")
    seed_validation_dataset(engine, force=True)
    yield engine
    engine.dispose()
    dispose_engines()


@pytest.fixture(scope="session")
def full_engine(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("full_db") / "full.db"
    engine = get_engine(f"sqlite:///{db_path}")
    seed_database(engine, force=True, verbose=False)
    yield engine
    engine.dispose()
    dispose_engines()


@pytest.fixture()
def import_engine(tmp_path):
    """Function-scoped validation database for tests that mutate data."""
    db_path = tmp_path / "import.db"
    engine = get_engine(f"sqlite:///{db_path}")
    seed_validation_dataset(engine, force=True)
    yield engine
    engine.dispose()


@pytest.fixture()
def validation_bi(validation_engine) -> BusinessIntelligence:
    return BusinessIntelligence(validation_engine, as_of=VALIDATION_AS_OF)


@pytest.fixture()
def toolkit(validation_engine) -> AnalyticsToolkit:
    return AnalyticsToolkit(validation_engine)


@pytest.fixture()
def assistant(validation_engine) -> ERPAssistant:
    return ERPAssistant(validation_engine, api_key="", mode="auto")
