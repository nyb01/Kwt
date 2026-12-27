# NEXUS — The Living Society

A deterministic, persistent society simulation designed for ordinary hardware, including Android through Termux.

NEXUS models agents with individual traits, needs, goals, relationships, resources, memories, and a shared evolving world. v0.1 uses transparent rules and seeded randomness. It does not claim consciousness or human-like understanding.

## v0.1

- 100 agents by default, with reproducible runs.
- Individual traits, energy, wealth, wellbeing, goals, and personal memories.
- Social relationships that change through interactions.
- Work, sharing, consumption, and resource changes.
- SQLite persistence and an append-only event history.
- CLI, tests, and GitHub Actions CI.
- No third-party runtime dependencies.

## Requirements
Python 3.11+

## Quick start
```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install -e ".[dev]"
nexus run --ticks 100 --agents 100 --db data/nexus.db --seed 42
nexus status --db data/nexus.db
nexus events --db data/nexus.db --limit 20
```

## Android / Termux
```bash
pkg update
pkg install python git
git clone https://github.com/nyb01/Kwt.git
cd Kwt
python -m pip install -e .
python -m nexus.cli run --ticks 100 --agents 100 --db nexus.db --seed 42
```

Start with 100 agents × 100 ticks, then increase gradually while observing device temperature and memory.

## Commands
- nexus run: create or advance a world.
- nexus status: show population, tick, and aggregate resources.
- nexus events: inspect recent events.

## Architecture
- src/nexus/models.py — agent and event models.
- src/nexus/world.py — deterministic simulation rules.
- src/nexus/store.py — SQLite persistence.
- src/nexus/cli.py — command-line interface.
- tests/ — reproducibility and persistence checks.

## Roadmap
1. v0.1 — deterministic society, persistence, CLI, tests.
2. v0.2 — institutions, occupations, trade, conflict mediation, richer memory retrieval.
3. v0.3 — optional local LLM adapter, called selectively rather than one model per agent.
4. v0.4 — live dashboard and scenario controls.

NEXUS is a simulation, not a sentient society. Future LLM integration will be optional and resource-bounded.
