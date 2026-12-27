"""Deterministic, seeded social and commodity-market simulation."""
from __future__ import annotations
import random
from typing import Iterable
from .economy import GOODS, initial_market_state, produce, reprice, validate_market
from .models import Agent, WorldEvent

NAMES = ["Ari", "Mira", "Sami", "Lina", "Noor", "Rami", "Tala", "Zayd", "Maya", "Omar", "Yara", "Adam", "Nadia", "Kareem", "Salma", "Ilyas"]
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
        self.seed, self.tick_count = seed, 0
        self.events: list[WorldEvent] = []
        self.rng = random.Random(seed)
        self.market_stock, self.market_prices, self.market_treasury = initial_market_state()

    @classmethod
    def seeded(cls, count: int = 100, seed: int = 42) -> "World":
        if count < 2:
            raise ValueError("A society needs at least two agents.")
        rng, agents = random.Random(seed), []
        for i in range(count):
            agents.append(Agent(
                id=i, name=f"{NAMES[i % len(NAMES)]}-{i:03d}",
                occupation=OCCUPATIONS[i % len(OCCUPATIONS)],
                sociability=round(rng.uniform(.15, .95), 3),
                ambition=round(rng.uniform(.15, .95), 3),
                generosity=round(rng.uniform(.10, .90), 3),
                energy=round(rng.uniform(65, 100), 2),
                wealth=round(rng.uniform(8, 45), 2),
                wellbeing=round(rng.uniform(45, 80), 2), goal=GOALS[i % len(GOALS)]))
        return cls(agents, seed)

    def _emit(self, bucket, kind, actor, target, description, value=0.0):
        bucket.append(WorldEvent(self.tick_count, kind, actor, target, description, value))

    @staticmethod
    def _bounded(value, low, high):
        return round(max(low, min(high, value)), 3)

    def _set_relationship(self, left, right, change):
        value = self._bounded(left.relationships.get(right.id, 0.0) + change, -100, 100)
        left.relationships[right.id] = right.relationships[left.id] = value
        return value

    def _work(self, agent, emitted):
        bonus = .18 if agent.occupation in {"grower", "builder", "maker", "merchant"} else .08
        earned = round(1 + (agent.ambition + bonus) * self.rng.uniform(1, 4), 2)
        agent.wealth = round(agent.wealth + earned, 2)
        agent.energy = max(0, agent.energy - self.rng.uniform(5, 10))
        agent.reputation = self._bounded(agent.reputation + .04, -100, 100)
        self._emit(emitted, "work", agent.id, None, f"{agent.name} worked as a {agent.occupation}.", earned)
        for good, quantity in produce(agent.occupation, self.rng).items():
            agent.inventory[good] = round(agent.inventory.get(good, 0) + quantity, 2)
            self._emit(emitted, "production", agent.id, None, f"{agent.name} produced {quantity:.2f} {good}.", quantity)
        agent.remember(f"Tick {self.tick_count}: worked and earned {earned:.2f}.")

    def _interact(self, agent, order, emitted):
        target = self.agents[self.rng.choice([i for i in order if i != agent.id])]
        affinity = target.relationships.get(agent.id, 0)
        if self.rng.random() < .025 + max(0, -affinity) / 180:
            damage = self.rng.uniform(1, 3.5)
            self._set_relationship(agent, target, -damage)
            agent.reputation = self._bounded(agent.reputation - .18, -100, 100)
            target.reputation = self._bounded(target.reputation - .08, -100, 100)
            agent.wellbeing = max(0, agent.wellbeing - .8)
            target.wellbeing = max(0, target.wellbeing - .5)
            self._emit(emitted, "conflict", agent.id, target.id, f"{agent.name} and {target.name} had a dispute.", damage)
        else:
            delta = .25 + (agent.sociability + target.sociability) * .55
            self._set_relationship(agent, target, delta)
            agent.wellbeing = min(100, agent.wellbeing + .45)
            target.wellbeing = min(100, target.wellbeing + .25)
            self._emit(emitted, "social", agent.id, target.id, f"{agent.name} interacted with {target.name}.", delta)
            if self.rng.random() < agent.generosity * .18 and agent.wealth >= .5:
                gift = round(min(agent.wealth, self.rng.uniform(.5, 2)), 2)
                agent.wealth = round(agent.wealth - gift, 2)
                target.wealth = round(target.wealth + gift, 2)
                self._set_relationship(agent, target, gift * .12)
                self._emit(emitted, "gift", agent.id, target.id, f"{agent.name} gave {target.name} a gift.", gift)
        agent.energy = max(0, agent.energy - 2)

    def _trade(self, agent, order, emitted):
        """Legacy peer-to-peer merchant service; cash moves but is not created."""
        merchants = [self.agents[i] for i in order if i != agent.id and self.agents[i].occupation == "merchant"]
        if not merchants or agent.wealth < .5:
            self._interact(agent, order, emitted)
            return
        seller = self.rng.choice(merchants)
        price = round(min(agent.wealth, self.rng.uniform(.5, 2.5)), 2)
        agent.wealth = round(agent.wealth - price, 2)
        seller.wealth = round(seller.wealth + price, 2)
        self._set_relationship(agent, seller, .15 + agent.sociability * .2)
        agent.wellbeing = min(100, agent.wellbeing + .35)
        seller.reputation = self._bounded(seller.reputation + .03, -100, 100)
        self._emit(emitted, "trade", agent.id, seller.id, f"{agent.name} traded with {seller.name}.", price)
        agent.energy = max(0, agent.energy - 1.5)

    def _market_trade(self, agent, emitted):
        good = self.rng.choice(list(GOODS))
        price, stock = self.market_prices[good], self.market_stock[good]
        target = float(GOODS[good]["target"])
        if agent.inventory.get(good, 0) >= 1 and stock < target * 1.25 and self.market_treasury >= price:
            amount = round(price, 2)
            agent.inventory[good] = round(agent.inventory[good] - 1, 2)
            agent.wealth = round(agent.wealth + amount, 2)
            self.market_stock[good] = round(stock + 1, 2)
            self.market_treasury = round(self.market_treasury - amount, 2)
            kind, verb = "market_sell", "sold"
        elif stock >= 1 and agent.wealth >= price:
            amount = round(price, 2)
            agent.inventory[good] = round(agent.inventory.get(good, 0) + 1, 2)
            agent.wealth = round(agent.wealth - amount, 2)
            self.market_stock[good] = round(stock - 1, 2)
            self.market_treasury = round(self.market_treasury + amount, 2)
            kind, verb = "market_buy", "bought"
        else:
            return
        self._emit(emitted, kind, agent.id, None, f"{agent.name} {verb} 1 {good} for {amount:.2f}.", amount)
        agent.remember(f"Tick {self.tick_count}: {verb} 1 {good} for {amount:.2f}.")

    def _consume(self, agent, emitted):
        good = self.rng.choice(["grain", "medicine", "cloth"])
        if agent.inventory.get(good, 0) < 1:
            price = self.market_prices[good]
            if self.market_stock[good] >= 1 and agent.wealth >= price:
                agent.wealth = round(agent.wealth - price, 2)
                self.market_treasury = round(self.market_treasury + price, 2)
                self.market_stock[good] = round(self.market_stock[good] - 1, 2)
                agent.inventory[good] = round(agent.inventory.get(good, 0) + 1, 2)
                self._emit(emitted, "market_buy", agent.id, None, f"{agent.name} bought 1 {good} for a need.", price)
        if agent.inventory.get(good, 0) >= 1:
            agent.inventory[good] = round(agent.inventory[good] - 1, 2)
            agent.wellbeing = min(100, agent.wellbeing + 1.2)
            self._emit(emitted, "consumption", agent.id, None, f"{agent.name} consumed 1 {good}.", 1)
        else:
            agent.wellbeing = max(0, agent.wellbeing - .4)
            self._emit(emitted, "shortage", agent.id, None, f"{agent.name} could not obtain {good}.")
        agent.energy = max(0, agent.energy - 1)

    def step(self):
        self.tick_count += 1
        emitted, order = [], list(self.agents)
        self.rng.shuffle(order)
        for agent in self.agents.values():
            for other_id, affinity in list(agent.relationships.items()):
                if agent.id < other_id:
                    cooled = round(affinity * .999, 3)
                    agent.relationships[other_id] = self.agents[other_id].relationships[agent.id] = cooled
        for aid in order:
            agent = self.agents[aid]
            if agent.energy < 24:
                recovery = min(18, 100 - agent.energy)
                agent.energy = round(agent.energy + recovery, 2)
                agent.wellbeing = min(100, agent.wellbeing + 1)
                self._emit(emitted, "rest", aid, None, f"{agent.name} rested.", recovery)
                continue
            action = self.rng.random()
            if action < .38: self._work(agent, emitted)
            elif action < .80: self._interact(agent, order, emitted)
            elif action < .86: self._trade(agent, order, emitted)
            elif action < .92: self._market_trade(agent, emitted)
            else: self._consume(agent, emitted)
            agent.energy = self._bounded(agent.energy, 0, 100)
            agent.wellbeing = self._bounded(agent.wellbeing, 0, 100)
            agent.wealth = max(0, round(agent.wealth, 2))
            agent.reputation = self._bounded(agent.reputation, -100, 100)
            agent.inventory = {g: max(0, round(q, 2)) for g, q in agent.inventory.items()}
        self.market_prices = reprice(self.market_stock, self.market_prices)
        validate_market(self.market_stock, self.market_prices, self.market_treasury)
        self.events.extend(emitted)
        return emitted

    def run(self, ticks: int):
        if type(ticks) is not int or ticks < 0:
            raise ValueError("ticks must be a non-negative integer")
        out = []
        for _ in range(ticks): out.extend(self.step())
        return out

    def market_summary(self):
        return {
            "treasury": round(self.market_treasury, 2),
            "total_stock": round(sum(self.market_stock.values()), 2),
            "stock": dict(self.market_stock), "prices": dict(self.market_prices),
            "production_events": sum(e.kind == "production" for e in self.events),
            "transactions": sum(e.kind in {"market_buy", "market_sell"} for e in self.events),
            "shortages": sum(e.kind == "shortage" for e in self.events),
        }

    def summary(self):
        people = list(self.agents.values())
        return {
            "tick": self.tick_count, "population": len(people),
            "total_wealth": round(sum(a.wealth for a in people), 2),
            "average_wellbeing": round(sum(a.wellbeing for a in people) / len(people), 2),
            "average_energy": round(sum(a.energy for a in people) / len(people), 2),
            "average_reputation": round(sum(a.reputation for a in people) / len(people), 2),
            "relationships": sum(len(a.relationships) for a in people) // 2,
            "events": len(self.events),
            "trades": sum(e.kind == "trade" for e in self.events),
            "conflicts": sum(e.kind == "conflict" for e in self.events),
            "market_transactions": sum(e.kind in {"market_buy", "market_sell"} for e in self.events),
            "shortages": sum(e.kind == "shortage" for e in self.events),
            "market_treasury": round(self.market_treasury, 2),
        }
