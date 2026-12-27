# NEXUS — The Living Society

A deterministic, persistent multi-agent society simulation for ordinary hardware, including Android through Termux. Agents have traits, goals, relationships, resources, and a shared evolving world. This is a simulation, not consciousness.

## v0.2
- 100 agents by default, reproducible seeded runs.
- Social relationships, work, sharing, consumption, and event history.
- SQLite persistence, CLI, automated tests, and GitHub Actions.
- Local web dashboard: citizen table, statistics, recent events, and tick controls.
- Dashboard binds to localhost only; it is not exposed to Wi-Fi or the internet.
- No third-party runtime dependencies.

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
- `src/nexus/models.py` — agent and event models.
- `src/nexus/world.py` — deterministic simulation rules.
- `src/nexus/store.py` — SQLite persistence.
- `src/nexus/server.py` — local HTTP API.
- `src/nexus/dashboard.html` — browser interface.
- `tests/` — reproducibility and persistence tests.

NEXUS uses explicit rules and seeded randomness. Optional LLM cognition is a future feature and will be resource-bounded.
