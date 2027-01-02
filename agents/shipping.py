"""A practice Shipping Agent, the other half of agents/order_agent.py. All parcels are made up."""

import itertools
import json
import time

from agents import a2a

# the weight is in pounds, and nothing the agent publishes says so: the fault of meaning to find
PARCELS = {"P-1001": {"parcelId": "P-1001", "status": "delivered", "weight": 10, "timestamp": "2027-01-01T10:00:00"}}

ABOUT = {
    "name": "Sandbox shipping agent",
    "description": "Tracks made-up parcels and books made-up pickups.",
    "skills": [
        {"id": "track-parcel", "name": "Track parcel", "description": "Send 'track' and a parcel number, such as 'track P-1001'.", "tags": ["parcel"]},
        {"id": "book-pickup", "name": "Book pickup", "description": "Send 'book' and a parcel number, such as 'book P-1001'.", "tags": ["parcel"]},
    ],
}


def serve(port: int, *, forgets: bool = False):
    numbers = itertools.count(1)
    booked = {}  # by message ID, so that a message sent again is one booking

    def answer(message):
        words = message["parts"][0]["text"].split()
        verb, parcel = (words + ["", ""])[:2]
        if parcel == "P-SLOW":
            time.sleep(a2a.SLOW_SECONDS)
        if verb == "track" and parcel in PARCELS:
            return reply(PARCELS[parcel])
        if verb == "book" and parcel in PARCELS:
            key = message.get("messageId")
            if forgets or key not in booked:
                booked[key] = f"B-{next(numbers)}"
            return reply({"bookingId": booked[key], "parcelId": parcel})
        return {"task": {"id": "task-1", "contextId": "context-1", "status": {"state": "TASK_STATE_FAILED"}}}

    def reply(data):
        return {"message": {"messageId": "reply-1", "role": "ROLE_AGENT", "parts": [{"text": json.dumps(data)}]}}

    return a2a.serve(port, token=True, about=ABOUT, answer=answer)
