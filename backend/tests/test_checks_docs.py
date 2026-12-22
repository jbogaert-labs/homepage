"""Ronde 12 nr. 9: elk veld van een check staat in de tabel "All fields" van docs/checks.md (en "Alle velden" van
docs/checks.nl.md), en omgekeerd."""

import re
from pathlib import Path

import pytest

from app.schemas import CHECK_TYPES, CheckIn

DOCS = Path(__file__).resolve().parents[2] / "docs"
# (bestand, kop van de tabel, woorden voor "alle" en "tcp met TLS")
LANGS = [("checks.md", "## All fields", {"all", "tcp with TLS"}), ("checks.nl.md", "## Alle velden", {"alle", "tcp met TLS"})]
DOC = DOCS / "checks.md"


def _rows(name="checks.md", head="## All fields") -> dict[str, str]:
    text = (DOCS / name).read_text(encoding="utf-8")
    part = text.split(head, 1)[1].split("\n## ", 1)[0]
    return {m.group(1): m.group(2) for m in re.finditer(r"^\| `([a-z_]+)` \| ([^|]+) \|", part, flags=re.M)}


@pytest.mark.parametrize(("name", "head", "words"), LANGS)
def test_elk_veld_staat_in_de_docs(name, head, words):
    rows = _rows(name, head)
    fields = set(CheckIn.model_fields)
    assert fields - set(rows) == set(), f"docs/checks.md (Alle velden) mist {sorted(fields - set(rows))}"
    assert set(rows) - fields == set(), f"docs/checks.md noemt velden die niet (meer) bestaan: {sorted(set(rows) - fields)}"


@pytest.mark.parametrize(("name", "head", "words"), LANGS)
def test_bij_welke_soort_klopt(name, head, words):
    """De kolom "Bij" noemt alleen echte soorten (of "alle", of "tcp met TLS")."""
    known = set(CHECK_TYPES) | words
    for field, bij in _rows(name, head).items():
        for kind in (k.strip() for k in bij.split(",")):
            assert kind in known, f"{field}: onbekende soort {kind!r}"


@pytest.mark.parametrize("name", ["checks.md", "checks.nl.md"])
def test_elke_soort_staat_in_de_type_regel(name):
    row = (DOCS / name).read_text(encoding="utf-8").split("| `type` |", 1)[1].split("\n", 1)[0]
    for kind in CHECK_TYPES:
        assert f"`{kind}`" in row, kind


@pytest.mark.parametrize("name", ["checks.md", "checks.nl.md"])
def test_elk_protocol_staat_in_per_protocol(name):
    """Ronde 18 nr. 10: elk protocol heeft een rij in "Per protocol"."""
    from app.schemas import PROTOCOL_TYPES
    part = (DOCS / name).read_text(encoding="utf-8").split("### Per protocol", 1)[1].split("\n## ", 1)[0]
    rows = set(re.findall(r"^\| `([a-z]+)` \|", part, flags=re.M))
    assert rows == set(PROTOCOL_TYPES)
