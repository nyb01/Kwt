from nexus.store import SQLiteStore
from nexus.world import World

def test_seeded_population():
    assert len(World.seeded(100, seed=7).agents) == 100

def test_reproducible_run():
    a, b = World.seeded(30, 123), World.seeded(30, 123)
    a.run(8)
    b.run(8)
    assert a.summary() == b.summary()
    assert a.events == b.events

def test_run_emits_events():
    world = World.seeded(20, 5)
    emitted = world.run(3)
    assert world.tick_count == 3
    assert len(world.events) == len(emitted) > 0

def test_sqlite_round_trip():
    world = World.seeded(12, 9)
    world.run(4)
    with SQLiteStore(":memory:") as store:
        store.save(world)
        restored = store.load()
        assert restored is not None
        assert restored.summary() == world.summary()
        assert restored.agents[0].relationships == world.agents[0].relationships
        assert restored.agents[0].memories == world.agents[0].memories
        assert restored.events == world.events

def test_resume_matches_uninterrupted_simulation():
    uninterrupted = World.seeded(40, 2026)
    uninterrupted.run(15)

    split = World.seeded(40, 2026)
    split.run(6)
    with SQLiteStore(":memory:") as store:
        store.save(split)
        resumed = store.load()
        assert resumed is not None
        resumed.run(9)

    assert resumed.summary() == uninterrupted.summary()
    assert resumed.events == uninterrupted.events
    for agent_id in uninterrupted.agents:
        assert resumed.agents[agent_id].memories == uninterrupted.agents[agent_id].memories
