"""De Docker-bestanden: compose, Dockerfile, entrypoints en de installer van één regel."""
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]


def test_compose_diensten():
    c = yaml.safe_load((ROOT / "compose.yaml").read_text())
    assert set(c["services"]) == {"db", "api", "worker", "syslog", "web"}
    assert c["services"]["db"]["environment"]["TIMESCALEDB_TELEMETRY"] == "off"
    assert c["services"]["worker"]["command"] == "worker"
    # Sinds 0.11.0 een healthcheck op de hartslag van de worker (app/health/beat.py).
    assert c["services"]["worker"]["healthcheck"]["test"] == ["CMD", "python", "-m", "app.health.beat"]
    assert "ghcr.io/" in c["services"]["api"]["image"] and "ghcr.io/" in c["services"]["web"]["image"]
    # Geen standaardwachtwoord: zonder POSTGRES_PASSWORD start compose niet.
    assert ":?" in c["services"]["db"]["environment"]["POSTGRES_PASSWORD"]


def test_dockerfile_doelen_en_gebruiker():
    df = (ROOT / "Dockerfile").read_text()
    for stage in ("AS frontend", "AS app", "AS web"):
        assert stage in df
    assert "USER homepage" in df and "HOMEPAGE_BEHEERD_DOOR=docker" in df
    # Security review 20/12: no pip (and its vendored libraries) in the app image, Alpine fixes in the web image.
    assert "pip uninstall -y -q pip" in df and "ensurepip/_bundled" in df
    assert "apk upgrade --no-cache" in df.split("AS web", 1)[1]


def test_ci_scant_de_images():
    ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text()
    assert "trivy image" in ci and "--ignore-unfixed --exit-code 1" in ci and "sha256sum -c" in ci


def test_entrypoints():
    app = (ROOT / "deploy" / "docker" / "app-entrypoint.sh").read_text()
    assert "alembic upgrade head" in app and "app.monitoring.worker" in app and "app.syslog.server" in app
    web = (ROOT / "deploy" / "docker" / "web-entrypoint.sh").read_text()
    assert "api:8000" in web


def test_installer_een_regel():
    """Vaste regel (14/12): docs/install.sh en docs/install.ps1, op docs.jbogaert.be/<repo>/."""
    sh = (ROOT / "docs" / "install.sh").read_text()
    assert sh.startswith("#!/usr/bin/env bash") and "set -euo pipefail" in sh
    for need in ("get.docker.com", "/dev/tty", "NONINTERACTIVE", "compose version", "compose.yaml",
                 "HOMEPAGE_DIR:-/opt/homepage", "install -m 600", "compose pull", "compose up -d", "jbogaert-labs"):
        assert need in sh, need
    # Een bestaande .env nooit overschrijven: alleen bij een nieuwe installatie (geen .env) schrijft hij er een.
    assert 'as_root test -e "$dir/.env" || new_install=1' in sh and "Keeping the existing $dir/.env" in sh
    ps = (ROOT / "docs" / "install.ps1").read_text()
    for need in ("RandomNumberGenerator", "winget install -e --id Docker.DockerDesktop", "Test-Path $envFile",
                 "USERPROFILE", "compose.yaml", "docker compose pull", "Start-Process"):
        assert need in ps, need
    # De repository heet labbeacon, de map van een bestaande installatie blijft homepage.
    assert "HOMEPAGE_REPO:-jbogaert-labs/labbeacon" in sh and "'jbogaert-labs', 'labbeacon'" in ps
    assert "Join-Path $env:USERPROFILE 'homepage'" in ps
    env = (ROOT / "deploy" / "docker" / "env.example").read_text()
    assert "POSTGRES_PASSWORD=\n" in env
    # Alleen docs.jbogaert.be van het eigen domein, geen interne adressen.
    for text in (sh, ps):
        assert not re.search(r"192\.168\.|(?<![\d.])10\.\d+\.\d+\.\d+", text)
        assert set(re.findall(r"[a-z0-9.-]*jbogaert\.be", text)) <= {"docs.jbogaert.be"}


def test_vereisten_zelfde_waarden():
    """De tabel in README.md en docs/install(.nl).md gebruikt dezelfde waarden als de scripts."""
    sh = (ROOT / "docs" / "install.sh").read_text()
    ps = (ROOT / "docs" / "install.ps1").read_text()
    waarden = {k: int(re.search(rf"^{k}=(\d+)", sh, re.M).group(1))
               for k in ("MIN_RAM_MB", "REC_RAM_MB", "MIN_DISK_MB", "REC_DISK_MB")}
    # install.sh rekent sinds 0.10.0 in MB (df -m), install.ps1 en de tabellen in GB.
    assert waarden["MIN_DISK_MB"] % 1024 == 0 and waarden["REC_DISK_MB"] % 1024 == 0
    waarden["MIN_DISK_GB"], waarden["REC_DISK_GB"] = waarden["MIN_DISK_MB"] // 1024, waarden["REC_DISK_MB"] // 1024
    assert f"$MinRamMB = {waarden['MIN_RAM_MB']}; $RecRamMB = {waarden['REC_RAM_MB']}" in ps
    assert f"$MinDiskGB = {waarden['MIN_DISK_GB']}; $RecDiskGB = {waarden['REC_DISK_GB']}" in ps
    def mb(n: int) -> str:
        return f"{n // 1024} GB" if n % 1024 == 0 else f"{n} MB"
    # De eerste tabel (zonder optionele onderdelen) is wat de scripts controleren.
    ram = f"| {mb(waarden['MIN_RAM_MB'])} | {mb(waarden['REC_RAM_MB'])} |"
    schijf = f"| {waarden['MIN_DISK_GB']} GB | {waarden['REC_DISK_GB']} GB |"
    for f in ("README.md", "docs/install.md", "docs/install.nl.md"):
        text = (ROOT / f).read_text()
        eerste = text[text.index("| RAM |"):][:200]
        assert ram in eerste and schijf in eerste, f


@pytest.mark.skipif(not shutil.which("shellcheck"), reason="shellcheck niet geïnstalleerd")
def test_install_sh_shellcheck():
    r = subprocess.run(["shellcheck", "-S", "warning", str(ROOT / "docs" / "install.sh")],
                       capture_output=True, text=True, check=False)
    assert r.returncode == 0, r.stdout


def test_ghcr_workflow():
    """Elke push naar main: images :main en :sha-… naar GHCR. Versietags doet alleen release.yml (bij een release)."""
    wf = yaml.safe_load((ROOT / ".github" / "workflows" / "docker.yml").read_text())
    assert wf[True] == {"push": {"branches": ["main"]}, "workflow_dispatch": None}
    assert wf["permissions"]["packages"] == "write"
    stappen = wf["jobs"]["image"]["steps"]
    meta = next(s for s in stappen if s.get("uses", "").startswith("docker/metadata-action"))
    assert "semver" not in meta["with"]["tags"] and "latest" not in meta["with"]["tags"]
    push = next(s for s in stappen if s.get("uses", "").startswith("docker/build-push-action"))
    assert push["with"]["push"] is True


def test_web_zoekt_de_api_telkens_opnieuw_op(tmp_path):
    """Bug audit (suspicion confirmed by reading): nginx in the web container resolved "api" once at start; after a
    restart of only the api container it kept the old address (502). Now it resolves through Docker's DNS each time."""
    import shutil
    import subprocess

    from .test_nginx_cf import NGINX, render

    web = (ROOT / "deploy" / "docker" / "web-entrypoint.sh").read_text()
    prog = re.search(r"awk -v r=\S+ -v u=\S+ '\n(.*?)\n    '", web, re.S).group(1)
    conf = render(tmp_path, 18081, 18001)
    site = tmp_path / "homepage.conf"
    site.write_text(site.read_text().replace("127.0.0.1:18001", "api:18001"))
    out = subprocess.run(["awk", "-v", "r=127.0.0.11", "-v", "u=api:18001", prog, str(site)], capture_output=True,
                         text=True, check=True).stdout
    assert "proxy_pass http://api:18001" not in out and "resolver 127.0.0.11 valid=10s ipv6=off;" in out
    assert out.count("proxy_pass http://$homepage_api") == 6 and "set $homepage_api api:18001;" in out
    if NGINX and shutil.which(NGINX):
        site.write_text(out)
        r = subprocess.run([NGINX, "-t", "-p", str(tmp_path), "-c", str(conf)], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
