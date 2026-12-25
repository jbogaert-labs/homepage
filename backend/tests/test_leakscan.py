"""The leak scan of the public repository (.github/leakscan.py, also a CI job): the repository itself is clean, real
addresses and secrets are caught, and the allow list stays narrow."""

import importlib.util
import re
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("leakscan", ROOT / ".github" / "leakscan.py")
leakscan = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(leakscan)

# Built from pieces, so this file itself does not trip the scan.
REAL_LAN = "192.168." + "113.5"
OWN_HOST = "home." + "jbogaert" + ".be"
OWN_REPO = "github.com/" + "Jonasz" + "1996/homepage"


@pytest.mark.skipif(not shutil.which("git") or not (ROOT / ".git").exists(), reason="no git checkout")
def test_repository_is_clean():
    hits = leakscan.scan()
    assert not hits, "\n".join(hits[:30])


def _scan_one(tmp_path, monkeypatch, name, text):
    monkeypatch.setattr(leakscan, "ROOT", tmp_path)
    (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
    (tmp_path / name).write_text(text)
    return leakscan.scan([name])


@pytest.mark.parametrize("text", [
    f"host = {REAL_LAN}\n", f"url: https://{OWN_HOST}/\n", f"see https://{OWN_REPO}\n",
    "token = ghp_" + "a" * 36 + "\n", "AKIA" + "ABCDEFGHIJKLMNOP\n",
    "-----BEGIN OPENSSH PRIVATE KEY-----\n" + "b3BlbnNzaC1rZXktdjEAAAAABG5vbmUAAAAEbm9uZQAAAAAAAAABAAAAMwAAAAtzc2gtZW" + "\n",
])
def test_catches_leaks(tmp_path, monkeypatch, text):
    assert _scan_one(tmp_path, monkeypatch, "app/x.py", text)
    # Test files are not exempt from real addresses, own names or secrets either.
    assert _scan_one(tmp_path, monkeypatch, "backend/tests/test_x.py", text)


def test_allows_examples(tmp_path, monkeypatch):
    ok = ("docs: https://docs.jbogaert.be/labbeacon/\nallow 192.168.0.0/16;\nhost 192.168.40.12\n"
          "placeholder='-----BEGIN OPENSSH PRIVATE KEY-----'\n")
    assert not _scan_one(tmp_path, monkeypatch, "app/x.py", ok)
    # Made-up test networks only pass in test files.
    assert not _scan_one(tmp_path, monkeypatch, "backend/tests/test_x.py", "host = 192.168.62.153\n")
    assert _scan_one(tmp_path, monkeypatch, "app/x.py", "host = 192.168.62.153\n")
    # A test line with a test address and a real one is still a hit.
    assert _scan_one(tmp_path, monkeypatch, "e2e/x.js", f"a = '192.168.62.1'; b = '{REAL_LAN}'\n")


def test_allow_list_is_narrow():
    """An empty line or a comment would pass everything; no pattern may pass a real address or an own name."""
    for r in leakscan.allow_patterns():
        re.compile(r)
        for hit in (f"x.py:1:host = {REAL_LAN}", f"x.md:1:https://{OWN_HOST}", f"x.md:1:https://{OWN_REPO}"):
            assert not re.search(r, hit), r
