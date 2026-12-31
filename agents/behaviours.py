"""Echo agents that misbehave on purpose, one way each."""

import time

import grpc
from grpc_reflection.v1alpha import reflection

SERVICE = "sandbox.echo.v1.EchoAgent"

# Not a secret: the token the `auth` agent asks for, public in this repository.
TEST_TOKEN = "sandbox-test-token"

SLOW_SECONDS = 15


class RequireToken(grpc.ServerInterceptor):
    """Refuses every call, reflection included, without the test token."""

    def intercept_service(self, continuation, details):
        handler = continuation(details)
        if handler is None or ("authorization", f"Bearer {TEST_TOKEN}") in details.invocation_metadata:
            return handler

        def refuse(request, context):
            context.abort(grpc.StatusCode.UNAUTHENTICATED, "give authorization: Bearer <the test token>")

        if handler.response_streaming:
            return grpc.stream_stream_rpc_method_handler(refuse)
        return grpc.unary_unary_rpc_method_handler(refuse)


def add_echo(server: grpc.Server, messages, echo, reply_as_bytes: bool = False) -> None:
    """Serve Echo with the given function, described by reflection as echo.proto says."""
    serializer = (lambda data: data) if reply_as_bytes else messages.EchoReply.SerializeToString
    server.add_generic_rpc_handlers((
        grpc.method_handlers_generic_handler(SERVICE, {
            "Echo": grpc.unary_unary_rpc_method_handler(
                echo, request_deserializer=messages.EchoRequest.FromString, response_serializer=serializer
            ),
        }),
    ))
    reflection.enable_server_reflection((SERVICE, reflection.SERVICE_NAME), server)


def status_from_text(messages):
    """The request's text names the status to answer with, such as NOT_FOUND."""

    def echo(request, context):
        code = getattr(grpc.StatusCode, request.text, grpc.StatusCode.INTERNAL)
        if code is grpc.StatusCode.OK:
            return messages.EchoReply(text="ok")
        context.abort(code, f"asked to fail with {code.name}")

    return echo


def slow(messages):
    def echo(request, context):
        # bounded, and it stops waiting when the caller has gone
        deadline = time.monotonic() + SLOW_SECONDS
        while context.is_active() and time.monotonic() < deadline:
            time.sleep(0.1)
        return messages.EchoReply(text=request.text)

    return echo


def wrong_reply(request, context):
    """Bytes that are not the reply echo.proto describes."""
    if request.text == "broken":
        # field 1, a string, holding bytes that are not UTF-8
        return b"\x0a\x02\xff\xfe"
    # field 1 as a number, and a field 9 that does not exist
    return b"\x08\x05\x48\x01"
