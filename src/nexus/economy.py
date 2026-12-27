"""Deterministic commodity-market rules for NEXUS."""
from __future__ import annotations
from math import isfinite

GOODS = {
    "grain": {"base": 2.0, "target": 180.0},
    "timber": {"base": 3.2, "target": 110.0},
    "tools": {"base": 5.5, "target": 90.0},
    "cloth": {"base": 3.8, "target": 100.0},
    "medicine": {"base": 6.5, "target": 65.0},
    "books": {"base": 4.5, "target": 70.0},
}
PRODUCTION = {
    "grower": {"grain": 2.4}, "builder": {"timber": 1.5},
    "maker": {"tools": 0.8, "cloth": 1.0}, "healer": {"medicine": 0.85},
    "scholar": {"books": 0.75}, "merchant": {},
}

def initial_market_state():
    return (
        {g: float(m["target"]) for g, m in GOODS.items()},
        {g: float(m["base"]) for g, m in GOODS.items()},
        1000.0,
    )

def produce(occupation, rng):
    return {g: round(q * rng.uniform(.8, 1.2), 2)
            for g, q in PRODUCTION.get(occupation, {}).items()}

def reprice(stock, current):
    prices = {}
    for good, meta in GOODS.items():
        base, target = float(meta["base"]), float(meta["target"])
        scarcity = min(2.5, max(.5, (target / max(1.0, stock[good])) ** .35))
        equilibrium = base * scarcity
        prices[good] = round(min(base * 2.5, max(base * .5,
            current[good] * .65 + equilibrium * .35)), 2)
    return prices

def validate_market(stock, prices, treasury):
    if set(stock) != set(GOODS) or set(prices) != set(GOODS):
        raise ValueError("Market goods do not match the supported catalogue.")
    values = [*stock.values(), *prices.values(), treasury]
    for value in values:
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value) or value < 0:
            raise ValueError("Market values must be finite and non-negative.")
    for good, price in prices.items():
        base = float(GOODS[good]["base"])
        if not base * .5 <= price <= base * 2.5:
            raise ValueError(f"Price for {good} is outside its allowed bounds.")
