"""Security review 20/12 (ZAP active scan): a NUL character in the input made PostgreSQL fail with a 500. A text or
JSON column cannot hold it ("invalid byte sequence for encoding UTF8: 0x00", and in JSON "unsupported Unicode escape
sequence"). No field of the dashboard needs it, so a request with NUL in the path, the query string or a text body
gets a 422 before it reaches a route.

Binary uploads (files over SFTP, a background image, a backup to restore) are not checked: they never go into a text
column. Push monitors and webhooks are left out: they strip NUL themselves (routers/push.py, routers/hooks.py)."""

import json
import re
from urllib.parse import unquote_to_bytes

from .i18n import tr

MESSAGE = "Ongeldig teken in de invoer (NUL)"
# A text body is read into memory before the route (and its login check) runs, so it has a limit of its own: the one of
# nginx for everything but a backup upload.
MAX_TEXT = 6 * 1024 * 1024
TOO_LARGE = "Te groot (meer dan 6 MB)"
# Only bodies that become text: JSON, a form, plain text. File uploads (chunks without a type, octet-stream,
# multipart, images) are binary and never go into a text column.
TEXT = ("application/json", "application/x-www-form-urlencoded", "text/")
# Push monitors and webhooks clean NUL out themselves: a heartbeat or alert from a script with odd output must still
# count, not bounce with a 422.
OWN_CLEANUP = ("/api/push/", "/api/hooks/")
# \u0000 as a JSON escape, not preceded by an escaped backslash ("\\u0000" is the text \u0000, which is fine).
ESCAPED_NUL = re.compile(rb"(?<!\\)(?:\\\\)*\\u0000", re.I)


def has_nul(data: bytes | bytearray) -> bool:
    return b"\x00" in data or ESCAPED_NUL.search(data) is not None


class NulMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] not in ("http", "websocket") or scope.get("path", "").startswith(OWN_CLEANUP):
            return await self.app(scope, receive, send)
        raw_path = scope.get("raw_path") or scope.get("path", "").encode("utf-8", "surrogateescape")
        if b"\x00" in unquote_to_bytes(raw_path) or b"\x00" in unquote_to_bytes(scope.get("query_string") or b""):
            return await self._refuse(scope, receive, send)
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        ctype = next((v.decode("latin-1").lower() for k, v in scope.get("headers") or () if k == b"content-type"), "")
        if scope.get("method") in ("GET", "HEAD", "OPTIONS", "DELETE") or not ctype.startswith(TEXT):
            return await self.app(scope, receive, send)
        # Read the body, check it and hand the same messages on. Text bodies here are small (JSON, a form, a webhook).
        messages = []
        body = bytearray()
        while True:
            msg = await receive()
            messages.append(msg)
            if msg["type"] != "http.request":
                break
            body += msg.get("body", b"")
            if len(body) > MAX_TEXT:
                return await self._answer(send, 413, TOO_LARGE)
            if not msg.get("more_body"):
                break
        if has_nul(body):
            return await self._answer(send, 422, MESSAGE)
        replay = iter(messages)

        async def again():
            try:
                return next(replay)
            except StopIteration:
                return await receive()

        return await self.app(scope, again, send)

    async def _refuse(self, scope, receive, send):
        if scope["type"] == "websocket":
            await receive()  # websocket.connect
            await send({"type": "websocket.close", "code": 4400})
            return
        await self._answer(send, 422, MESSAGE)

    @staticmethod
    async def _answer(send, code: int, message: str):
        body = json.dumps({"detail": tr(message)}).encode()
        await send({"type": "http.response.start", "status": code,
                    "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode())]})
        await send({"type": "http.response.body", "body": body})
