"""Data types for the knowledge graph.

The design choice that separates this from a compiled wiki: we do not
store one summary page per topic. Instead every decision, commitment, and
deadline is its own typed node, and entities (people, projects,
organizations) are typed nodes too. Nodes link to each other with
Obsidian-style [[backlinks]], so state can be traced across conversations
rather than flattened into a summary.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class Message:
    """One ingested item from a conversation source."""

    source: str          # "gmail", "fireflies", "granola", ...
    timestamp: str       # ISO date/time
    speaker: str         # who wrote/said it
    text: str
    project: Optional[str] = None  # hint if the source already knows it


# Entity node types.
PERSON = "People"
PROJECT = "Projects"
ORGANIZATION = "Organizations"
TOPIC = "Topics"

# Fact node types (each fact is its own file).
DECISION = "decision"
COMMITMENT = "commitment"
DEADLINE = "deadline"


@dataclass
class Entity:
    kind: str            # PERSON / PROJECT / ORGANIZATION / TOPIC
    name: str
    # Evidence lines accumulated across conversations. An entity file is
    # only created once there is enough evidence (see graph.py), which
    # keeps noise (spam senders, marketing) out of the graph.
    mentions: List[str] = field(default_factory=list)
    backlinks: set = field(default_factory=set)  # names this entity links to

    @property
    def slug(self) -> str:
        return slugify(self.name)


@dataclass
class Fact:
    kind: str            # DECISION / COMMITMENT / DEADLINE
    text: str
    timestamp: str
    source: str
    # Entity names this fact references (become [[backlinks]]).
    links: List[str] = field(default_factory=list)
    when: Optional[str] = None  # resolved date for deadlines

    @property
    def slug(self) -> str:
        return slugify(f"{self.kind}-{self.timestamp}-{self.text[:24]}")


def slugify(text: str) -> str:
    out = []
    for ch in text.lower():
        if ch.isalnum():
            out.append(ch)
        elif ch in " -_/":
            out.append("-")
    slug = "".join(out)
    while "--" in slug:
        slug = slug.replace("--", "-")
    return slug.strip("-")[:60] or "untitled"
