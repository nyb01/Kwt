# NEXUS — The Living Society

A deterministic, persistent multi-agent society simulation for ordinary hardware, including Android through Termux. Citizens have traits, goals, episodic memories, relationships, reputation, and resources. Their interactions produce social and economic events. This is a simulation, not consciousness.

## Current capabilities

- 100 citizens by default, with reproducible seeded worlds.
- Work, needs, rest, social interactions, gifts, merchant trade, and disputes.
- Symmetric relationship affinity that changes through interactions and slowly decays.
- Reputation, wellbeing, energy, wealth, and bounded episodic memory.
- SQLite persistence with schema migration and exact random-state restoration.
- Local web dashboard with citizen and event views.
- Automated tests and GitHub Actions; no third-party runtime dependencies.
- Dashboard binds to localhost only; it is not exposed to Wi-Fi or the internet.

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

Open http://127.0.0.1:8765 on the same phone. Stop the server with Ctrl+C.

## Commands

- `nexus run --ticks N --agents N --db PATH --seed N`
- `nexus status --db PATH`
- `nexus events --db PATH --limit N`
- `nexus serve --db PATH --host 127.0.0.1 --port 8765`

## Architecture

- `src/nexus/models.py` — citizen and event models.
- `src/nexus/world.py` — deterministic social and economic simulation rules.
- `src/nexus/store.py` — SQLite persistence and backward-compatible migrations.
- `src/nexus/server.py` — localhost-only HTTP API.
- `src/nexus/dashboard.html` — browser interface.
- `tests/` — reproducibility, invariants, and migration tests.

## Design principles

- Explicit rules before optional language-model cognition.
- Deterministic replay for debugging and reproducible experiments.
- Wealth transfers are explicit; work is the only current currency-creation rule.
- Persistent data is migrated in place; existing saved worlds are not intentionally discarded.
- Future cognition adapters must be optional, bounded, and incapable of blocking the simulation loop.

NEXUS agents are autonomous rule-based simulation entities. They are not conscious and do not run one separate large language model each.
