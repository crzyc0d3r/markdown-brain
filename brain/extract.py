"""Extract typed entities and facts from raw messages.

A real system would use an LLM for extraction. To keep this runnable with
no model and no keys, extraction here is rule-based: capitalized
multi-word spans become candidate People/Organizations, explicit project
hints become Projects, and cue phrases ("decided", "will", "by <date>")
become Decision / Commitment / Deadline facts. The interface is the same
one an LLM extractor would implement, so you can swap it out.
"""

from __future__ import annotations

import re
from typing import List, Tuple

from .models import (
    COMMITMENT,
    DEADLINE,
    DECISION,
    ORGANIZATION,
    PERSON,
    PROJECT,
    Entity,
    Fact,
    Message,
)

# Very small heuristics; deliberately conservative.
_NAME_RE = re.compile(r"\b([A-Z][a-z]+(?: [A-Z][a-z]+)+)\b")
_ORG_HINT = re.compile(r"\b([A-Z][A-Za-z0-9]+ (?:Inc|LLC|Ltd|Corp|Labs|Ventures))\b")
_DATE_RE = re.compile(
    r"\b(?:by |on |before )?"
    r"((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{1,2}"
    r"|Q[1-4]|end of Q[1-4]|mid-?Q[1-4]|next week|EOD|tomorrow)\b",
    re.IGNORECASE,
)

_DECISION_CUES = ("decided", "we'll go with", "agreed to", "chose", "the decision")
_COMMIT_CUES = ("i will", "i'll", "we will", "we'll", "committed to", "promise", "on it")


def _find_names(text: str) -> List[str]:
    names = set(_NAME_RE.findall(text))
    return sorted(names)


def _find_orgs(text: str) -> List[str]:
    return sorted(set(_ORG_HINT.findall(text)))


def _find_date(text: str):
    m = _DATE_RE.search(text)
    return m.group(1) if m else None


def extract(message: Message) -> Tuple[List[Entity], List[Fact]]:
    entities: List[Entity] = []
    facts: List[Fact] = []
    text = message.text

    names = _find_names(text)
    orgs = _find_orgs(text)
    # The speaker is always a person entity.
    speaker_names = [message.speaker] if message.speaker else []
    person_names = sorted(set(names + speaker_names) - set(orgs))

    linked = list(person_names)
    for name in person_names:
        entities.append(Entity(kind=PERSON, name=name, mentions=[text]))
    for org in orgs:
        entities.append(Entity(kind=ORGANIZATION, name=org, mentions=[text]))
        linked.append(org)
    if message.project:
        entities.append(Entity(kind=PROJECT, name=message.project, mentions=[text]))
        linked.append(message.project)

    lower = text.lower()
    date = _find_date(text)

    if any(cue in lower for cue in _DECISION_CUES):
        facts.append(
            Fact(DECISION, text, message.timestamp, message.source, links=linked)
        )
    if any(cue in lower for cue in _COMMIT_CUES):
        facts.append(
            Fact(COMMITMENT, text, message.timestamp, message.source, links=linked)
        )
    if date:
        facts.append(
            Fact(DEADLINE, text, message.timestamp, message.source, links=linked, when=date)
        )

    return entities, facts
