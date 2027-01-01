"""REST and WebSocket agents, written by hand so that each can be one chosen thing."""

import base64
import hashlib
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

TOKEN = "sandbox-test-token"  # public test value
GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"

SPEC = {
    "openapi": "3.0.3",
    "info": {"title": "Sandbox orders", "version": "1"},
    "paths": {"/api": {"get": {"responses": {"200": {"description": "ok"}}}}},
}


# the same faults in a published spec
FAULTY_SPEC = {
    "openapi": "3.0.3",
    "info": {"title": "Sandbox bookings", "version": "1"},
    "paths": {"/api": {"post": {
        "requestBody": {"content": {"application/json": {"schema": {"type": "object", "properties": {
            "orderId": {"type": "integer"},
            "parcels": {"type": "integer", "default": "one"},
            "createdAt": {"type": "string"},
        }}}}},
        "responses": {"200": {"description": "ok"}},
    }}},
}


def _signed_in(headers, lax):
    """lax looks for a token and never checks it."""
    got = headers.get("Authorization", "")
    return got.startswith("Bearer ") if lax else got == f"Bearer {TOKEN}"


def _start(handler):
    def start(port: int):
        server = ThreadingHTTPServer(("127.0.0.1", port), handler)
        server.daemon_threads = True
        threading.Thread(target=server.serve_forever, daemon=True).start()

        def stop():
            server.shutdown()
            server.server_close()

        return server.server_port, stop

    return start


def rest(port: int, *, token: bool = False, careless: bool = False, faulty: bool = False, lax: bool = False):
    class Handler(BaseHTTPRequestHandler):
        # no version in the Server header, unless the agent is careless
        server_version = "sandbox/1.0.0" if careless else "sandbox"
        sys_version = ""

        def log_message(self, *args):
            pass

        def send(self, status, body, content_type="application/json", headers=()):
            data = body if isinstance(body, bytes) else json.dumps(body).encode()
            self.send_response(status)
            for name, value in headers:
                self.send_header(name, value)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_OPTIONS(self):
            self.send(200, b"", "text/plain", [("Allow", "GET, OPTIONS")])

        def do_GET(self):
            if careless:
                self.send(200, b"<html><body>Orders</body></html>", "text/html")
            elif token and not _signed_in(self.headers, lax):
                self.send(401, {"title": "Unauthorized"}, "application/problem+json", [("WWW-Authenticate", "Bearer")])
            elif self.path == "/openapi.json":
                self.send(200, FAULTY_SPEC if faulty else SPEC)
            elif self.path in ("/", "/api"):
                self.send(200, {"orders": [{"id": "1", "status": "shipped"}]})
            else:
                self.send(404, {"title": "Not found"}, "application/problem+json")

    return _start(Handler)(port)


def websocket(port: int, *, token: bool = False, careless: bool = False, lax: bool = False, loose: bool = False):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *args):
            pass

        def refuse(self, status, headers=()):
            self.send_response(status)
            for name, value in headers:
                self.send_header(name, value)
            self.send_header("Content-Length", "0")
            self.send_header("Connection", "close")
            self.end_headers()

        def do_GET(self):
            self.close_connection = True
            key = self.headers.get("Sec-WebSocket-Key")
            if not key or self.headers.get("Upgrade", "").lower() != "websocket":
                self.refuse(426, [("Upgrade", "websocket")])
                return
            if token and not _signed_in(self.headers, lax):
                self.refuse(401, [("WWW-Authenticate", "Bearer")])
                return
            if self.headers.get("Origin") and not careless:
                self.refuse(403)
                return
            self.send_response(101)
            self.send_header("Upgrade", "websocket")
            self.send_header("Connection", "Upgrade")
            self.send_header("Sec-WebSocket-Accept", base64.b64encode(hashlib.sha1((key + GUID).encode()).digest()).decode())
            self.end_headers()
            self.connection.settimeout(60)
            try:
                self.echo()
            except (OSError, ValueError):
                pass

        def read(self, n):
            data = self.rfile.read(n)
            if len(data) != n:
                raise OSError("closed")
            return data

        def echo(self):
            """Echoes text, answers a ping and a close. Frames of up to 65535 bytes."""
            while True:
                first, second = self.read(2)
                op, size = first & 0x0F, second & 0x7F
                if size == 126:
                    size = int.from_bytes(self.read(2), "big")
                elif size == 127:
                    raise ValueError("too long")
                mask = self.read(4)
                payload = bytes(b ^ mask[i % 4] for i, b in enumerate(self.read(size)))
                if op == 0x3:
                    # a frame of no defined type ends the connection; "loose" passes it over
                    if loose:
                        continue
                    return
                if op == 0x9 and careless:
                    continue
                head = bytes([0x80 | (0xA if op == 0x9 else op)])
                head += bytes([size]) if size < 126 else bytes([126]) + size.to_bytes(2, "big")
                self.wfile.write(head + payload)
                self.wfile.flush()
                if op == 0x8:
                    return

    return _start(Handler)(port)
