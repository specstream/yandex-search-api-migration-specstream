"""A local stand-in for the Yandex route on api.specstream.ai, so the tests run offline and spend nothing.

It answers rawData with the XML documents in fixtures/, in the format Yandex defines: a title with <hlword> highlights and an
escaped ampersand, a doc with no passage and no modtime, and error 15 for a search with no results."""
from __future__ import annotations

import base64
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

FIXTURES = Path(__file__).resolve().parent / "fixtures"
FOUND = (FIXTURES / "found.xml").read_text(encoding="utf-8")
NONE = (FIXTURES / "none.xml").read_text(encoding="utf-8")


class Handler(BaseHTTPRequestHandler):
    seen: list[dict] = []

    def log_message(self, *args):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        auth = (self.headers.get("Authorization") or "").strip()
        Handler.seen.append({"path": self.path, "body": body, "auth": auth})
        if self.path != "/v2/web/search":
            return self.send(404, {"code": 5, "message": "Not Found", "details": []})
        if auth in ("", "Api-Key"):
            return self.send(401, {"code": 16, "message": "Missing API key.", "details": []})
        text = (body.get("query") or {}).get("queryText")
        if not text:
            return self.send(400, {"code": 3, "message": "Send the search terms as query.queryText.", "details": []})
        xml = NONE if text == "nothing at all" else FOUND
        return self.send(200, {"rawData": base64.b64encode(xml.encode()).decode()})

    def send(self, status, body):
        raw = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


def start() -> tuple[ThreadingHTTPServer, str]:
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_address[1]}"
