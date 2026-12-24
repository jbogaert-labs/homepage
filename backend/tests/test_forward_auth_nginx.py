"""Het stukje voor NPM (forwardauth.snippet) in een echte nginx: welke naam het dashboard te zien krijgt. NPM vraagt
Authentik bij elk verzoek of je aangemeld bent (auth_request) en zet daarna de headers. Hier speelt een kleine server de
outpost van Authentik (elke bezoeker is "mallory") en een echo-server het dashboard. De naam, de groepen en het geheim
moeten van Authentik en van NPM komen, wat de bezoeker zelf ook meestuurt en waar het stukje ook staat tegenover de
regels van Authentik. Zonder nginx (of zonder auth_request) overgeslagen."""

import contextlib
import http.client
import json
import socket
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from app.routers import forwardauth

from .test_nginx_cf import NGINX, _free_port


def _auth_request() -> bool:
    if NGINX is None:
        return False
    r = subprocess.run([NGINX, "-V"], capture_output=True, text=True)
    return "http_auth_request_module" in r.stdout + r.stderr


pytestmark = pytest.mark.skipif(not _auth_request(), reason="nginx met auth_request niet geïnstalleerd")

SECRET = "geheim-van-npm"
UID = "X-authentik-uid"
# Wie Authentik zegt dat je bent.
OUTPOST = {"X-authentik-username": "mallory", UID: "uid-van-mallory", "X-authentik-groups": "gebruikers"}
# De regels die het blok van Authentik voor nginx zelf al heeft.
AUTHENTIK = ("proxy_set_header X-authentik-username $authentik_username;\n"
             "proxy_set_header X-authentik-groups $authentik_groups;\n"
             "proxy_set_header X-authentik-uid $authentik_uid;\n")
PLAATS = {"boven de regels van Authentik": "{stukje}\n" + AUTHENTIK, "onder de regels van Authentik": AUTHENTIK + "{stukje}\n",
          "zonder de regels van Authentik": "{stukje}\n"}


class _Outpost(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        for name, value in OUTPOST.items():
            # Een test vraagt met deze header een gebruiker zonder groepen (het verzoek zelf komt hier ook langs).
            if not (name == "X-authentik-groups" and self.headers.get("X-Test-Geen-Groepen")):
                self.send_header(name, value)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, *args):
        pass


class _Echo(BaseHTTPRequestHandler):
    def do_GET(self):
        seen: dict[str, list[str]] = {}
        for name, value in self.headers.items():
            seen.setdefault(name.lower(), []).append(value)
        body = json.dumps(seen).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


@contextlib.contextmanager
def _npm(tmp: Path, in_location: str):
    """nginx zoals NPM met het blok van Authentik: location / met auth_request, en daarin in_location."""
    servers = [ThreadingHTTPServer(("127.0.0.1", 0), h) for h in (_Echo, _Outpost)]
    for s in servers:
        threading.Thread(target=s.serve_forever, daemon=True).start()
    echo, outpost = (s.server_address[1] for s in servers)
    port = _free_port()
    temp = "\n".join(f"    {d}_temp_path {tmp / d};" for d in ("client_body", "proxy", "fastcgi", "uwsgi", "scgi"))
    conf = tmp / "nginx.conf"
    conf.write_text(f"""daemon off;
error_log {tmp / "error.log"};
pid {tmp / "nginx.pid"};
events {{ worker_connections 64; }}
http {{
    access_log off;
{temp}
    server {{
        listen 127.0.0.1:{port};
        location / {{
            proxy_pass http://127.0.0.1:{echo};
            auth_request /outpost.goauthentik.io/auth/nginx;
            auth_request_set $authentik_username $upstream_http_x_authentik_username;
            auth_request_set $authentik_groups $upstream_http_x_authentik_groups;
            auth_request_set $authentik_uid $upstream_http_x_authentik_uid;
{in_location}
        }}
        location /outpost.goauthentik.io {{
            proxy_pass http://127.0.0.1:{outpost};
            proxy_pass_request_body off;
            proxy_set_header Content-Length "";
        }}
    }}
}}
""")
    test = subprocess.run([NGINX, "-t", "-p", str(tmp), "-c", str(conf)], capture_output=True, text=True)
    assert test.returncode == 0, test.stderr
    proc = subprocess.Popen([NGINX, "-p", str(tmp), "-c", str(conf)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(100):
            try:
                socket.create_connection(("127.0.0.1", port), timeout=0.2).close()
                break
            except OSError:
                assert proc.poll() is None, (tmp / "error.log").read_text()
                time.sleep(0.05)
        yield port
    finally:
        proc.terminate()
        proc.wait(10)
        for s in servers:
            s.shutdown()
            s.server_close()


def _dashboard_ziet(port: int, headers: dict) -> dict[str, list[str]]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        conn.request("GET", "/api/auth/forward", headers=headers)
        r = conn.getresponse()
        assert r.status == 200, r.status
        return json.loads(r.read())
    finally:
        conn.close()


@pytest.mark.parametrize("plaats", list(PLAATS))
@pytest.mark.parametrize("header", [forwardauth.DEFAULT_USER_HEADER, UID])
def test_naam_komt_van_authentik(tmp_path, header, plaats):
    """Ook met een eigen header (hier de vaste ID) en waar het stukje ook staat: het dashboard krijgt de naam die
    Authentik gaf. Wat de bezoeker zelf in die header, in de groepen of als geheim meestuurt, komt niet aan."""
    stukje = forwardauth.snippet(SECRET, header)
    with _npm(tmp_path, PLAATS[plaats].format(stukje=stukje)) as port:
        eerlijk = _dashboard_ziet(port, {})
        assert set(eerlijk[header.lower()]) == {OUTPOST[header]}
        assert eerlijk["x-homepage-forward-secret"] == [SECRET] and set(eerlijk["x-authentik-groups"]) == {"gebruikers"}
        vervalst = _dashboard_ziet(port, {header: "akadmin", "X-authentik-groups": "homepage-admins",
                                         "X-Homepage-Forward-Secret": "geraden"})
        assert set(vervalst[header.lower()]) == {OUTPOST[header]}
        assert vervalst["x-homepage-forward-secret"] == [SECRET]
        assert set(vervalst["x-authentik-groups"]) == {"gebruikers"}
        # Zit de gebruiker bij Authentik in geen enkele groep, dan komt er geen groep aan: ook de meegestuurde niet.
        geen = _dashboard_ziet(port, {"X-Test-Geen-Groepen": "1", "X-authentik-groups": "homepage-admins"})
        assert "x-authentik-groups" not in geen and set(geen[header.lower()]) == {OUTPOST[header]}
