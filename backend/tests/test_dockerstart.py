"""Security review 20/12 (HP-10): the Docker API trusts X-Forwarded-For only from its own compose network, prints the
setup code only while no account exists, and the setup code changes once it has been used."""

import pytest

from app import dockerstart
from app.config import get_settings

from .conftest import PASSWORD, SETUP_TOKEN

ROUTE = """Iface\tDestination\tGateway \tFlags\tRefCnt\tUse\tMetric\tMask\t\tMTU\tWindow\tIRTT
eth0\t00000000\t010012AC\t0003\t0\t0\t0\t00000000\t0\t0\t0
eth0\t000012AC\t00000000\t0001\t0\t0\t0\t0000FFFF\t0\t0\t0
eth1\t0014A8C0\t00000000\t0001\t0\t0\t0\t00FFFFFF\t0\t0\t0
eth1\t0000000A\t0114A8C0\t0003\t0\t0\t0\t000000FF\t0\t0\t0
lo\t0000007F\t00000000\t0001\t0\t0\t0\t000000FF\t0\t0\t0
"""


def test_alleen_rechtstreekse_netwerken():
    assert dockerstart.networks(ROUTE) == ["172.18.0.0/16", "192.168.20.0/24"]
    assert dockerstart.networks("kop\n") == []


def test_netten_en_terugval(tmp_path, monkeypatch, capsys):
    f = tmp_path / "route"
    f.write_text(ROUTE)
    monkeypatch.setattr(dockerstart, "ROUTE", f)
    assert dockerstart.main(["netten"]) == 0
    assert capsys.readouterr().out.strip() == "172.18.0.0/16,192.168.20.0/24"
    monkeypatch.setattr(dockerstart, "ROUTE", tmp_path / "weg")
    dockerstart.main(["netten"])
    assert capsys.readouterr().out.strip() == "127.0.0.1"


def test_entrypoint_vertrouwt_niet_iedereen():
    from pathlib import Path

    sh = (Path(__file__).resolve().parents[2] / "deploy" / "docker" / "app-entrypoint.sh").read_text()
    assert "--forwarded-allow-ips '*'" not in sh and "app.viaweb:app --no-proxy-headers" in sh
    assert "app.dockerstart setupcode" in sh and 'cat "$CONF/setup-token"' not in sh


async def test_setup_code_na_gebruik_vervangen(client, monkeypatch, capsys):
    calls = []

    async def count():
        calls.append(1)
        return 0
    monkeypatch.setattr(dockerstart, "_accounts", count)
    monkeypatch.setattr(dockerstart.asyncio, "run", lambda coro: (coro.close(), 0)[1])
    dockerstart.main(["setupcode"])
    assert SETUP_TOKEN in capsys.readouterr().out
    monkeypatch.setattr(dockerstart.asyncio, "run", lambda coro: (coro.close(), 1)[1])
    dockerstart.main(["setupcode"])
    assert capsys.readouterr().out == ""

    r = await client.post("/api/auth/setup", json={"token": SETUP_TOKEN, "username": "alex", "password": PASSWORD})
    assert r.status_code == 200, r.text
    new = get_settings().setup_token_file.read_text().strip()
    assert new and new != SETUP_TOKEN


def test_vervangen_als_alleen_het_bestand_van_ons_is(tmp_path, monkeypatch):
    """Debian: /etc/homepage is read-only for the API, except this one file."""
    from app import security

    f = tmp_path / "setup-token"
    f.write_text("oud" * 30 + "\n")
    monkeypatch.setattr(get_settings(), "setup_token_file", f)

    def refuse(*a, **kw):
        raise PermissionError(13, "read-only")
    monkeypatch.setattr(security.os, "open", refuse)
    code = security.rotate_setup_token()
    assert code and f.read_text() == code + "\n"
    assert security.check_setup_token(code) and not security.check_setup_token("oud" * 30)


def test_debian_geeft_de_api_alleen_dat_bestand():
    from pathlib import Path

    root = Path(__file__).resolve().parents[2] / "deploy"
    unit = (root / "homepage-api.service").read_text()
    assert "ReadWritePaths=-/etc/homepage/setup-token\n" in unit and "ReadOnlyPaths=/opt/homepage /etc/homepage\n" in unit
    assert 'chown homepage:homepage "$CONF_DIR/setup-token"' in (root / "install.sh").read_text()


def test_vervangen_zonder_schrijfrecht(tmp_path, monkeypatch):
    from app import security

    ro = tmp_path / "ro"
    ro.mkdir()
    (ro / "setup-token").write_text("oud\n")
    # Map en bestand alleen-lezen: sinds de code op Debian ook het bestand zelf overschrijft (de map is daar niet van
    # de dienst), telt alleen een bestand zonder schrijfrecht als "niet te vervangen".
    (ro / "setup-token").chmod(0o400)
    ro.chmod(0o500)
    monkeypatch.setattr(get_settings(), "setup_token_file", ro / "setup-token")
    try:
        import os
        if os.geteuid() == 0:
            pytest.skip("root mag overal schrijven")
        assert security.rotate_setup_token() is None
        assert (ro / "setup-token").read_text() == "oud\n"
    finally:
        ro.chmod(0o700)
