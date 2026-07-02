"""Build a Markdown knowledge-graph vault from sample conversations and
run a few queries.

Usage:
    python demo.py [vault_dir]
"""

import sys

from brain import GraphQuery, KnowledgeGraph
from sample_data import sample_messages


def main():
    vault_dir = sys.argv[1] if len(sys.argv) > 1 else "vault"

    graph = KnowledgeGraph(vault_dir=vault_dir, evidence_threshold=2)
    graph.ingest(sample_messages())
    graph.write_vault()

    materialized = sorted(e.name for e in graph.materialized_entities())
    print(f"Vault written to: {vault_dir}/")
    print(f"Materialized entities: {materialized}")
    print("(Note: one-off noise senders never earn a node.)\n")

    q = GraphQuery(graph)

    print("=" * 60)
    print('Query: "Prep me for my meeting with Sarah Chen"')
    print("=" * 60)
    print(q.brief("Sarah").render())

    print("\n" + "=" * 60)
    print('Query: "What has Sarah committed to?"')
    print("=" * 60)
    for f in q.commitments_of("Sarah"):
        print(f"- {f.timestamp}: {f.text}")

    print("\n" + "=" * 60)
    print('Query: "Show all deadlines" (conflicts stay visible)')
    print("=" * 60)
    for f in q.deadlines():
        print(f"- recorded {f.timestamp}, due {f.when}: {f.text}")


if __name__ == "__main__":
    main()
