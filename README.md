# markdown-brain

A 100% local "second brain" that turns your conversations into a
**knowledge graph of typed entities** stored as plain Markdown. Unlike a
compiled wiki (one summary page per topic), every decision, commitment,
and deadline becomes its own node linked to the people, projects, and
organizations involved, so you can trace *state across conversations*
rather than reading a flattened summary.

## Why a graph, not a wiki

A wiki is great for stable concepts: compile a page once, keep it current.
But work context changes constantly. A wiki page for "Project X" tells you
what was discussed; it cannot tell you that a deadline agreed in one
thread was quietly moved in another while the team still assumed the
original date. Tracking that needs typed nodes and links, not summaries.

This project is an original, minimal implementation of that idea. It is
inspired by the open-source **Rowboat** local-first agent
(https://github.com/rowboatlabs/rowboat) and stores everything in an
**Obsidian-compatible** Markdown vault (https://obsidian.md), so nothing
is locked into a proprietary format.

## What it does

1. **Ingest** messages from conversation sources (email, meeting
   transcripts, etc.).
2. **Extract** typed entities (People / Projects / Organizations / Topics)
   and facts (Decision / Commitment / Deadline). Extraction is rule-based
   here so it runs with no model or API key; the interface is the one an
   LLM extractor would implement, so you can swap it in.
3. **Build the vault**: one Markdown file per materialized entity and per
   fact, cross-linked with Obsidian `[[backlinks]]`, plus a `Today.md`
   entry point. Entities only get a file once they clear an evidence
   threshold, keeping noise (spam, marketing) out of the graph. New
   signals extend an existing node instead of creating a duplicate.
4. **Query**: read `Today.md` first, then traverse only the relevant
   entity nodes via their backlinks. Query cost stays flat as the graph
   grows.

The bundled sample data includes a deadline that moves from Q3 to Q4
across two threads, so you can see the graph record *both* dates and keep
the conflict visible.

## Code map

| File | Responsibility |
|------|----------------|
| `brain/models.py` | Core types: `Message`, `Entity` (typed node with mentions + backlinks), `Fact` (decision/commitment/deadline), and slugify. |
| `brain/extract.py` | Rule-based extraction of entities and facts from a message (swap for an LLM extractor). |
| `brain/graph.py` | `KnowledgeGraph`: ingest, merge-into-existing-node, evidence-threshold materialization, and writing the Obsidian-compatible Markdown vault + `Today.md`. |
| `brain/query.py` | `GraphQuery`: entity briefs (one-hop backlink traversal), "what did X commit to", and all-deadlines (conflicts preserved). |
| `brain/__init__.py` | Public exports. |
| `sample_data.py` | Synthetic conversation stream, including a moved deadline and a noise sender. |
| `demo.py` | Builds the vault and runs example queries. |
| `test_brain.py` | Pytest suite: noise filtering, no duplicate nodes, moved-deadline retention, backlink traversal, incremental ingest, on-disk Markdown format. |

## Architecture / data flow

```mermaid
flowchart TD
    M[Messages<br/>email, transcripts, chat] --> EX[Extract<br/>entities + facts]
    EX --> ENT[Entities<br/>People/Projects/Orgs/Topics]
    EX --> FCT[Facts<br/>Decision/Commitment/Deadline]
    ENT --> MG{Evidence >= threshold?}
    MG -->|yes| MAT[Materialize node<br/>merge into existing]
    MG -->|no| DROP[Held as noise]
    FCT --> LINK[Link facts to entities<br/>as backlinks]
    MAT --> VAULT[(Markdown vault<br/>Obsidian-compatible)]
    LINK --> VAULT
    VAULT --> TODAY[Today.md entry point]
    Q[Query] --> TODAY
    TODAY --> TRAV[Traverse relevant nodes<br/>via backlinks]
    TRAV --> BRIEF[Brief / commitments / deadlines]
```

## Run it

```bash
pip install -r requirements.txt   # only needed for the tests

python demo.py                    # builds ./vault and runs sample queries
python demo.py my_vault           # write to a different directory
pytest -q                         # run the test suite
```

Open the generated `vault/` in Obsidian to browse the graph, or read the
`.md` files in any editor.

## Notes

- Everything is local: no data leaves your machine, and no API keys are
  required for the demo.
- To use a local LLM for better extraction, run Ollama and replace
  `brain/extract.extract` with an LLM-backed implementation of the same
  signature. If you wire in a hosted model, pass its key via an
  environment variable and never hard-code secrets.
