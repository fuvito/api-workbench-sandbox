"""A practice Order Agent that asks a Shipping Agent about a parcel and acts on the answer.

    AGENT_TOKEN="Bearer sandbox-test-token" python -m agents.order_agent http://127.0.0.1:50062 P-1001

It reads the weight as kilograms, which is its mistake and the point of it.
"""

import json
import os
import sys
import urllib.error
import urllib.request
import uuid

HEAVY_KG = 5


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: python -m agents.order_agent <shipping agent address> <parcel>", file=sys.stderr)
        return 2
    base, parcel = argv
    # no proxy: both agents are on this computer
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def ask(url, body=None):
        headers = {"A2A-Version": "1.0", "Content-Type": "application/json", "Authorization": os.environ.get("AGENT_TOKEN", "")}
        data = None if body is None else json.dumps(body).encode()
        with opener.open(urllib.request.Request(url, data, headers), timeout=10) as response:
            return json.load(response)

    try:
        card = ask(f"{base}/.well-known/agent-card.json")
        print(f"Found: {card['name']}")
        if not any(skill["id"] == "track-parcel" for skill in card["skills"]):
            print("It does not offer to track parcels. Stopping.")
            return 1
        interface = next((i for i in card["supportedInterfaces"] if i["protocolBinding"] == "JSONRPC" and i["protocolVersion"] == "1.0"), None)
        if interface is None:
            print("It offers no A2A 1.0 over JSON-RPC, which is all this caller speaks. Stopping.")
            return 1
        print(f"Asking: track {parcel}")
        message = {"messageId": str(uuid.uuid4()), "role": "ROLE_USER", "parts": [{"text": f"track {parcel}"}]}
        got = ask(interface["url"], {"jsonrpc": "2.0", "id": 1, "method": "SendMessage", "params": {"message": message}})
        if "message" not in got.get("result", {}):
            print("The shipping agent could not say. Stopping.")
            return 1
        found = json.loads(got["result"]["message"]["parts"][0]["text"])
        charge = "heavy-parcel surcharge" if found["weight"] > HEAVY_KG else "no surcharge"
        print(f"Parcel {found['parcelId']}: {found['status']} at {found['timestamp']}")
        print(f"Weight {found['weight']} kg: {charge}")
    except (urllib.error.URLError, OSError, ValueError, KeyError) as problem:
        print(f"The exchange failed: {problem}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
