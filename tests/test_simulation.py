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
        assert restored.events == world.events
