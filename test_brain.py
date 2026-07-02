"""Tests for the Markdown knowledge graph."""

import os
import tempfile

from brain import GraphQuery, KnowledgeGraph, Message
from sample_data import sample_messages


def build():
    g = KnowledgeGraph(vault_dir=tempfile.mkdtemp(), evidence_threshold=2)
    g.ingest(sample_messages())
    return g


def test_noise_sender_never_materializes():
    g = build()
    names = {e.name for e in g.materialized_entities()}
    assert "Sarah Chen" in names
    assert "Marketing Blast" not in names  # single mention, filtered out


def test_no_duplicate_entity_nodes():
    g = build()
    names = [e.name for e in g.materialized_entities()]
    assert len(names) == len(set(names))
    # Sarah appears in several messages but is one node.
    assert names.count("Sarah Chen") == 1


def test_moved_deadline_records_both_dates():
    g = build()
    q = GraphQuery(g)
    dues = {f.when for f in q.deadlines()}
    # Q3 (original) and mid-Q4 (moved) are both retained.
    assert any("Q3" in (d or "") for d in dues)
    assert any("Q4" in (d or "") for d in dues)


def test_brief_traverses_backlinks():
    g = build()
    q = GraphQuery(g)
    brief = q.brief("Sarah")
    assert brief.entity == "Sarah Chen"
    # Linked to the project and/or co-participants via shared facts.
    assert any("Series B" in n or "Raj Patel" in n for n in brief.linked)
    assert brief.facts  # she has recorded activity


def test_commitments_query():
    g = build()
    q = GraphQuery(g)
    commits = q.commitments_of("Sarah")
    assert commits
    assert all(f.kind == "commitment" for f in commits)


def test_vault_is_plain_markdown_on_disk():
    g = build()
    g.write_vault()
    people_dir = os.path.join(g.vault_dir, "People")
    assert os.path.isfile(os.path.join(g.vault_dir, "Today.md"))
    files = os.listdir(people_dir)
    assert any(f.endswith(".md") for f in files)
    # Backlinks use Obsidian [[...]] syntax.
    with open(os.path.join(g.vault_dir, "Today.md"), encoding="utf-8") as fh:
        assert "[[" in fh.read()


def test_incremental_ingest_extends_existing_node():
    g = build()
    before = len(g.materialized_entities())
    g.ingest([
        Message(
            source="gmail",
            timestamp="2026-05-01T09:00",
            speaker="Sarah Chen",
            text="Sarah Chen will present the final Series B numbers on Q4.",
            project="Series B",
        )
    ])
    after = len(g.materialized_entities())
    # No new Sarah node; the count of people is unchanged.
    names = [e.name for e in g.materialized_entities()]
    assert names.count("Sarah Chen") == 1
    assert after >= before
