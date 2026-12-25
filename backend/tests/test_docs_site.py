"""De documentatiesite (mkdocs.yml + docs/): elke pagina in het Engels en het Nederlands, volgens de vaste regel
publieke release (14/12): docs/ met pagina.md + pagina.nl.md, mkdocs.yml in de root, geen eigen Pages-workflow."""
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


def _cfg() -> dict:
    # mkdocs.yml gebruikt geen !!python-tags: safe_load volstaat.
    return yaml.safe_load((ROOT / "mkdocs.yml").read_text())


def _nav(items=None) -> list[str]:
    """Alle pagina's in het menu, ook die in een sectie (Guides)."""
    out = []
    for item in _cfg()["nav"] if items is None else items:
        value = next(iter(item.values()))
        out += _nav(value) if isinstance(value, list) else [value]
    return out


def test_elke_pagina_in_beide_talen():
    assert _cfg()["docs_dir"] == "docs"
    pages = _nav()
    assert {"index.md", "install.md", "configuration.md", "updating.md", "security.md"} <= set(pages)
    for page in pages:
        en = ROOT / "docs" / page
        nl = en.with_name(en.stem + ".nl.md")
        assert en.is_file() and nl.is_file(), page


def test_vaste_instellingen():
    cfg = _cfg()
    feats = cfg["theme"]["features"]
    assert cfg["theme"]["name"] == "material"
    assert {"navigation.sections", "search.suggest", "content.code.copy"} <= set(feats)
    assert "navigation.instant" not in feats  # botst met de taalwissel
    i18n = next(p["i18n"] for p in cfg["plugins"] if isinstance(p, dict) and "i18n" in p)
    assert i18n["docs_structure"] == "suffix"
    assert [(lang["locale"], lang.get("default", False)) for lang in i18n["languages"]] == [("en", True), ("nl", False)]
    assert cfg["site_url"].endswith("/labbeacon/") and cfg["repo_url"].endswith("/labbeacon")
    # Bovenaan de README (startpagina jbogaert-labs, 14/12): logo, titel, zin, badges en dan de Documentation-link.
    kop = (ROOT / "README.md").read_text().split("## ", 1)[0]
    assert '<a href="https://docs.jbogaert.be/labbeacon/"><b>📖 Documentation</b></a>' in kop
    assert kop.index("📖 Documentation") < kop.index("screenshots/dashboard.png")


def test_pages_alleen_bij_een_release():
    """De docs gaan alleen naar Pages vanuit release.yml (bij een gepubliceerde release), nooit bij elke push."""
    for wf in (ROOT / ".github" / "workflows").glob("*.yml"):
        text = wf.read_text()
        if wf.name != "release.yml":
            assert "upload-pages-artifact" not in text and "deploy-pages" not in text, wf.name


def test_geen_eigen_adressen():
    for f in [ROOT / "docs" / p for p in _nav()] + [ROOT / "docs" / (Path(p).stem + ".nl.md") for p in _nav()]:
        text = f.read_text()
        assert "192.168." not in text and "10.0." not in text, f.name
