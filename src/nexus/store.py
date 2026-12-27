"""SQLite persistence with backward-compatible schema migrations."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from .models import Agent, WorldEvent
from .world import World


def _tuplify(value):
    """Convert JSON-decoded lists back to the nested tuples random.setstate expects."""
    return tuple(_tuplify(item) for item in value) if isinstance(value, list) else value


class SQLiteStore:
    SCHEMA_VERSION = 2

    def __init__(self, path: str | Path) -> None:
        self.path = str(path)
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(self.path)
        self.connection.row_factory = sqlite3.Row
        self._initialize()

    def _initialize(self) -> None:
        with self.connection:
            self.connection.executescript("""
                PRAGMA journal_mode=WAL;
                CREATE TABLE IF NOT EXISTS world (
                    id INTEGER PRIMARY KEY CHECK(id=1), seed INTEGER NOT NULL,
                    tick INTEGER NOT NULL, rng_state TEXT
                );
                CREATE TABLE IF NOT EXISTS agents (
                    id INTEGER PRIMARY KEY, name TEXT NOT NULL, occupation TEXT NOT NULL,
                    sociability REAL NOT NULL, ambition REAL NOT NULL, generosity REAL NOT NULL,
                    energy REAL NOT NULL, wealth REAL NOT NULL, wellbeing REAL NOT NULL,
                    goal TEXT NOT NULL, memories TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS relationships (
                    source_id INTEGER NOT NULL, target_id INTEGER NOT NULL, affinity REAL NOT NULL,
                    PRIMARY KEY(source_id, target_id)
                );
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, tick INTEGER NOT NULL, kind TEXT NOT NULL,
                    actor_id INTEGER, target_id INTEGER, description TEXT NOT NULL, value REAL NOT NULL
                );
                CREATE TABLE IF NOT EXISTS schema_meta (
                    key TEXT PRIMARY KEY, value TEXT NOT NULL
                );
            """)
            world_columns = {row["name"] for row in self.connection.execute("PRAGMA table_info(world)")}
            if "rng_state" not in world_columns:
                self.connection.execute("ALTER TABLE world ADD COLUMN rng_state TEXT")
            agent_columns = {row["name"] for row in self.connection.execute("PRAGMA table_info(agents)")}
            if "reputation" not in agent_columns:
                self.connection.execute(
                    "ALTER TABLE agents ADD COLUMN reputation REAL NOT NULL DEFAULT 0")
            self.connection.execute(
                "INSERT INTO schema_meta(key,value) VALUES('version',?) "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                (str(self.SCHEMA_VERSION),))

    def save(self, world: World) -> None:
        rng_state = json.dumps(world.rng.getstate())
        with self.connection:
            self.connection.execute(
                """INSERT INTO world(id,seed,tick,rng_state) VALUES(1,?,?,?)
                   ON CONFLICT(id) DO UPDATE SET seed=excluded.seed,tick=excluded.tick,rng_state=excluded.rng_state""",
                (world.seed, world.tick_count, rng_state))
            self.connection.execute("DELETE FROM agents")
            self.connection.execute("DELETE FROM relationships")
            self.connection.executemany(
                """INSERT INTO agents(
                    id,name,occupation,sociability,ambition,generosity,energy,wealth,
                    wellbeing,goal,memories,reputation
                ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
                [(a.id, a.name, a.occupation, a.sociability, a.ambition, a.generosity,
                  a.energy, a.wealth, a.wellbeing, a.goal, json.dumps(a.memories), a.reputation)
                 for a in world.agents.values()])
            relations = [(a.id, target, affinity) for a in world.agents.values()
                         for target, affinity in a.relationships.items()]
            self.connection.executemany("INSERT INTO relationships VALUES(?,?,?)", relations)
            self.connection.execute("DELETE FROM events")
            self.connection.executemany(
                "INSERT INTO events(tick,kind,actor_id,target_id,description,value) VALUES(?,?,?,?,?,?)",
                [(e.tick, e.kind, e.actor_id, e.target_id, e.description, e.value)
                 for e in world.events])

    def load(self) -> World | None:
        row = self.connection.execute(
            "SELECT seed,tick,rng_state FROM world WHERE id=1").fetchone()
        if row is None:
            return None
        agents = []
        for record in self.connection.execute("SELECT * FROM agents ORDER BY id"):
            agents.append(Agent(
                id=record["id"], name=record["name"], occupation=record["occupation"],
                sociability=record["sociability"], ambition=record["ambition"],
                generosity=record["generosity"], energy=record["energy"],
                wealth=record["wealth"], wellbeing=record["wellbeing"], goal=record["goal"],
                reputation=record["reputation"], memories=json.loads(record["memories"])))
        world = World(agents, seed=row["seed"])
        world.tick_count = row["tick"]
        if row["rng_state"]:
            world.rng.setstate(_tuplify(json.loads(row["rng_state"])))
        for record in self.connection.execute("SELECT * FROM relationships"):
            world.agents[record["source_id"]].relationships[record["target_id"]] = record["affinity"]
        world.events = [
            WorldEvent(r["tick"], r["kind"], r["actor_id"], r["target_id"], r["description"], r["value"])
            for r in self.connection.execute(
                "SELECT tick,kind,actor_id,target_id,description,value FROM events ORDER BY id")]
        return world

    def close(self) -> None:
        self.connection.close()

    def __enter__(self) -> "SQLiteStore":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
