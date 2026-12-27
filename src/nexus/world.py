"""Deterministic, seeded social and economic rules for the shared society."""
from __future__ import annotations

import random
from typing import Iterable

from .models import Agent, WorldEvent

NAMES = ["Ari", "Mira", "Sami", "Lina", "Noor", "Rami", "Tala", "Zayd",
         "Maya", "Omar", "Yara", "Adam", "Nadia", "Kareem", "Salma", "Ilyas"]
OCCUPATIONS = ["grower", "builder", "merchant", "maker", "scholar", "healer"]
GOALS = ["build_security", "gain_influence", "help_others", "discover", "create"]


class World:
    """A reproducible world whose state changes only through explicit rules."""

    def __init__(self, agents: Iterable[Agent], seed: int = 42) -> None:
        materialized = list(agents)
        self.agents = {a.id: a for a in materialized}
        if len(self.agents) != len(materialized):
            raise ValueError("Agent IDs must be unique.")
        if len(self.agents) < 2:
            raise ValueError("A society needs at least two agents.")
        self.seed = seed
        self.tick_count = 0
        self.events: list[WorldEvent] = []
        self.rng = random.Random(seed)

    @classmethod
    def seeded(cls, count: int = 100, seed: int = 42) -> "World":
        if count < 2:
            raise ValueError("A society needs at least two agents.")
        rng = random.Random(seed)
        agents = []
        for i in range(count):
            agents.append(Agent(
                id=i, name=f"{NAMES[i % len(NAMES)]}-{i:03d}",
                occupation=OCCUPATIONS[i % len(OCCUPATIONS)],
                sociability=round(rng.uniform(.15, .95), 3),
                ambition=round(rng.uniform(.15, .95), 3),
                generosity=round(rng.uniform(.10, .90), 3),
                energy=round(rng.uniform(65, 100), 2),
                wealth=round(rng.uniform(8, 45), 2),
                wellbeing=round(rng.uniform(45, 80), 2),
                goal=GOALS[i % len(GOALS)]))
        return cls(agents, seed)

    def _emit(self, bucket: list[WorldEvent], kind: str, actor: int | None,
              target: int | None, description: str, value: float = 0.0) -> None:
        bucket.append(WorldEvent(self.tick_count, kind, actor, target, description, value))

    @staticmethod
    def _bounded(value: float, low: float, high: float) -> float:
        return round(max(low, min(high, value)), 3)

    def _relationship(self, left: Agent, right: Agent) -> float:
        return left.relationships.get(right.id, 0.0)

    def _set_relationship(self, left: Agent, right: Agent, change: float) -> float:
        """Apply a symmetric affinity change and return the resulting affinity."""
        current = self._relationship(left, right)
        updated = self._bounded(current + change, -100.0, 100.0)
        left.relationships[right.id] = updated
        right.relationships[left.id] = updated
        return updated

    def _work(self, agent: Agent, emitted: list[WorldEvent]) -> None:
        skill_bonus = .18 if agent.occupation in {"grower", "builder", "maker", "merchant"} else .08
        earned = round(1.0 + (agent.ambition + skill_bonus) * self.rng.uniform(1.0, 4.0), 2)
        agent.wealth = round(agent.wealth + earned, 2)
        agent.energy = max(0.0, agent.energy - self.rng.uniform(5.0, 10.0))
        agent.reputation = self._bounded(agent.reputation + .04, -100, 100)
        agent.remember(f"Tick {self.tick_count}: earned {earned:.2f} through work.")
        self._emit(emitted, "work", agent.id, None,
                   f"{agent.name} worked as a {agent.occupation}.", earned)

    def _interact(self, agent: Agent, order: list[int], emitted: list[WorldEvent]) -> None:
        candidates = [self.agents[aid] for aid in order if aid != agent.id]
        # Familiar citizens are more likely to meet again, but strangers remain possible.
        weights = [1.0 + min(4.0, abs(self._relationship(agent, other)) / 25.0)
                   for other in candidates]
        target = self.rng.choices(candidates, weights=weights, k=1)[0]
        affinity = self._relationship(agent, target)
        conflict_chance = .025 + max(0.0, -affinity) / 180.0
        if affinity < -8 and self.rng.random() < conflict_chance:
            damage = self.rng.uniform(1.0, 3.5)
            result = self._set_relationship(agent, target, -damage)
            agent.reputation = self._bounded(agent.reputation - .18, -100, 100)
            target.reputation = self._bounded(target.reputation - .08, -100, 100)
            agent.wellbeing = max(0.0, agent.wellbeing - .8)
            target.wellbeing = max(0.0, target.wellbeing - .5)
            agent.remember(f"Tick {self.tick_count}: conflict with {target.name}; affinity {result:.1f}.")
            target.remember(f"Tick {self.tick_count}: conflict with {agent.name}; affinity {result:.1f}.")
            self._emit(emitted, "conflict", agent.id, target.id,
                       f"{agent.name} and {target.name} had a dispute.", damage)
        else:
            delta = .25 + (agent.sociability + target.sociability) * .55
            result = self._set_relationship(agent, target, delta)
            agent.wellbeing = min(100.0, agent.wellbeing + .45)
            target.wellbeing = min(100.0, target.wellbeing + .25)
            agent.remember(f"Tick {self.tick_count}: spoke with {target.name}; affinity {result:.1f}.")
            target.remember(f"Tick {self.tick_count}: spoke with {agent.name}; affinity {result:.1f}.")
            if self.rng.random() < agent.generosity * .18 and agent.wealth >= .5:
                gift = round(min(agent.wealth, self.rng.uniform(.5, 2.0)), 2)
                agent.wealth = round(agent.wealth - gift, 2)
                target.wealth = round(target.wealth + gift, 2)
                agent.reputation = self._bounded(agent.reputation + gift * .08, -100, 100)
                self._set_relationship(agent, target, gift * .12)
                agent.remember(f"Tick {self.tick_count}: gave {gift:.2f} to {target.name}.")
                target.remember(f"Tick {self.tick_count}: received {gift:.2f} from {agent.name}.")
                self._emit(emitted, "gift", agent.id, target.id,
                           f"{agent.name} helped {target.name} with a gift.", gift)
            else:
                self._emit(emitted, "social", agent.id, target.id,
                           f"{agent.name} interacted with {target.name}.", delta)
        agent.energy = max(0.0, agent.energy - 2.0)

    def _trade(self, agent: Agent, order: list[int], emitted: list[WorldEvent]) -> None:
        merchants = [self.agents[aid] for aid in order
                     if aid != agent.id and self.agents[aid].occupation == "merchant"]
        if not merchants:
            self._interact(agent, order, emitted)
            return
        seller = self.rng.choice(merchants)
        if agent.wealth < .5 or seller.id == agent.id:
            self._interact(agent, order, emitted)
            return
        price = round(min(agent.wealth, self.rng.uniform(.5, 2.5)), 2)
        # Trade is a transfer of currency; it does not create or destroy wealth.
        agent.wealth = round(agent.wealth - price, 2)
        seller.wealth = round(seller.wealth + price, 2)
        self._set_relationship(agent, seller, .15 + agent.sociability * .2)
        agent.wellbeing = min(100.0, agent.wellbeing + .35)
        seller.reputation = self._bounded(seller.reputation + .03, -100, 100)
        agent.remember(f"Tick {self.tick_count}: bought goods from {seller.name} for {price:.2f}.")
        seller.remember(f"Tick {self.tick_count}: sold goods to {agent.name} for {price:.2f}.")
        self._emit(emitted, "trade", agent.id, seller.id,
                   f"{agent.name} traded with {seller.name}.", price)
        agent.energy = max(0.0, agent.energy - 1.5)

    def _consume(self, agent: Agent, emitted: list[WorldEvent]) -> None:
        cost = round(min(agent.wealth, self.rng.uniform(.4, 1.8)), 2)
        agent.wealth = round(agent.wealth - cost, 2)
        agent.wellbeing = min(100.0, agent.wellbeing + (1.2 if cost > 0 else .2))
        agent.energy = max(0.0, agent.energy - 1.0)
        agent.remember(f"Tick {self.tick_count}: spent {cost:.2f} meeting a need.")
        self._emit(emitted, "consumption", agent.id, None,
                   f"{agent.name} met a personal need.", cost)

    def step(self) -> list[WorldEvent]:
        self.tick_count += 1
        emitted: list[WorldEvent] = []
        order = list(self.agents)
        self.rng.shuffle(order)

        # Relationships slowly cool when citizens do not maintain them.
        for agent in self.agents.values():
            for target_id, affinity in list(agent.relationships.items()):
                if agent.id < target_id:
                    cooled = round(affinity * .999, 3)
                    agent.relationships[target_id] = cooled
                    self.agents[target_id].relationships[agent.id] = cooled

        for aid in order:
            agent = self.agents[aid]
            if agent.energy < 24.0:
                recovery = min(18.0, 100.0 - agent.energy)
                agent.energy = round(agent.energy + recovery, 2)
                agent.wellbeing = min(100.0, agent.wellbeing + 1.0)
                agent.remember(f"Tick {self.tick_count}: rested and recovered.")
                self._emit(emitted, "rest", aid, None, f"{agent.name} rested.", recovery)
                continue

            action = self.rng.random()
            if action < .38:
                self._work(agent, emitted)
            elif action < .80:
                self._interact(agent, order, emitted)
            elif action < .92:
                self._trade(agent, order, emitted)
            else:
                self._consume(agent, emitted)

            agent.energy = self._bounded(agent.energy, 0.0, 100.0)
            agent.wellbeing = self._bounded(agent.wellbeing, 0.0, 100.0)
            agent.wealth = max(0.0, round(agent.wealth, 2))
            agent.reputation = self._bounded(agent.reputation, -100.0, 100.0)

        self.events.extend(emitted)
        return emitted

    def run(self, ticks: int) -> list[WorldEvent]:
        if ticks < 0:
            raise ValueError("ticks cannot be negative")
        out: list[WorldEvent] = []
        for _ in range(ticks):
            out.extend(self.step())
        return out

    def summary(self) -> dict[str, float | int]:
        people = list(self.agents.values())
        return {
            "tick": self.tick_count,
            "population": len(people),
            "total_wealth": round(sum(a.wealth for a in people), 2),
            "average_wellbeing": round(sum(a.wellbeing for a in people) / len(people), 2),
            "average_energy": round(sum(a.energy for a in people) / len(people), 2),
            "average_reputation": round(sum(a.reputation for a in people) / len(people), 2),
            "relationships": sum(len(a.relationships) for a in people) // 2,
            "events": len(self.events),
            "trades": sum(e.kind == "trade" for e in self.events),
            "conflicts": sum(e.kind == "conflict" for e in self.events),
        }
