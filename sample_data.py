"""A small stream of synthetic conversations for the demo.

It deliberately includes a moved deadline (Q3 -> Q4) across two threads so
you can see the graph record both and surface the conflict, which a
summary-only wiki would flatten.
"""

from brain import Message


def sample_messages():
    return [
        Message(
            source="fireflies",
            timestamp="2026-04-01T10:00",
            speaker="Sarah Chen",
            text="On the Series B project, we decided to prioritize the "
            "enterprise tier. Sarah Chen will send the term sheet by Q3.",
            project="Series B",
        ),
        Message(
            source="gmail",
            timestamp="2026-04-03T14:20",
            speaker="Sarah Chen",
            text="Quick follow-up on Series B: I'll share the term sheet "
            "feedback with the team before end of Q3.",
            project="Series B",
        ),
        Message(
            source="granola",
            timestamp="2026-04-20T09:30",
            speaker="Raj Patel",
            text="Update: the Series B term sheet is now moved to mid-Q4. "
            "Raj Patel will coordinate with Acme Ventures.",
            project="Series B",
        ),
        Message(
            source="gmail",
            timestamp="2026-04-21T08:00",
            speaker="Marketing Blast",
            text="Buy now! Limited offer!",  # noise: never materializes
        ),
        Message(
            source="fireflies",
            timestamp="2026-04-25T11:00",
            speaker="Raj Patel",
            text="We agreed to close the Series B round with Acme Ventures. "
            "Sarah Chen committed to finalizing the deck by next week.",
            project="Series B",
        ),
    ]
