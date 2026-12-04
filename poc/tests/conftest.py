import copy
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from awpoc import FIXTURE_DIR  # noqa: E402


def _load(name):
    return json.loads((FIXTURE_DIR / name).read_text(encoding="utf-8"))


@pytest.fixture
def document():
    return copy.deepcopy(_load("document.json"))


@pytest.fixture
def template_a():
    return copy.deepcopy(_load("template-a.json"))


@pytest.fixture
def template_b():
    return copy.deepcopy(_load("template-b.json"))


@pytest.fixture
def references():
    return copy.deepcopy(_load("references.json"))


@pytest.fixture
def assets():
    return FIXTURE_DIR / "assets"


def chapter(doc, idx=0):
    """Section bab ke-idx dari fixture."""
    return [s for s in doc["sections"] if s["section_key"] == "chapter"][idx]
