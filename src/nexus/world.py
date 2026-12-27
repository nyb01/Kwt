"""Deterministic, seeded rules for the shared society."""
from __future__ import annotations
import random
from typing import Iterable
from .models import Agent, WorldEvent

NAMES = ["Ari", "Mira", "Sami", "Lina", "Noor", "Rami", "Tala", "Zayd",
         "Maya", "Omar", "Yara", "Adam", "Nadia", "Kareem", "Salma", "Ilyas"]
OCCUPATIONS = ["grower", "builder", "merchant", "maker", "scholar", "healer"]
GOALS = ["build_security", "gain_influence", "help_others", "discover", "create"]

class World:
    def __init__(self, agents: Iterable[Agent], seed: int = 42) -> None:
        self.agents = {a.id: a for a in agents}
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

    def step(self) -> list[WorldEvent]:
        self.tick_count += 1
        emitted: list[WorldEvent] = []
        order = list(self.agents)
        self.rng.shuffle(order)
        for aid in order:
            a = self.agents[aid]
            if a.energy < 28:
                recovery = min(18.0, 100.0 - a.energy)
                a.energy += recovery
                a.wellbeing = min(100.0, a.wellbeing + 1.5)
                note = f"Tick {self.tick_count}: rested and recovered."
                a.remember(note)
                self._emit(emitted, "rest", aid, None, f"{a.name} rested.", recovery)
                continue
            roll = self.rng.random()
            if roll < .48:
                earned = round(1 + a.ambition * self.rng.uniform(1, 4), 2)
                a.wealth += earned
                a.energy = max(0, a.energy - self.rng.uniform(5, 11))
                a.remember(f"Tick {self.tick_count}: earned {earned:.2f} from work.")
                self._emit(emitted, "work", aid, None, f"{a.name} worked as a {a.occupation}.", earned)
            elif roll < .84:
                target_id = self.rng.choice([x for x in order if x != aid])
                target = self.agents[target_id]
                change = round((a.sociability + target.sociability) * .8, 3)
                a.relationships[target_id] = max(-100, min(100, a.relationships.get(target_id, 0) + change))
                target.relationships[aid] = max(-100, min(100, target.relationships.get(aid, 0) + change / 2))
                if self.rng.random() < a.generosity * .25 and a.wealth >= 1:
                    gift = round(min(a.wealth, self.rng.uniform(.5, 2)), 2)
                    a.wealth -= gift
                    target.wealth += gift
                    a.remember(f"Tick {self.tick_count}: shared {gift:.2f} with {target.name}.")
                    target.remember(f"Tick {self.tick_count}: received {gift:.2f} from {a.name}.")
                    self._emit(emitted, "gift", aid, target_id, f"{a.name} shared resources with {target.name}.", gift)
                else:
                    a.remember(f"Tick {self.tick_count}: interacted with {target.name}.")
                    target.remember(f"Tick {self.tick_count}: interacted with {a.name}.")
                    self._emit(emitted, "social", aid, target_id, f"{a.name} interacted with {target.name}.", change)
                a.energy = max(0, a.energy - 2.5)
                a.wellbeing = min(100, a.wellbeing + .7)
            else:
                cost = round(min(a.wealth, self.rng.uniform(.4, 1.8)), 2)
                a.wealth -= cost
                a.wellbeing = min(100, a.wellbeing + 1.2)
                a.energy = max(0, a.energy - 1)
                a.remember(f"Tick {self.tick_count}: spent {cost:.2f} meeting a need.")
                self._emit(emitted, "consumption", aid, None, f"{a.name} met a personal need.", cost)
            a.energy = max(0, min(100, a.energy))
            a.wellbeing = max(0, min(100, a.wellbeing))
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
            "tick": self.tick_count, "population": len(people),
            "total_wealth": round(sum(a.wealth for a in people), 2),
            "average_wellbeing": round(sum(a.wellbeing for a in people) / len(people), 2),
            "average_energy": round(sum(a.energy for a in people) / len(people), 2),
            "relationships": sum(len(a.relationships) for a in people) // 2,
            "events": len(self.events),
        }
