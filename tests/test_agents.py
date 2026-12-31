import pytest

grpc = pytest.importorskip("grpc", reason="uv run --group agents pytest")
pytest.importorskip("grpc_tools")

from agents.servers import AGENTS  # noqa: E402


@pytest.mark.parametrize("name", list(AGENTS))
def test_agent_starts_and_stops(name):
    start, _ = AGENTS[name]
    agent = start(0)
    try:
        assert agent.port > 0
    finally:
        agent.stop()


def test_good_agent_echoes():
    messages, services = grpc.protos_and_services("agents/echo.proto")
    agent = AGENTS["good"][0](0)
    try:
        with grpc.insecure_channel(f"127.0.0.1:{agent.port}") as channel:
            reply = services.EchoAgentStub(channel).Echo(messages.EchoRequest(text="hello"), timeout=5)
        assert reply.text == "hello"
    finally:
        agent.stop()
