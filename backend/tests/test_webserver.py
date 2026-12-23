"""Scan van de webserver (23/12): de Host met poort, een back-up groter dan 6 MB, antwoorden zonder cache en een grens
op tekst die vóór de login in het geheugen komt. De nginx-proef draait de echte configuratie als nginx er is."""

import http.server
import re
import shutil
import socket
import subprocess
import threading
import urllib.error
import urllib.request
from pathlib import Path
from types import SimpleNamespace

import pytest

from app import nulbytes
from app.config import get_settings
from app.routers.ssh import own_origin

ROOT = Path(__file__).resolve().parents[2]
DEPLOY = ROOT / "deploy"


# --- API ---------------------------------------------------------------------------------------------

async def test_api_antwoorden_niet_bewaren(authed):
    for path in ("/api/auth/state", "/api/ssh/hosts", "/api/bestaat-niet"):
        assert (await authed.get(path)).headers["cache-control"] == "no-store", path
    # Wat een route zelf kiest, blijft: de indeling gaat met een ETag.
    assert (await authed.get("/api/layout")).headers["cache-control"] == "private, no-cache"


async def test_te_grote_tekst_wordt_geweigerd_voor_de_route(client, monkeypatch):
    monkeypatch.setattr(nulbytes, "MAX_TEXT", 1000)
    head = {"Content-Type": "application/json", "X-Requested-With": "homepage"}
    r = await client.post("/api/apis/herstel/upload", content=b"x" * 1001, headers=head)
    assert r.status_code == 413 and r.json()["detail"]
    # Een gewone upload (geen tekst) gaat er niet door, die telt de route zelf.
    r = await client.post("/api/apis/herstel/upload", content=b"x" * 1001,
                          headers={**head, "Content-Type": "application/octet-stream"})
    assert r.status_code == 401


async def test_herstel_mag_vraagt_een_login(authed, client):
    assert (await authed.post("/api/apis/herstel/mag")).json() == {"ok": True}
    client.cookies.clear()
    assert (await client.post("/api/apis/herstel/mag", headers={"X-Requested-With": "homepage"})).status_code == 401


@pytest.mark.parametrize(("origin", "host", "public", "ok"), [
    ("http://192.0.2.5:8080", "192.0.2.5:8080", "", True),
    ("https://dash.example.com", "dash.example.com", "", True),
    ("https://Dash.example.com", "dash.example.com", "", True),
    # Een andere app op hetzelfde adres, of een proxy die de poort niet doorgeeft.
    ("http://192.0.2.5:9000", "192.0.2.5:8080", "", False),
    ("https://dash.example.com:8443", "dash.example.com", "", False),
    ("https://dash.example.com:8443", "dash.example.com", "https://dash.example.com:8443/", True),
    ("http://dash.example.com:8443", "dash.example.com", "https://dash.example.com:8443", False),
    ("https://evil.example.net", "dash.example.com", "https://dash.example.com:8443", False),
    ("null", "dash.example.com", "", False),
    (None, "dash.example.com", "", False),
    ("null", "", "", False),
])
def test_origin_van_een_websocket(monkeypatch, origin, host, public, ok):
    monkeypatch.setattr(get_settings(), "public_url", public)
    headers = {k: v for k, v in (("origin", origin), ("host", host)) if v is not None}
    assert own_origin(SimpleNamespace(headers=headers)) is ok


# --- nginx -------------------------------------------------------------------------------------------

class _Api(http.server.BaseHTTPRequestHandler):
    """Een nep-API: geeft de Host terug en hoeveel er binnenkwam."""

    def do_GET(self):
        left = got = int(self.headers.get("Content-Length") or 0)
        while left:
            left -= len(self.rfile.read(min(left, 1 << 20)))
        body = f"{self.headers.get('Host')} {got}".encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    do_POST = do_GET

    def log_message(self, *_):
        pass


def _port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def nginx(tmp_path):
    exe = shutil.which("nginx")
    if not exe:
        pytest.skip("geen nginx op deze machine")
    api = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Api)
    threading.Thread(target=api.serve_forever, daemon=True).start()
    port = _port()
    for d in ("dist", "snippets", "tmp"):
        (tmp_path / d).mkdir()
    (tmp_path / "dist" / "index.html").write_text("app")
    text = {n: (DEPLOY / n).read_text(encoding="utf-8") for n in ("nginx.conf", "nginx-map.conf", "nginx-headers.conf")}
    site = text["nginx.conf"].replace("listen 80 ", f"listen 127.0.0.1:{port} ").replace("__NPM_IP__", "192.0.2.1")
    site = re.sub(r"\n\s*listen \[::\][^\n]*", "", site)
    site = site.replace("127.0.0.1:8000", f"127.0.0.1:{api.server_port}").replace("/var/log/nginx/", f"{tmp_path}/")
    site = site.replace("/opt/homepage/frontend/dist", f"{tmp_path}/dist")
    maps = text["nginx-map.conf"].replace("__NPM_IP_RE__", "192").replace("__LAN_DICHT__", "0").replace("__LAN_NETS__", "")
    (tmp_path / "site.conf").write_text(site)
    (tmp_path / "map.conf").write_text(maps)
    (tmp_path / "snippets" / "homepage-headers.conf").write_text(text["nginx-headers.conf"])
    (tmp_path / "snippets" / "homepage-tls.conf").write_text("")
    temp = "".join(f"{k}_temp_path {tmp_path}/tmp/{k};\n" for k in ("client_body", "proxy", "fastcgi", "uwsgi", "scgi"))
    conf = tmp_path / "nginx.conf"
    conf.write_text(f"daemon off; pid {tmp_path}/pid; error_log {tmp_path}/error.log; events {{}}\n"
                    f"http {{ access_log off; {temp} include {tmp_path}/map.conf; include {tmp_path}/site.conf; }}\n")
    args = [exe, "-e", str(tmp_path / "error.log"), "-p", str(tmp_path), "-c", str(conf)]
    test = subprocess.run([*args, "-t"], capture_output=True, text=True)
    assert test.returncode == 0, test.stderr
    proc = subprocess.Popen(args)
    try:
        for _ in range(100):
            with socket.socket() as s:
                if s.connect_ex(("127.0.0.1", port)) == 0:
                    break
            threading.Event().wait(0.05)
        yield port
    finally:
        proc.terminate()
        proc.wait(10)
        api.shutdown()


def _get(url: str, data: bytes | None = None) -> tuple[int, str]:
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=data), timeout=20) as r:
            return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()


def test_nginx_geeft_de_poort_door_en_laat_een_back_up_toe(nginx):
    base = f"http://127.0.0.1:{nginx}"
    assert _get(f"{base}/api/ping") == (200, f"127.0.0.1:{nginx} 0")
    big = b"x" * (7 * 1024 * 1024)
    assert _get(f"{base}/api/apis/herstel/upload", big) == (200, f"127.0.0.1:{nginx} {len(big)}")
    # Overal elders blijft de grens van 6 MB.
    assert _get(f"{base}/api/apis/herstel", big)[0] == 413
    assert _get(f"{base}/robots.txt")[0] == 404
    # Zonder Host-header (HTTP/1.0).
    with socket.create_connection(("127.0.0.1", nginx), timeout=10) as s:
        s.sendall(b"GET /api/ping HTTP/1.0\r\n\r\n")
        assert b"200 OK" in s.recv(4096)


def test_tls_alleen_met_een_sleutel_per_verbinding():
    conf = (DEPLOY / "nginx-tls.conf").read_text(encoding="utf-8")
    ciphers = re.search(r"^ssl_ciphers ([^;]+);", conf, re.M)[1].split(":")
    assert ciphers and all(c.startswith("ECDHE-") and ("GCM" in c or "CHACHA20" in c) for c in ciphers)
