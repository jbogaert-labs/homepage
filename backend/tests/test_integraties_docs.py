"""Ronde 15 nr. 9: elke soort integratie, elke instelling (config_help) en elk geheim (secret_help) staat in
docs/integraties.md. Een nieuwe instelling zonder uitleg laat deze test falen."""
from pathlib import Path

import pytest

from app.integrations import REGISTRY

DOCS = Path(__file__).resolve().parents[2] / "docs"
NAMES = ["integraties.md", "integraties.nl.md"]


@pytest.mark.parametrize("name", NAMES)
def test_elke_soort(name):
    doc = (DOCS / name).read_text()
    assert [n for n in REGISTRY if f"`{n}`" not in doc] == []


@pytest.mark.parametrize("name", NAMES)
def test_elke_instelling_en_elk_geheim(name):
    doc = (DOCS / name).read_text()
    missing = {n: [k for k in [*(c.config_help or {}), *(c.secret_help or {})] if k != "url" and f"`{k}`" not in doc]
               for n, c in REGISTRY.items()}
    assert {n: ks for n, ks in missing.items() if ks} == {}
