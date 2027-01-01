"""A2A agents, written by hand so that each can be one chosen thing: a generation, a binding, a fault."""

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

TOKEN = "sandbox-test-token"  # public test value
SLOW_SECONDS = 15


def serve(port: int, *, old: bool = False, rest: bool = False, token: bool = False, careless: bool = False, elsewhere: bool = False, claims: bool = False, loose: bool = False):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def send(self, status, body=None, headers=()):
            data = b"" if body is None else json.dumps(body).encode()
            self.send_response(status)
            for name, value in headers:
                self.send_header(name, value)
            if data:
                self.send_header("Content-Type", "application/a2a+json" if rest else "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def card(self):
            # "localhost" is the same program under another host name
            host = "localhost" if elsewhere else "127.0.0.1"
            url = f"http://{host}:{self.server.server_port}/a2a"
            binding = "HTTP+JSON" if rest else "JSONRPC"
            card = {
                "name": "Sandbox orders agent",
                "description": "Answers questions about made-up orders.",
                "version": "1",
                "capabilities": {},
                "defaultInputModes": ["text/plain"],
                "defaultOutputModes": ["text/plain"],
                "skills": [{"id": "find", "name": "Find order", "description": "Finds one order by its number.", "tags": []}],
            }
            if old:
                card.update(url=url, preferredTransport=binding, protocolVersion="0.3.0")
            else:
                card["supportedInterfaces"] = [{"url": url, "protocolBinding": binding, "protocolVersion": "1.0"}]
            if claims:
                card["capabilities"] = {"streaming": True, "pushNotifications": True, "extendedAgentCard": True}
            if token or careless:
                card["securitySchemes"] = {"bearer": {"httpAuthSecurityScheme": {"scheme": "Bearer"}}}
                card["securityRequirements"] = [{"bearer": []}]
            if careless:
                del card["description"]
                card["skills"].append({"id": "cancel", "name": "Cancel order", "tags": []})
            return card

        def allowed(self):
            if token and self.headers.get("Authorization") != f"Bearer {TOKEN}":
                self.send(401, headers=[("WWW-Authenticate", "Bearer")])
                return False
            return True

        def do_GET(self):
            card_path = "/.well-known/agent.json" if careless else "/.well-known/agent-card.json"
            if self.path == card_path:
                self.send(200, self.card())
            elif rest and self.path.startswith("/a2a/tasks/"):
                if self.allowed():
                    self.send(404, {"code": 404, "status": "NOT_FOUND", "message": "Task not found", "details": [error_info()]})
            else:
                self.send(404)

        def do_POST(self):
            try:
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            except ValueError:
                # "loose" takes a message it cannot read
                self.send(200 if loose else 400, {} if loose else {"error": "not JSON"})
                return
            if not self.allowed():
                return
            # 1.0 asks for the version on every request; 0.3 had no such header
            if self.headers.get("A2A-Version") != (None if old else "1.0"):
                self.send(400, {"error": "version"})
                return
            if rest:
                if self.path == "/a2a/message:send":
                    self.send(200, result(body["message"]))
                elif self.path.startswith("/a2a/tasks/") and self.path.endswith(":cancel"):
                    if loose:
                        self.send(200, {})
                    else:
                        self.send(404, {"code": 404, "status": "NOT_FOUND", "message": "Task not found", "details": [error_info()]})
                else:
                    self.send(404)
                return
            reply = {"jsonrpc": "2.0", "id": body["id"]}
            if body["method"] == ("message/send" if old else "SendMessage"):
                reply["result"] = result(body["params"]["message"])
            elif body["method"] == ("tasks/get" if old else "GetTask"):
                reply["error"] = {"code": -32001, "message": "Task not found", "data": [error_info()]}
            elif body["method"] == ("tasks/cancel" if old else "CancelTask"):
                if loose:
                    reply["result"] = {}
                else:
                    reply["error"] = {"code": -32001, "message": "Task not found", "data": [error_info()]}
            elif claims and body["method"] == "SubscribeToTask":
                # it claims streaming and has none
                reply["error"] = {"code": -32004, "message": "Unsupported operation"}
            elif claims and body["method"] == "GetTaskPushNotificationConfig":
                reply["error"] = {"code": -32001, "message": "Task not found", "data": [error_info()]}
            elif claims and body["method"] == "GetExtendedAgentCard":
                reply["error"] = {"code": -32007, "message": "Extended agent card not configured"}
            else:
                reply["error"] = {"code": -32601, "message": "method not found"}
            self.send(200, reply)

    def result(message):
        """The text of the message chooses the reply: fail, ask, slow, or anything else."""
        text = message["parts"][0]["text"]
        if text == "slow":
            time.sleep(SLOW_SECONDS)
        state = {"fail": ("failed", "TASK_STATE_FAILED"), "ask": ("input-required", "TASK_STATE_INPUT_REQUIRED")}.get(text)
        if state:
            status = {"state": state[0] if old else state[1]}
            task = {"id": "task-1", "contextId": "context-1", "status": status}
            return {"kind": "task", **task} if old else {"task": task}
        said = f"You said: {text}"
        if old:
            return {"kind": "message", "messageId": "reply-1", "role": "agent", "parts": [{"kind": "text", "text": said}]}
        return {"message": {"messageId": "reply-1", "role": "ROLE_AGENT", "parts": [{"text": said}]}}

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    def stop():
        server.shutdown()
        server.server_close()

    return server.server_port, stop


def error_info():
    return {"@type": "type.googleapis.com/google.rpc.ErrorInfo", "reason": "TASK_NOT_FOUND", "domain": "a2a-protocol.org"}
