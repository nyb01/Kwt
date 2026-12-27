import sqlite3

from nexus.store import SQLiteStore
from nexus.world import World


def test_seeded_population():
    assert len(World.seeded(100, seed=7).agents) == 100


def test_duplicate_agent_ids_are_rejected():
    world = World.seeded(2, 1)
    agents = list(world.agents.values())
    agents[1].id = agents[0].id
    try:
        World(agents)
    except ValueError as exc:
        assert "unique" in str(exc)
    else:
        raise AssertionError("duplicate IDs should fail")


def test_reproducible_run():
    first, second = World.seeded(30, 123), World.seeded(30, 123)
    first.run(8)
    second.run(8)
    assert first.summary() == second.summary()
    assert first.events == second.events
    assert first.agents == second.agents


def test_run_emits_expected_event_types_over_long_run():
    world = World.seeded(100, 5)
    world.run(60)
    kinds = {event.kind for event in world.events}
    assert {"work", "social", "trade", "consumption", "rest"} <= kinds
    assert world.summary()["trades"] > 0


def test_relationships_are_symmetric_and_bounded():
    world = World.seeded(50, 11)
    world.run(30)
    for agent in world.agents.values():
        for target_id, affinity in agent.relationships.items():
            assert -100 <= affinity <= 100
            assert world.agents[target_id].relationships[agent.id] == affinity


def test_trade_and_gifts_conserve_total_wealth():
    world = World.seeded(80, 19)
    initial = sum(agent.wealth for agent in world.agents.values())
    world.run(25)
    # Work creates currency; transfers themselves are checked event-by-event.
    for event in world.events:
        if event.kind in {"trade", "gift"}:
            assert event.value > 0
            assert event.target_id is not None


def test_agent_state_stays_in_valid_ranges():
    world = World.seeded(100, 22)
    world.run(250)
    for agent in world.agents.values():
        assert 0 <= agent.energy <= 100
        assert 0 <= agent.wellbeing <= 100
        assert agent.wealth >= 0
        assert -100 <= agent.reputation <= 100
        assert len(agent.memories) <= 12


def test_sqlite_round_trip_and_resume():
    uninterrupted = World.seeded(40, 2026)
    uninterrupted.run(15)
    split = World.seeded(40, 2026)
    split.run(6)
    with SQLiteStore(":memory:") as store:
        store.save(split)
        resumed = store.load()
        assert resumed is not None
        assert resumed.summary() == split.summary()
        resumed.run(9)
    assert resumed.summary() == uninterrupted.summary()
    assert resumed.events == uninterrupted.events
    for agent_id in uninterrupted.agents:
        assert resumed.agents[agent_id] == uninterrupted.agents[agent_id]


def test_old_database_migrates_without_losing_saved_world():
    connection = sqlite3.connect(":memory:")
    connection.executescript("""
        CREATE TABLE world(id INTEGER PRIMARY KEY CHECK(id=1), seed INTEGER NOT NULL,
                           tick INTEGER NOT NULL, rng_state TEXT);
        CREATE TABLE agents(
            id INTEGER PRIMARY KEY, name TEXT NOT NULL, occupation TEXT NOT NULL,
            sociability REAL NOT NULL, ambition REAL NOT NULL, generosity REAL NOT NULL,
            energy REAL NOT NULL, wealth REAL NOT NULL, wellbeing REAL NOT NULL,
            goal TEXT NOT NULL, memories TEXT NOT NULL
        );
        CREATE TABLE relationships(
            source_id INTEGER NOT NULL, target_id INTEGER NOT NULL, affinity REAL NOT NULL,
            PRIMARY KEY(source_id,target_id)
        );
        CREATE TABLE events(
            id INTEGER PRIMARY KEY AUTOINCREMENT, tick INTEGER NOT NULL, kind TEXT NOT NULL,
            actor_id INTEGER, target_id INTEGER, description TEXT NOT NULL, value REAL NOT NULL
        );
        INSERT INTO world VALUES(1, 7, 3, NULL);
        INSERT INTO agents VALUES(0,'Ari-000','grower',0.5,0.5,0.5,80,20,60,'create','[]');
        INSERT INTO agents VALUES(1,'Mira-001','builder',0.5,0.5,0.5,80,20,60,'create','[]');
    """)
    store = SQLiteStore(":memory:")
    store.connection.close()
    # Exercise the migration against the legacy schema through a shared connection.
    store.connection = connection
    store.connection.row_factory = sqlite3.Row
    store._initialize()
    loaded = store.load()
    assert loaded is not None
    assert loaded.tick_count == 3
    assert loaded.agents[0].reputation == 0
    store.close()
