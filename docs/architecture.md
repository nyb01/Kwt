# NEXUS architecture

## Runtime boundaries

NEXUS is split into a simulation core, persistence adapter, read-only analysis, and presentation layer.

- `models.py` defines citizens and immutable event records.
- `world.py` owns the seeded random generator and applies one tick of simulation rules.
- `store.py` serializes world state into SQLite and restores the random generator state.
- `factions.py` analyzes the relationship graph without mutating the world.
- `server.py` exposes a loopback-only HTTP API and serializes read/advance/write operations.
- `dashboard.html` is a static client of that API.

The simulation core must not depend on the web server or dashboard. Analysis modules should be read-only unless a feature explicitly documents a state transition.

## Determinism

A world is initialized from a seed. All stochastic choices during simulation use the world's random generator. Saving stores the full generator state, not only the original seed; this is required for a resumed run to match an uninterrupted run.

Tests compare event streams and citizen state after uninterrupted and save/resume execution. Any new source of randomness must be injected from the world generator and included in persistence if its state survives between ticks.

## Tick lifecycle

1. Increment the world tick.
2. Shuffle the citizen processing order using the world generator.
3. Apply relationship decay.
4. Select and execute each citizen's action.
5. Clamp bounded attributes and record events.
6. Append the tick's events to the event history.

New rules should preserve explicit ordering and deterministic iteration. Do not depend on unordered external services or wall-clock time inside a tick.

## Social graph and factions

Relationships are signed affinity values stored symmetrically on both citizens. Faction discovery currently treats a relationship as an edge only when both sides agree on the value and the affinity meets the configured threshold. Connected components meeting the minimum population become candidate factions.

Faction discovery is deliberately read-only. Its stable identifier is the smallest citizen ID in the component. Cohesion is the mean positive affinity across all possible member pairs, so sparse bridge-connected groups show lower cohesion.

This is a first community-detection baseline, not a claim that real societies form only through connected components. More advanced community detection can replace it behind the same read-only interface.

## Persistence and compatibility

SQLite schema changes must be additive and migration-safe. A migration must:
- inspect the existing schema before adding columns;
- preserve existing world, citizen, relationship, and event records;
- provide safe defaults for old records;
- have a test that constructs the previous schema and loads it.

Never silently discard a saved world during a schema upgrade.

## HTTP and concurrency

The dashboard binds only to loopback addresses. The server validates request size and JSON shape, rejects invalid tick counts, and uses a process-local reentrant lock around the full load-run-save operation. This prevents concurrent requests handled by this server process from overwriting each other's advances.

The lock does not coordinate multiple independent NEXUS server processes using the same database. Multi-process hosting is not currently supported.

## Known limitations

- Citizens use explicit rule-based behavior, not one independent language model per citizen.
- Faction discovery is derived from positive social ties; it does not yet create leadership, laws, political power, or faction-specific goals.
- Trade is currently a simple currency transfer to merchant citizens; there is no goods inventory, production chain, or supply-demand market yet.
- The simulation has automated correctness tests but no published performance benchmark or calibration against real-world social data.
