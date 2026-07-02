"""The knowledge graph: an Obsidian-compatible Markdown vault on disk.

Everything is stored as plain Markdown so nothing is locked into a
proprietary format. Layout under the vault root:

    People/         one file per person
    Projects/
    Organizations/
    Topics/
    Facts/          one file per decision / commitment / deadline
    Today.md        the entry point the query layer reads first

Key behaviours mirrored from the design:

* Entities are only *materialized* to disk once they clear an evidence
  threshold, so noise (one-off spam senders) never pollutes the graph.
* New signals attach to an existing entity node instead of creating a
  duplicate. A second "Sarah Chen" email extends her file; it never
  creates "Sarah Chen 2".
* Facts keep their timestamp, so a deadline that moved across two threads
  is recorded twice and the conflict is visible.
"""

from __future__ import annotations

import os
from collections import defaultdict
from typing import Dict, List

from .extract import extract
from .models import Entity, Fact, Message, slugify

ENTITY_DIRS = ("People", "Projects", "Organizations", "Topics")


class KnowledgeGraph:
    def __init__(self, vault_dir: str, evidence_threshold: int = 2):
        self.vault_dir = vault_dir
        self.evidence_threshold = evidence_threshold
        self.entities: Dict[str, Entity] = {}   # name -> Entity
        self.facts: List[Fact] = []
        self._recent: List[str] = []            # for Today.md

    # -- ingestion ---------------------------------------------------
    def ingest(self, messages: List[Message]) -> None:
        for msg in messages:
            ents, facts = extract(msg)
            for e in ents:
                self._merge_entity(e)
            for f in facts:
                self.facts.append(f)
                # wire fact links as backlinks on the entities
                for name in f.links:
                    if name in self.entities:
                        self.entities[name].backlinks.add(name)
            summary = f"{msg.timestamp} [{msg.source}] {msg.speaker}: {msg.text}"
            self._recent.append(summary)
        # cross-link entities that co-occur in the same fact
        for f in self.facts:
            present = [n for n in f.links if n in self.entities]
            for a in present:
                for b in present:
                    if a != b:
                        self.entities[a].backlinks.add(b)

    def _merge_entity(self, incoming: Entity) -> None:
        existing = self.entities.get(incoming.name)
        if existing is None:
            self.entities[incoming.name] = incoming
        else:
            # Attach new evidence to the existing node (no duplicate).
            existing.mentions.extend(incoming.mentions)

    # -- materialization ---------------------------------------------
    def materialized_entities(self) -> List[Entity]:
        """Entities with enough evidence to earn a file."""
        return [
            e for e in self.entities.values()
            if len(e.mentions) >= self.evidence_threshold
        ]

    def write_vault(self) -> None:
        os.makedirs(self.vault_dir, exist_ok=True)
        for d in ENTITY_DIRS + ("Facts",):
            os.makedirs(os.path.join(self.vault_dir, d), exist_ok=True)

        materialized = {e.name for e in self.materialized_entities()}
        for entity in self.materialized_entities():
            self._write_entity(entity, materialized)
        for fact in self.facts:
            self._write_fact(fact)
        self._write_today(materialized)

    def _write_entity(self, entity: Entity, materialized: set) -> None:
        path = os.path.join(self.vault_dir, entity.kind, f"{entity.slug}.md")
        related_facts = [f for f in self.facts if entity.name in f.links]
        lines = [f"# {entity.name}", "", f"Type: {entity.kind}", ""]
        links = sorted(b for b in entity.backlinks if b in materialized and b != entity.name)
        if links:
            lines.append("## Linked entities")
            lines += [f"- [[{name}]]" for name in links]
            lines.append("")
        if related_facts:
            lines.append("## Activity log")
            for f in sorted(related_facts, key=lambda x: x.timestamp):
                lines.append(f"- {f.timestamp} ({f.kind}) {f.text}")
            lines.append("")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines))

    def _write_fact(self, fact: Fact) -> None:
        path = os.path.join(self.vault_dir, "Facts", f"{fact.slug}.md")
        lines = [
            f"# {fact.kind.title()}",
            "",
            f"When recorded: {fact.timestamp}",
            f"Source: {fact.source}",
        ]
        if fact.when:
            lines.append(f"Due: {fact.when}")
        lines += ["", fact.text, "", "## References"]
        lines += [f"- [[{name}]]" for name in fact.links]
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines))

    def _write_today(self, materialized: set) -> None:
        lines = ["# Today", "", "## Recent signals"]
        lines += [f"- {s}" for s in self._recent[-20:]]
        lines += ["", "## Materialized entities"]
        lines += [f"- [[{name}]]" for name in sorted(materialized)]
        with open(os.path.join(self.vault_dir, "Today.md"), "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines))
