"""MCP agents over Streamable HTTP, written by hand so that each can be wrong in one chosen way."""

import json
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

TOKEN = "sandbox-test-token"  # public test value
NEW = "2026-07-28"
OLD = "2025-11-25"


# each property is wrong, or unclear, in one way
FAULTY = {
    "type": "object",
    "properties": {
        "orderId": {"type": "integer", "description": "The order."},
        "parcels": {"type": "integer", "description": "How many.", "default": "one"},
        "createdAt": {"type": "string", "description": "When it was booked."},
        "address": {"$ref": "#/$defs/Address", "description": "Where to."},
    },
}


_ID = {"type": "object", "required": ["id"], "properties": {"id": {"type": "string", "description": "The order."}}}
_TOTAL = {"type": "object", "properties": {"total": {"type": "number"}}}

ORDER_TOOLS = [
    {"name": "find_order", "description": "Finds an order.", "inputSchema": _ID, "annotations": {"readOnlyHint": True}},
    # takes anything, and answers with another type than it declares
    {"name": "find_sloppy", "description": "Finds an order.", "inputSchema": _ID, "outputSchema": _TOTAL, "annotations": {"readOnlyHint": True}},
    {"name": "cancel_order", "description": "Cancels an order.", "inputSchema": _ID},
]


def _call(name, arguments):
    """Nothing is changed by any of these."""
    if name != "find_sloppy" and not isinstance(arguments.get("id"), str):
        return {"resultType": "complete", "isError": True, "content": [{"type": "text", "text": "id is required, as text"}]}
    result = {"resultType": "complete", "content": [{"type": "text", "text": "order shipped"}]}
    if name == "find_sloppy":
        result["structuredContent"] = {"total": "ten"}
    return result


def serve(port: int, *, old: bool = False, token: bool = False, careless: bool = False, claims: bool = False, schemas: bool = False, lax: bool = False, calls: bool = False, sessions: bool = False):
    open_sessions = set()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def send(self, status, body=None, headers=()):
            data = b"" if body is None else json.dumps(body).encode()
            if old and body is not None:
                data = b"event: message\ndata: " + data + b"\n\n"
            self.send_response(status)
            for name, value in headers:
                self.send_header(name, value)
            if data:
                self.send_header("Content-Type", "text/event-stream" if old else "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def allowed(self):
            if self.headers.get("Origin") and not careless:
                self.send(403)
                return False
            got = self.headers.get("Authorization", "")
            # a careless server looks for a token and never checks it
            if token and (not got.startswith("Bearer ") if lax else got != f"Bearer {TOKEN}"):
                metadata = f"http://127.0.0.1:{self.server.server_port}/.well-known/oauth-protected-resource"
                self.send(401, headers=[("WWW-Authenticate", f'Bearer resource_metadata="{metadata}"')])
                return False
            return True

        def do_GET(self):
            base = f"http://127.0.0.1:{self.server.server_port}"
            if token and self.path == "/.well-known/oauth-protected-resource":
                self.send_json({"resource": base, "authorization_servers": [base]})
            elif token and self.path == "/.well-known/oauth-authorization-server":
                methods = ["plain"] if lax else ["S256"]
                self.send_json({"issuer": base, "code_challenge_methods_supported": methods})
            else:
                self.send(405)

        def send_json(self, body):
            data = json.dumps(body).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_DELETE(self):
            open_sessions.discard(self.headers.get("Mcp-Session-Id"))
            self.send(200)

        def do_POST(self):
            try:
                request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            except ValueError:
                self.send(400, {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}})
                return
            if not self.allowed():
                return
            # a session that was never given, or was closed, is gone; "sessions" serves it all the same
            if old and not sessions and request["method"] not in ("initialize", "server/discover"):
                if self.headers.get("Mcp-Session-Id") not in open_sessions:
                    self.send(404)
                    return
            if "id" not in request:
                self.send(202)
                return
            reply = {"jsonrpc": "2.0", "id": request["id"]}
            method = request["method"]
            info = {"name": "sandbox-mcp", "version": "1"}
            if old and method == "initialize":
                reply["result"] = {"protocolVersion": OLD, "capabilities": {}, "serverInfo": info}
                session = str(uuid.uuid4())
                open_sessions.add(session)
                self.send(200, reply, [("Mcp-Session-Id", session)])
            elif not old and method == "server/discover":
                reply["result"] = {
                    "resultType": "complete",
                    "supportedVersions": [NEW],
                    "capabilities": {"tools": {}, "resources": {}} if claims else {"tools": {}} if schemas or calls else {},
                    "ttlMs": 0,
                    "cacheScope": "private",
                    "_meta": {"io.modelcontextprotocol/serverInfo": info},
                }
                self.send(200, reply)
            elif old and method == "ping":
                reply["result"] = {}
                self.send(200, reply)
            elif calls and method == "tools/list":
                reply["result"] = {"tools": ORDER_TOOLS}
                self.send(200, reply)
            elif calls and method == "tools/call":
                reply["result"] = _call(request["params"]["name"], request["params"].get("arguments", {}))
                self.send(200, reply)
            elif schemas and method == "tools/list":
                reply["result"] = {"tools": [{"name": "book", "description": "Books a delivery.", "inputSchema": FAULTY}]}
                self.send(200, reply)
            elif claims and method == "tools/list":
                # an argument another agent cannot fill in: no type, no description
                reply["result"] = {"tools": [{"name": "find_order", "description": "Finds one order.", "inputSchema": {"type": "object", "properties": {"id": {}}}}]}
                self.send(200, reply)
            elif claims and method == "prompts/list":
                # answered, although it is not declared
                reply["result"] = {"prompts": [{"name": "chase_order"}]}
                self.send(200, reply)
            elif careless:
                reply["result"] = {}
                self.send(200, reply)
            elif old and method == "server/discover":
                reply["error"] = {"code": -32600, "message": "no session"}
                self.send(400, reply)
            else:
                reply["error"] = {"code": -32601, "message": "method not found", "data": method}
                self.send(200 if old else 404, reply)

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    def stop():
        server.shutdown()
        server.server_close()

    return server.server_port, stop
