import httpx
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


@pytest.mark.parametrize("name", ["a2a", "a2arest", "a2aold"])
def test_a2a_agents_answer(name):
    start, _ = AGENTS[name]
    agent = start(0)
    base = f"http://127.0.0.1:{agent.port}"
    old, rest = name == "a2aold", name == "a2arest"
    headers = {} if old else {"A2A-Version": "1.0"}
    try:
        card = httpx.get(f"{base}/.well-known/agent-card.json").json()
        assert card["skills"]
        if rest:
            assert httpx.get(f"{base}/a2a/tasks/none", headers=headers).status_code == 404
        else:
            method = "tasks/get" if old else "GetTask"
            reply = httpx.post(f"{base}/a2a", headers=headers, json={"jsonrpc": "2.0", "id": 1, "method": method, "params": {"id": "none"}})
            assert reply.json()["error"]["code"] == -32001
    finally:
        agent.stop()
