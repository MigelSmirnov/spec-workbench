from __future__ import annotations

import sys
from pathlib import Path

import pytest


REPO_ROOT = Path(__file__).resolve().parents[1]
TOOLS_DIR = REPO_ROOT / "tools"
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(TOOLS_DIR))


@pytest.fixture(autouse=True)
def sources_said_to_be_none(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> None:
    """A case a test makes without a word on its sources counts here as one that says it has none: else the chain
    stops there, before what the test is about. tests/test_source_ledger.py holds the rule itself."""
    if request.module.__name__.endswith("test_source_ledger"):
        return
    import source_ledger
    from research_workbench import service as research

    undeclared = source_ledger.undeclared
    monkeypatch.setattr(source_ledger, "undeclared",
                        lambda case: undeclared(case) if (case / research.SOURCES_FILE).is_file() else [])
