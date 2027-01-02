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


@pytest.mark.parametrize("name, same", [("shipping", True), ("shippingnext", False)])
def test_shipping_agent_books_a_repeated_message_once(name, same):
    agent = AGENTS[name][0](0)
    headers = {"A2A-Version": "1.0", "Authorization": "Bearer sandbox-test-token"}
    message = {"messageId": "m1", "role": "ROLE_USER", "parts": [{"text": "book P-1001"}]}
    body = {"jsonrpc": "2.0", "id": 1, "method": "SendMessage", "params": {"message": message}}
    url = f"http://127.0.0.1:{agent.port}/a2a"
    try:
        first, second = (httpx.post(url, headers=headers, json=body).json()["result"] for _ in range(2))
        assert (first == second) is same
        assert httpx.post(url, headers={"A2A-Version": "1.0"}, json=body).status_code == 401
    finally:
        agent.stop()


def test_order_agent_reads_pounds_as_kilograms(capsys, monkeypatch):
    from agents import order_agent

    agent = AGENTS["shipping"][0](0)
    monkeypatch.setenv("AGENT_TOKEN", "Bearer sandbox-test-token")
    try:
        assert order_agent.main([f"http://127.0.0.1:{agent.port}", "P-1001"]) == 0
    finally:
        agent.stop()
    assert "Weight 10 kg: heavy-parcel surcharge" in capsys.readouterr().out
