"""About & updates: a failed release check shows a plain sentence, the raw error goes along as detail."""

import httpx

from app.routers.overupdates import _reden


def test_certificaatfout_wordt_gewone_zin():
    e = httpx.ConnectError("[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed (_ssl.c:1035)")
    assert "certificaat" in _reden(e)
    assert "_ssl.c" not in _reden(e)


def test_andere_fouten():
    req = httpx.Request("GET", "https://api.example.com/repos/x/y/releases")
    assert "niet op tijd" in _reden(httpx.ReadTimeout("t", request=req))
    assert "niet bereikbaar" in _reden(httpx.ConnectError("Name or service not known"))
    r429 = httpx.Response(429, request=req)
    assert "te veel" in _reden(httpx.HTTPStatusError("x", request=req, response=r429))
    r404 = httpx.Response(404, request=req)
    assert "niet gevonden" in _reden(httpx.HTTPStatusError("x", request=req, response=r404))
    assert "niet te lezen" in _reden(ValueError("bad json"))
