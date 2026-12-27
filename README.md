# NEXUS — The Living Society

NEXUS is a deterministic, persistent multi-agent society simulation designed for ordinary hardware, including Android through Termux. Citizens have traits, goals, episodic memories, relationships, reputation, and resources. Their interactions create social and economic events. This is a simulation, not consciousness.

## Current capabilities

- 100 citizens by default and reproducible seeded worlds.
- Work, needs, rest, social interactions, gifts, merchant trade, and disputes.
- Emergent social factions inferred from durable positive relationship networks.
- Symmetric relationship affinity, reputation, wellbeing, energy, wealth, and bounded memory.
- SQLite persistence, backward-compatible schema migration, and exact random-state restoration.
- Local dashboard with citizen metrics, event history, and manual tick advancement.
- Serialized concurrent dashboard updates and strict API input validation.
- Automated simulation, persistence, migration, and HTTP API tests.
- No third-party runtime dependencies; dashboard binds to localhost only.

## Install and run

```bash
pkg update
pkg install python git
git clone https://github.com/nyb01/Kwt.git
cd Kwt
python -m pip install -e .
nexus run --ticks 1 --agents 100 --db nexus.db --seed 42
nexus serve --db nexus.db
```

Open http://127.0.0.1:8765 on the same device. Stop the server with Ctrl+C.

## Commands

- `nexus run --ticks N --agents N --db PATH --seed N`
- `nexus status --db PATH`
- `nexus events --db PATH --limit N`
- `nexus factions --db PATH`
- `nexus serve --db PATH --host 127.0.0.1 --port 8765`

## API

- `GET /` — dashboard.
- `GET /api/state` — world summary, citizens, recent events, and inferred factions.
- `POST /api/tick` — advance 1–1000 ticks with JSON body `{"ticks":10}`.

The server refuses non-loopback bind addresses. Concurrent tick requests are serialized so two browser clients cannot overwrite each other's updates.

## Project maturity\n\nNEXUS is an early-stage research/simulation project. Faction discovery is an analysis of the current relationship graph, not a political institution or an autonomous governing system. Market supply, production chains, and language-model cognition are planned work, not implemented features.\n\n## Architecture

- `src/nexus/models.py` — citizen and event models.
- `src/nexus/world.py` — deterministic social and economic simulation rules.
- `src/nexus/factions.py` — read-only emergent community detection.
- `src/nexus/store.py` — SQLite persistence and schema migration.
- `src/nexus/server.py` — localhost-only HTTP API.
- `src/nexus/dashboard.html` — browser interface.
- `tests/` — simulation invariants, persistence, migration, and HTTP tests.

## Design principles

- Explicit rules before optional language-model cognition.
- Deterministic replay for debugging and reproducible experiments.
- Currency transfers are explicit; work is the current currency-creation rule.
- Existing saved worlds are migrated in place; the application does not intentionally discard them.
- Future cognition adapters must be optional, bounded, and incapable of blocking the simulation loop.

NEXUS citizens are autonomous rule-based simulation entities. They are not conscious and do not run one separate large language model each.
