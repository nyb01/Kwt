import pytest

from nexus.factions import discover_factions
from nexus.world import World


def connect(world, left, right, affinity):
    world.agents[left].relationships[right] = affinity
    world.agents[right].relationships[left] = affinity


def test_discovers_connected_community_and_ignores_isolates():
    world = World.seeded(7, 3)
    connect(world, 0, 1, 30)
    connect(world, 1, 2, 20)
    connect(world, 0, 2, 16)
    connect(world, 3, 4, 40)
    factions = discover_factions(world, min_size=3)
    assert len(factions) == 1
    assert factions[0].id == 0
    assert factions[0].member_ids == (0, 1, 2)
    assert factions[0].cohesion == 22.0


def test_faction_analysis_is_read_only_and_deterministic():
    world = World.seeded(8, 4)
    connect(world, 0, 1, 25)
    connect(world, 1, 2, 25)
    connect(world, 0, 2, 25)
    before = {key: dict(agent.relationships) for key, agent in world.agents.items()}
    assert discover_factions(world) == discover_factions(world)
    assert before == {key: agent.relationships for key, agent in world.agents.items()}


def test_asymmetric_or_weak_edges_do_not_create_factions():
    world = World.seeded(4, 5)
    connect(world, 0, 1, 30)
    world.agents[2].relationships[1] = 30
    connect(world, 2, 3, 5)
    assert discover_factions(world) == []


@pytest.mark.parametrize("threshold", [float("nan"), float("inf"), -101, 101])
def test_rejects_invalid_affinity_threshold(threshold):
    with pytest.raises(ValueError):
        discover_factions(World.seeded(4), affinity_threshold=threshold)


@pytest.mark.parametrize("min_size", [0, 1, True, 2.5])
def test_rejects_invalid_minimum_size(min_size):
    with pytest.raises(ValueError):
        discover_factions(World.seeded(4), min_size=min_size)
