# NEXUS — The Living Society

A deterministic, persistent society simulation designed for ordinary hardware, including Android through Termux.

NEXUS models agents with individual traits, needs, goals, relationships, resources, memories, and a shared evolving world. It uses transparent rules and seeded randomness; it does not claim consciousness or human-like understanding.

## v0.2 features
- 100 agents by default, with reproducible simulation.
- Individual traits, energy, wealth, wellbeing, goals, and bounded personal memories.
- Social relationships, work, sharing, and consumption.
- SQLite persistence, including random-generator state for exact continuation after restart.
- Local web dashboard with citizen table, world statistics, event feed, and tick controls.
- Dashboard binds to 127.0.0.1 only; remote network access is disabled.
- CLI, tests, and GitHub Actions CI; no third-party runtime dependencies.

## Install and run
```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install -e ".[dev]"
nexus run --ticks 1 --agents 100 --db data/nexus.db --seed 42
nexus serve --db data/nexus.db
```
Open http://127.0.0.1:8765 on the same device.

## Android / Termux
```bash
pkg update
pkg install python git
git clone https://github.com/nyb01/Kwt.git
cd Kwt
python -m pip install -e .
nexus run --ticks 1 --agents 100 --db nexus.db --seed 42
nexus serve --db nexus.db
```
Open http://127.0.0.1:8765 in your phone browser. Stop the server with Ctrl+C.

## CLI
- `nexus run --ticks N --agents N --db PATH --seed N`
- `nexus status --db PATH`
- `nexus events --db PATH --limit N`
- `nexus serve --db PATH --host 127.0.0.1 --port 8765`

## Architecture
- `src/nexus/models.py` — agent and event models.
- `src/nexus/world.py` — deterministic simulation rules.
- `src/nexus/store.py` — SQLite persistence and RNG continuation.
- `src/nexus/server.py` — local HTTP dashboard and API.
- `src/nexus/dashboard.html` — browser interface.
- `src/nexus/cli.py` — command-line interface.
- `tests/` — reproducibility and persistence checks.

## Roadmap
1. v0.1 — deterministic society, persistence, CLI, tests.
2. v0.2 — persistent memories, exact resume, local dashboard.
3. v0.3 — optional local LLM adapter, called selectively rather than one model per agent.
4. v0.4 — institutions, deeper economy, scenario controls, and richer social dynamics.

NEXUS is a simulation, not a sentient society. Future LLM integration will be optional and resource-bounded.
