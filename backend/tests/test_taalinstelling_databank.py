"""Een verse Debian-container zonder goede taalinstelling: LANG=C (PostgreSQL maakt zijn cluster dan in SQL_ASCII, en
weigert JSON met een letter als é) of een LANG die niet bestaat (dan maakt het pakket helemaal geen cluster).

Met een eigen cluster in SQL_ASCII, waar de programma's van de server staan (initdb), en de echte stukken uit deploy/.
"""

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from .test_install_lan import DEPLOY, _functie
from .test_install_vangnet import _bash, _fake
from .test_terugzetten import _functie as _terugzetten

ROOT = hasattr(os, "geteuid") and os.geteuid() == 0


def _server_bin() -> Path | None:
    dirs = sorted(Path("/usr/lib/postgresql").glob("*/bin"), key=lambda p: -int(p.parent.name))
    return next((d for d in dirs if (d / "initdb").exists() and (d / "pg_dump").exists()), None)


BIN = _server_bin()


@pytest.fixture
def ascii_cluster(tmp_path_factory):
    """Een cluster zoals op een Debian-container met LANG=C. Geeft de omgeving voor psql, createdb, ..."""
    if BIN is None:
        pytest.skip("geen PostgreSQL-server op deze machine")
    d = tmp_path_factory.mktemp("pg")
    # initdb weigert root: dan als postgres (en die moet bij de map kunnen).
    als = ["runuser", "-u", "postgres", "--"] if ROOT else []
    if ROOT:
        for p in (d, d.parent, d.parent.parent):
            p.chmod(0o755)
        shutil.chown(d, "postgres")
    subprocess.run([*als, BIN / "initdb", "-D", d / "data", "-U", "postgres", "-A", "trust", "-E", "SQL_ASCII",
                    "--locale=C"], check=True, capture_output=True, cwd="/")
    subprocess.run([*als, BIN / "pg_ctl", "-D", d / "data", "-l", d / "log", "-w", "-o",
                    f"-c listen_addresses='' -k {d}", "start"], check=True, capture_output=True, cwd="/")
    fake = _fake(tmp_path_factory.mktemp("bin"),
                 runuser='#!/bin/sh\nshift 2\n[ "$1" = -- ] && shift\nexec "$@"\n')
    env = {**os.environ, "PATH": f"{fake}:{BIN}:{os.environ['PATH']}", "PGHOST": str(d), "PGUSER": "postgres"}
    for k in ("PGPORT", "PGPASSWORD", "PGDATABASE"):
        env.pop(k, None)
    try:
        subprocess.run(["createuser", "homepage"], env=env, check=True)
        yield env
    finally:
        subprocess.run([*als, BIN / "pg_ctl", "-D", d / "data", "-m", "immediate", "stop"], capture_output=True,
                       cwd="/")


def _sql(env: dict, db: str, sql: str) -> str:
    return subprocess.run(["psql", "-XAtq", "-v", "ON_ERROR_STOP=1", "-d", db, "-c", sql], env=env, check=True,
                          capture_output=True, text=True).stdout.strip()


# Zo stuurt de app JSON naar PostgreSQL (json.dumps): é als \u00e9.
JSON = json.dumps({"naam": "Café ⚠"})
ENCODING = "SELECT pg_encoding_to_char(encoding) FROM pg_database WHERE datname = current_database()"


def test_install_maakt_de_database_in_utf8(ascii_cluster):
    env = ascii_cluster
    r = _bash("set -euo pipefail\n" + _functie("db_maken") + "\ndb_maken", env)
    assert r.returncode == 0, r.stderr
    assert _sql(env, "homepage", ENCODING) == "UTF8"
    assert _sql(env, "homepage", f"SELECT '{JSON}'::jsonb ->> 'naam'") == "Café ⚠"
    # Waarom: in een database met de taalinstelling van dit cluster mislukt dat.
    with pytest.raises(subprocess.CalledProcessError):
        _sql(env, "postgres", f"SELECT '{JSON}'::jsonb")


def test_terugzetten_en_test_van_de_back_up_ook_in_utf8(ascii_cluster, tmp_path):
    env = ascii_cluster
    r = _bash("set -euo pipefail\n" + _functie("db_maken") + "\ndb_maken", env)
    assert r.returncode == 0, r.stderr
    _sql(env, "homepage", f"""CREATE TABLE alembic_version (version_num text); INSERT INTO alembic_version VALUES ('1');
        CREATE TABLE users (id int, prefs jsonb); INSERT INTO users VALUES (1, '{JSON}');""")
    bk = tmp_path / "bk"
    bk.mkdir()
    dump = bk / "homepage-2026-12-01.dump"
    subprocess.run(["pg_dump", "-Fc", "-f", str(dump), "homepage"], env=env, check=True)
    # Een LANG die niet bestaat: psql is op Debian een perl-script, en perl waarschuwt dan bij elke opdracht.
    wrap = _fake(tmp_path / "wrap", psql=f'#!/bin/sh\nperl -e 1\nexec "{BIN}/psql" "$@"\n')
    env.pop("LC_ALL", None)
    t = subprocess.run(["sh", str(DEPLOY / "homepage-backuptest.sh")], capture_output=True, text=True, timeout=60,
                       env={**env, "PATH": f"{wrap}:{env['PATH']}", "LANG": "xx_YY.UTF-8",
                            "BACKUP_DIR": str(bk), "PGDATABASE": "homepage", "BACKUPTEST_MAX_PCT": "100",
                            "HERSTELFOUTEN": str(DEPLOY / "herstelfouten.sh"), "DUMPINFO": str(DEPLOY / "dumpinfo.sh")})
    assert "ok=1" in (bk / "backuptest").read_text(), (bk / "backuptest").read_text() + t.stderr
    regels = (bk / "backuptest").read_text().splitlines()
    assert "tabellen=alembic_version:1,users:1" in regels, regels
    assert not [x for x in regels if x.startswith("perl:")], regels
    # homepage-terugzetten: dezelfde stap, na het weggooien van de database van nu.
    (bk / "x.versie").write_text("")
    script = "\n".join(["set -euo pipefail", *map(_terugzetten, ("pg", "q", "qp", "nieuwe_db_opties", "afbreken",
                                                                 "db_terugzetten")),
                        'DB=homepage EIGENAAR=homepage TS="" SAFE=x', f'DUMP="{dump}" LOG="{tmp_path}/log"',
                        f'HERSTELFOUTEN="{DEPLOY}/herstelfouten.sh"', "db_terugzetten"])
    r = _bash(script, env)
    assert r.returncode == 0, r.stdout + r.stderr
    assert _sql(env, "homepage", ENCODING) == "UTF8"
    assert _sql(env, "homepage", "SELECT prefs ->> 'naam' FROM users") == "Café ⚠"


@pytest.mark.parametrize("er_is_er_een", [True, False])
def test_install_maakt_zelf_een_cluster_als_het_pakket_dat_niet_kon(tmp_path, er_is_er_een):
    fake = _fake(tmp_path / "bin", pg_lsclusters=f"#!/bin/sh\n{'echo 17 main 5432 online' if er_is_er_een else ''}\n",
                 pg_createcluster=f'#!/bin/sh\necho "$LC_ALL $*" >> "{tmp_path}/gemaakt"\n')
    r = _bash("set -euo pipefail\nPG_VER=17\n" + _functie("pg_cluster") + "\npg_cluster",
              {**os.environ, "PATH": f"{fake}:{os.environ['PATH']}"})
    assert r.returncode == 0, r.stderr
    made = tmp_path / "gemaakt"
    if er_is_er_een:
        assert not made.exists()
    else:
        assert made.read_text() == "C.UTF-8 --locale=C.UTF-8 -e UTF8 --start 17 main\n"
    # Na apt, en voor er iets met PostgreSQL gebeurt.
    text = (DEPLOY / "install.sh").read_text()
    assert text.index("apt-get install -y -q postgresql ") < text.index("\npg_cluster\n") \
        < text.index("timescaledb-tune --quiet") < text.index("systemctl enable --now postgresql")
