"""Read-only discovery of emergent social factions from relationship networks."""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite

from .world import World


@dataclass(frozen=True)
class Faction:
    id: int
    name: str
    member_ids: tuple[int, ...]
    cohesion: float
    average_reputation: float
    shared_goal: str


def discover_factions(world: World, *, affinity_threshold: float = 14.0,
                      min_size: int = 3) -> list[Faction]:
    """Find connected communities without mutating the simulation."""
    if not isfinite(affinity_threshold) or not -100.0 <= affinity_threshold <= 100.0:
        raise ValueError("affinity_threshold must be finite and within -100..100")
    if type(min_size) is not int or min_size < 2:
        raise ValueError("min_size must be an integer >= 2")

    adjacency = {agent_id: set() for agent_id in world.agents}
    for agent_id, agent in world.agents.items():
        for target_id, affinity in agent.relationships.items():
            if target_id not in world.agents or agent_id >= target_id:
                continue
            reverse = world.agents[target_id].relationships.get(agent_id)
            if reverse is None or abs(affinity - reverse) > 1e-6:
                continue
            if affinity >= affinity_threshold:
                adjacency[agent_id].add(target_id)
                adjacency[target_id].add(agent_id)

    components = []
    unseen = set(world.agents)
    while unseen:
        root = min(unseen)
        stack = [root]
        unseen.remove(root)
        component = []
        while stack:
            current = stack.pop()
            component.append(current)
            for neighbor in sorted(adjacency[current], reverse=True):
                if neighbor in unseen:
                    unseen.remove(neighbor)
                    stack.append(neighbor)
        if len(component) >= min_size:
            components.append(tuple(sorted(component)))

    factions = []
    for members in components:
        people = [world.agents[member_id] for member_id in members]
        occupations, goals = {}, {}
        for person in people:
            occupations[person.occupation] = occupations.get(person.occupation, 0) + 1
            goals[person.goal] = goals.get(person.goal, 0) + 1
        occupation = min(occupations, key=lambda key: (-occupations[key], key))
        shared_goal = min(goals, key=lambda key: (-goals[key], key))
        pairs = len(members) * (len(members) - 1) / 2
        total = sum(max(0.0, world.agents[left].relationships.get(right, 0.0))
                    for index, left in enumerate(members) for right in members[index + 1:])
        factions.append(Faction(
            id=members[0], name=f"The {occupation.title()} Circle",
            member_ids=members, cohesion=round(total / pairs, 2),
            average_reputation=round(sum(p.reputation for p in people) / len(people), 2),
            shared_goal=shared_goal))
    return sorted(factions, key=lambda faction: (-len(faction.member_ids), faction.id))
