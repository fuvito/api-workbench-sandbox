import pytest
import yaml

from app.specs import SPECS_DIR

TARGETS = {"/agent-ready": "ready.yaml", "/agent-poor": "poor.yaml"}


@pytest.mark.parametrize("prefix", TARGETS)
async def test_health(client, prefix):
    r = await client.get(f"{prefix}/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


@pytest.mark.parametrize("prefix,file", TARGETS.items())
async def test_spec_served_and_server_url_adjusted(client, prefix, file):
    r = await client.get(f"{prefix}/openapi.yaml")
    assert r.status_code == 200
    spec = yaml.safe_load(r.text)
    assert spec["openapi"].startswith("3.")
    assert spec["servers"][0]["url"] == f"http://testserver{prefix}"
    source = yaml.safe_load((SPECS_DIR / "agent-readiness" / file).read_text(encoding="utf-8"))
    source["servers"][0]["url"] = spec["servers"][0]["url"]
    assert spec == source


@pytest.mark.parametrize("prefix", TARGETS)
async def test_no_operation_state_or_reset(client, prefix):
    assert (await client.post(f"{prefix}/__admin/reset")).status_code == 404
    assert (await client.get(f"{prefix}/tickets")).status_code == 404
