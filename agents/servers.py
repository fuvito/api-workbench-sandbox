"""One function per agent. Each listens on 127.0.0.1 only and returns what stops it."""

import socket
import threading
from collections.abc import Callable
from concurrent import futures
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import grpc
from grpc_reflection.v1alpha import reflection

from agents import a2a, behaviours, certs, mcp, shipping, web as endpoints

HOST = "127.0.0.1"
PROTO = "agents/echo.proto"


@dataclass
class Agent:
    port: int
    stop: Callable[[], None]
    ca_file: Path | None = None


def _echo_server(
    port: int, credentials: grpc.ServerCredentials | None, reflect: bool = True
) -> tuple[grpc.Server, int]:
    messages, services = grpc.protos_and_services(PROTO)

    class Echo(services.EchoAgentServicer):
        def Echo(self, request, context):
            return messages.EchoReply(text=request.text)

    server = grpc.server(futures.ThreadPoolExecutor(max_workers=4))
    services.add_EchoAgentServicer_to_server(Echo(), server)
    if reflect:
        service = messages.DESCRIPTOR.services_by_name["EchoAgent"].full_name
        reflection.enable_server_reflection((service, reflection.SERVICE_NAME), server)
    address = f"{HOST}:{port}"
    bound = server.add_secure_port(address, credentials) if credentials else server.add_insecure_port(address)
    server.start()
    return server, bound


def good(port: int) -> Agent:
    server, bound = _echo_server(port, None)
    return Agent(bound, lambda: server.stop(None).wait())


def noreflect(port: int) -> Agent:
    server, bound = _echo_server(port, None, reflect=False)
    return Agent(bound, lambda: server.stop(None).wait())


def _behaving(port: int, add, interceptors=()) -> Agent:
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=4), interceptors=interceptors)
    messages, _ = grpc.protos_and_services(PROTO)
    add(server, messages)
    bound = server.add_insecure_port(f"{HOST}:{port}")
    server.start()
    return Agent(bound, lambda: server.stop(None).wait())


def errors(port: int) -> Agent:
    return _behaving(port, lambda s, m: behaviours.add_echo(s, m, behaviours.status_from_text(m)))


def slow(port: int) -> Agent:
    return _behaving(port, lambda s, m: behaviours.add_echo(s, m, behaviours.slow(m)))


def auth(port: int) -> Agent:
    def echo(messages):
        return lambda request, context: messages.EchoReply(text=request.text)

    return _behaving(
        port, lambda s, m: behaviours.add_echo(s, m, echo(m)), interceptors=(behaviours.RequireToken(),)
    )


def wrongreply(port: int) -> Agent:
    return _behaving(
        port, lambda s, m: behaviours.add_echo(s, m, behaviours.wrong_reply, reply_as_bytes=True)
    )


def _tls(port: int, name: str, days: int) -> Agent:
    key, certificate, ca_file = certs.self_signed(name, days)
    server, bound = _echo_server(port, grpc.ssl_server_credentials([(key, certificate)]))
    return Agent(bound, lambda: server.stop(None).wait(), ca_file)


def tls(port: int) -> Agent:
    return _tls(port, "tls", 365)


def expiring(port: int) -> Agent:
    return _tls(port, "expiring", 5)


def web(port: int) -> Agent:
    """A plain web server where a gRPC agent was expected."""

    class NotFound(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_error(404)

        do_POST = do_GET

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer((HOST, port), NotFound)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    def stop() -> None:
        server.shutdown()
        server.server_close()

    return Agent(server.server_address[1], stop)


def silent(port: int) -> Agent:
    """Accepts connections and never answers."""
    listener = socket.create_server((HOST, port))
    held: list[socket.socket] = []

    def accept() -> None:
        while True:
            try:
                connection, _ = listener.accept()
            except OSError:
                return
            held.append(connection)
            # keep a bounded number open
            while len(held) > 32:
                held.pop(0).close()

    threading.Thread(target=accept, daemon=True).start()

    def stop() -> None:
        listener.close()
        for connection in held:
            connection.close()

    return Agent(listener.getsockname()[1], stop)


def _mcp(**faults):
    def start(port: int) -> Agent:
        return Agent(*mcp.serve(port, **faults))

    return start


def _a2a(**kind):
    def start(port: int) -> Agent:
        return Agent(*a2a.serve(port, **kind))

    return start


def _shipping(**kind):
    def start(port: int) -> Agent:
        return Agent(*shipping.serve(port, **kind))

    return start


def _rest(**kind):
    def start(port: int) -> Agent:
        return Agent(*endpoints.rest(port, **kind))

    return start


def _websocket(**kind):
    def start(port: int) -> Agent:
        return Agent(*endpoints.websocket(port, **kind))

    return start


AGENTS: dict[str, tuple[Callable[[int], Agent], int]] = {
    "good": (good, 50051),
    "tls": (tls, 50052),
    "expiring": (expiring, 50053),
    "web": (web, 50054),
    "silent": (silent, 50055),
    "noreflect": (noreflect, 50056),
    "errors": (errors, 50057),
    "slow": (slow, 50058),
    "auth": (auth, 50060),
    "wrongreply": (wrongreply, 50061),
    "shipping": (_shipping(), 50062),
    "shippingnext": (_shipping(forgets=True), 50063),
    "mcp": (_mcp(), 50070),
    "mcpold": (_mcp(old=True), 50071),
    "mcpauth": (_mcp(token=True), 50072),
    "mcpcareless": (_mcp(careless=True), 50073),
    "mcpclaims": (_mcp(claims=True), 50074),
    "mcpschema": (_mcp(schemas=True), 50075),
    "mcpcalls": (_mcp(calls=True), 50077),
    "mcplax": (_mcp(token=True, lax=True), 50076),
    "mcpsessions": (_mcp(old=True, sessions=True), 50078),
    "a2a": (_a2a(), 50080),
    "a2arest": (_a2a(rest=True), 50081),
    "a2aold": (_a2a(old=True), 50082),
    "a2aauth": (_a2a(token=True), 50083),
    "a2acareless": (_a2a(careless=True), 50084),
    "a2aelsewhere": (_a2a(elsewhere=True), 50085),
    "a2aclaims": (_a2a(claims=True), 50086),
    "a2aloose": (_a2a(loose=True), 50087),
    "a2agrpc": (_a2a(grpc=True), 50088),
    "rest": (_rest(), 50090),
    "restcareless": (_rest(careless=True), 50091),
    "restauth": (_rest(token=True), 50092),
    "restschema": (_rest(faulty=True), 50093),
    "restlax": (_rest(token=True, lax=True), 50094),
    "ws": (_websocket(), 50095),
    "wscareless": (_websocket(careless=True), 50096),
    "wsauth": (_websocket(token=True), 50097),
    "wslax": (_websocket(token=True, lax=True), 50098),
    "wsloose": (_websocket(loose=True), 50099),
}
