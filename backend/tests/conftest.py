import os
from pathlib import Path

import pytest

os.environ.setdefault("LLM_PROVIDER", "none")  # tests never call a real model

from aiact_rag.ingest import load_units, parse_html  # noqa: E402
from aiact_rag.pipeline import UNITS_PATH  # noqa: E402

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="session")
def mini_units():
    return parse_html((FIXTURES / "mini_oj.html").read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def corpus():
    return load_units(UNITS_PATH)
