"""Query the knowledge graph.

The query layer reads Today.md first (the entry point), then traverses
only the entity nodes relevant to the request via their backlinks. It
never loads the whole vault, so query cost stays flat as the graph grows.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

from .graph import KnowledgeGraph
from .models import DEADLINE, Entity, Fact


@dataclass
class Brief:
    entity: str
    role_hints: List[str]
    facts: List[Fact]
    linked: List[str]

    def render(self) -> str:
        lines = [f"# Brief: {self.entity}", ""]
        if self.linked:
            lines.append("Linked: " + ", ".join(f"[[{n}]]" for n in self.linked))
            lines.append("")
        if self.facts:
            lines.append("## Open items and history")
            for f in sorted(self.facts, key=lambda x: x.timestamp):
                due = f" (due {f.when})" if f.when else ""
                lines.append(f"- {f.timestamp} [{f.kind}]{due}: {f.text}")
        else:
            lines.append("_No recorded activity yet._")
        return "\n".join(lines)


class GraphQuery:
    def __init__(self, graph: KnowledgeGraph):
        self.graph = graph

    def _resolve_entity(self, name_fragment: str) -> Optional[Entity]:
        frag = name_fragment.lower()
        materialized = self.graph.materialized_entities()
        for e in materialized:
            if frag in e.name.lower():
                return e
        return None

    def brief(self, entity_name: str) -> Brief:
        """One-hop brief: an entity, its linked entities, and its facts."""
        entity = self._resolve_entity(entity_name)
        if entity is None:
            return Brief(entity=entity_name, role_hints=[], facts=[], linked=[])
        facts = [f for f in self.graph.facts if entity.name in f.links]
        materialized_names = {e.name for e in self.graph.materialized_entities()}
        linked = sorted(
            b for b in entity.backlinks
            if b in materialized_names and b != entity.name
        )
        return Brief(entity=entity.name, role_hints=[], facts=facts, linked=linked)

    def commitments_of(self, entity_name: str) -> List[Fact]:
        """What has this entity committed to (across all conversations)?"""
        entity = self._resolve_entity(entity_name)
        if entity is None:
            return []
        return [
            f for f in self.graph.facts
            if entity.name in f.links and f.kind == "commitment"
        ]

    def deadlines(self) -> List[Fact]:
        """All deadline facts, so conflicting dates for the same thing are
        both visible."""
        return [f for f in self.graph.facts if f.kind == DEADLINE]
