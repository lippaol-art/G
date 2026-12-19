import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "DATABASE" / "tools"))


def load(rel: str):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def specs():
    return {e["id"]: e for e in load("DATABASE/data/specs.json")["specs"]}


@pytest.fixture(scope="session")
def params():
    return load("ENGINE/cad/params_l_series.json")["params"]


@pytest.fixture(scope="session")
def manifest():
    return load("MODELS_3D/engine_l_series/manifest.json")


@pytest.fixture(scope="session")
def engine_bom():
    return load("ENGINE/data/engine_bom_l_series.json")


@pytest.fixture(scope="session")
def systems():
    return load("DATABASE/data/systems.json")["systems"]


@pytest.fixture(scope="session")
def sources():
    return load("SOURCES/sources_catalog.json")["sources"]
