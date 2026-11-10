"""Local-only HTTP interface using Python's standard library (no web framework)."""

import base64
import json
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from qr_core import EncodingLog, QRInputError, generate_qr
from qr_image import png_bytes

WEB_ROOT = Path(__file__).resolve().parent / "web"
STATIC_FILES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
}


class QRHandler(BaseHTTPRequestHandler):
    """Serve fixed assets and transient generation results; never persist user input."""

    def log_message(self, format, *args):
        # Avoid retaining URLs, input or client identifiers in access logs.
        pass

    def setup(self):
        super().setup()
        self.connection.settimeout(10)

    def respond(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, status: int, value: dict) -> None:
        self.respond(status, json.dumps(value, ensure_ascii=True).encode(), "application/json")

    def valid_host(self) -> bool:
        port = self.server.server_port
        return self.headers.get("Host") in (f"127.0.0.1:{port}", f"localhost:{port}")

    def do_GET(self):
        if not self.valid_host():
            self.send_json(403, {"error": "Use the localhost address printed by the app."})
            return
        if self.path not in STATIC_FILES:
            self.send_json(404, {"error": "Not found."})
            return
        name, content_type = STATIC_FILES[self.path]
        self.respond(200, (WEB_ROOT / name).read_bytes(), content_type)

    def do_POST(self):
        origin = self.headers.get("Origin")
        if not self.valid_host() or (origin and origin != f"http://{self.headers.get('Host')}"):
            self.send_json(403, {"error": "Requests must come from this local application."})
            return
        if self.path != "/api/generate":
            self.send_json(404, {"error": "Not found."})
            return
        if self.headers.get_content_type() != "application/json":
            self.send_json(415, {"error": "Expected application/json."})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if not 0 < length <= 4096:
            self.send_json(413, {"error": "Request must contain 1-4096 bytes."})
            return
        try:
            payload = json.loads(self.rfile.read(length))
        except (ValueError, UnicodeDecodeError):
            self.send_json(400, {"error": "Invalid JSON request."})
            return
        if not isinstance(payload, dict) or not isinstance(payload.get("text"), str):
            self.send_json(400, {"error": "Provide a text string."})
            return
        log = EncodingLog()
        try:
            result = generate_qr(payload["text"], log)
        except QRInputError as exc:
            self.send_json(422, {"error": str(exc), "log": log.text()})
            return
        self.send_json(200, {
            "png": base64.b64encode(png_bytes(result.matrix)).decode("ascii"),
            "log": log.text(),
            "byte_count": len(payload["text"].encode("iso-8859-1")),
            "matrix": result.matrix.tolist(),
        })


def serve(port: int = 8765, open_browser: bool = False) -> None:
    if not 1 <= port <= 65535:
        raise OSError("Port must be between 1 and 65535.")
    with HTTPServer(("127.0.0.1", port), QRHandler) as server:
        print(f"QR 1.0: http://127.0.0.1:{port}", flush=True)
        print("Open that address in your browser. Stop with Ctrl+C.", flush=True)
        print("Inputs stay in memory; save/download only when you choose.", flush=True)
        if open_browser:
            webbrowser.open(f"http://127.0.0.1:{port}")
        server.serve_forever()
