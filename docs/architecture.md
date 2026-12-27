# NEXUS architecture

## Simulation boundary
NEXUS is a deterministic, seeded, rule-based simulation. It does not claim consciousness or run one language model per citizen. World.step is the normal state-transition boundary. Random choices use the world's persisted random.Random state.

## Tick order
1. Increment tick and shuffle citizen IDs with the seeded RNG.
2. Cool symmetric relationship affinities.
3. Each citizen rests or performs work, social interaction, merchant service, market trade, or consumption.
4. Work credits the simplified wage and adds occupation-linked goods to personal inventory.
5. Market purchases and sales transfer cash between citizens and the finite market treasury; central stock changes by the traded quantity.
6. Consumption removes a unit from inventory or attempts a purchase. Unmet demand emits a shortage event and reduces wellbeing.
7. Prices move gradually toward a scarcity-based equilibrium and remain between 50% and 250% of base price.

## Economy
economy.py defines six goods, production rates, base prices, target stock, scarcity pricing, and validation. Production is fractional; market trades exchange one unit. This is a compact simulation, not a calibrated economic forecast. Wages remain an explicit currency-creation rule; market trades themselves conserve cash.

## Persistence
SQLite schema version 3 adds agents.inventory and a singleton market_state row. Migration is additive: existing citizens, relationships, events, tick, and random state are retained. Older worlds receive empty inventories and a fresh market state. Save/resume tests verify exact continuation.

## HTTP and concurrency
The server binds only to loopback addresses. GET /api/state exposes a read-only snapshot; GET /api/market exposes market state; POST /api/tick validates input and serializes load-run-save under an in-process reentrant lock. The lock does not coordinate multiple server processes sharing one database.

## Extension points
Future work can add storage capacity, contracts, credit, taxation, public institutions, and richer goal planning. These are not implemented. Optional language-model cognition must remain bounded and outside the critical simulation loop.
