# NEXUS — The Living Society

NEXUS is a deterministic, persistent multi-agent society simulation designed for ordinary hardware, including Android through Termux. Citizens have traits, goals, bounded episodic memories, relationships, reputation, money, and inventories. This is a rule-based simulation, not consciousness.

## Current capabilities

- 100 citizens by default and reproducible seeded worlds.
- Work, needs, rest, social interactions, gifts, merchant services, and disputes.
- Six-good commodity market: grain, timber, tools, cloth, medicine, and books.
- Occupation-based production, personal inventories, consumption, central market stock, finite treasury, and scarcity-responsive bounded prices.
- Market transactions and production recorded as world events.
- Emergent social factions inferred from positive relationship networks.
- SQLite persistence, additive schema migration, and exact random-state restoration.
- Local dashboard with citizen inventories, market stock/prices, event history, and tick controls.
- Serialized concurrent dashboard updates, strict API validation, and no third-party runtime dependencies.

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

Open http://127.0.0.1:8765 on the same device. Stop with Ctrl+C.

## Commands

- `nexus run --ticks N --agents N --db PATH --seed N`
- `nexus status --db PATH`
- `nexus events --db PATH --limit N`
- `nexus factions --db PATH`
- `nexus market --db PATH`
- `nexus serve --db PATH --host 127.0.0.1 --port 8765`

## API

- `GET /` — dashboard.
- `GET /api/state` — citizens, inventories, factions, events, and market snapshot.
- `GET /api/market` — stock, prices, treasury, production, transactions, and shortages.
- `POST /api/tick` — advance 1–1000 ticks with JSON body `{"ticks":10}`.

The server refuses non-loopback bind addresses. Concurrent tick requests are serialized within one server process.

## Economy model

Growers produce grain, builders timber, makers tools and cloth, healers medicine, and scholars books. Citizens hold fractional inventories, buy or sell whole units through a central market, and consume selected goods to maintain wellbeing. The market treasury pays sellers and receives buyers' payments; market trades conserve cash between citizens and the treasury. Prices adjust gradually from stock scarcity and stay between 50% and 250% of each good's base price.

This is a compact simulation model, not a calibrated economic forecast. Work wages remain an explicit simplified currency-creation rule; production quantities and consumption are simplified.

## Project maturity

NEXUS is early-stage research software. Faction discovery is graph analysis, not a political institution. The economy is deterministic and rule-based, not a real-world macroeconomic model. Political institutions, leadership, long-horizon planning, and optional language-model cognition remain future work.

## Architecture

- `src/nexus/models.py` — citizen and event models.
- `src/nexus/economy.py` — goods catalogue, production, pricing, and validation.
- `src/nexus/world.py` — deterministic simulation.
- `src/nexus/factions.py` — read-only community detection.
- `src/nexus/store.py` — SQLite persistence and migrations.
- `src/nexus/server.py` — localhost-only HTTP API.
- `src/nexus/dashboard.html` — browser interface.
- `tests/` — simulation, persistence, migration, market, and HTTP tests.

Citizens are autonomous rule-based simulation entities. They are not conscious and do not run one separate large language model each.
