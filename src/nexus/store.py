"""SQLite persistence with additive schema migrations."""
from __future__ import annotations
import json
import sqlite3
from pathlib import Path
from .economy import initial_market_state, validate_market
from .models import Agent, WorldEvent
from .world import World

def _tuplify(value):
    return tuple(_tuplify(item) for item in value) if isinstance(value, list) else value

class SQLiteStore:
    SCHEMA_VERSION = 3
    def __init__(self, path: str | Path) -> None:
        self.path = str(path)
        if self.path != ":memory:": Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(self.path)
        self.connection.row_factory = sqlite3.Row
        self._initialize()

    def _initialize(self):
        with self.connection:
            self.connection.executescript("""
                PRAGMA journal_mode=WAL;
                CREATE TABLE IF NOT EXISTS world(id INTEGER PRIMARY KEY CHECK(id=1),seed INTEGER NOT NULL,tick INTEGER NOT NULL,rng_state TEXT);
                CREATE TABLE IF NOT EXISTS agents(id INTEGER PRIMARY KEY,name TEXT NOT NULL,occupation TEXT NOT NULL,sociability REAL NOT NULL,ambition REAL NOT NULL,generosity REAL NOT NULL,energy REAL NOT NULL,wealth REAL NOT NULL,wellbeing REAL NOT NULL,goal TEXT NOT NULL,memories TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS relationships(source_id INTEGER NOT NULL,target_id INTEGER NOT NULL,affinity REAL NOT NULL,PRIMARY KEY(source_id,target_id));
                CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY AUTOINCREMENT,tick INTEGER NOT NULL,kind TEXT NOT NULL,actor_id INTEGER,target_id INTEGER,description TEXT NOT NULL,value REAL NOT NULL);
                CREATE TABLE IF NOT EXISTS schema_meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS market_state(id INTEGER PRIMARY KEY CHECK(id=1),stock TEXT NOT NULL,prices TEXT NOT NULL,treasury REAL NOT NULL);
            """)
            wc = {r["name"] for r in self.connection.execute("PRAGMA table_info(world)")}
            if "rng_state" not in wc: self.connection.execute("ALTER TABLE world ADD COLUMN rng_state TEXT")
            ac = {r["name"] for r in self.connection.execute("PRAGMA table_info(agents)")}
            if "reputation" not in ac: self.connection.execute("ALTER TABLE agents ADD COLUMN reputation REAL NOT NULL DEFAULT 0")
            if "inventory" not in ac: self.connection.execute("ALTER TABLE agents ADD COLUMN inventory TEXT NOT NULL DEFAULT '{}'")
            self.connection.execute("INSERT INTO schema_meta(key,value) VALUES('version',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",(str(self.SCHEMA_VERSION),))

    def save(self, world: World):
        validate_market(world.market_stock, world.market_prices, world.market_treasury)
        with self.connection:
            self.connection.execute("""INSERT INTO world(id,seed,tick,rng_state) VALUES(1,?,?,?) ON CONFLICT(id) DO UPDATE SET seed=excluded.seed,tick=excluded.tick,rng_state=excluded.rng_state""",(world.seed,world.tick_count,json.dumps(world.rng.getstate())))
            self.connection.execute("DELETE FROM agents")
            self.connection.execute("DELETE FROM relationships")
            self.connection.executemany("""INSERT INTO agents(id,name,occupation,sociability,ambition,generosity,energy,wealth,wellbeing,goal,memories,reputation,inventory) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",[
                (a.id,a.name,a.occupation,a.sociability,a.ambition,a.generosity,a.energy,a.wealth,a.wellbeing,a.goal,json.dumps(a.memories),a.reputation,json.dumps(a.inventory,sort_keys=True)) for a in world.agents.values()])
            self.connection.executemany("INSERT INTO relationships VALUES(?,?,?)",[(a.id,t,v) for a in world.agents.values() for t,v in a.relationships.items()])
            self.connection.execute("DELETE FROM events")
            self.connection.executemany("INSERT INTO events(tick,kind,actor_id,target_id,description,value) VALUES(?,?,?,?,?,?)",[(e.tick,e.kind,e.actor_id,e.target_id,e.description,e.value) for e in world.events])
            self.connection.execute("""INSERT INTO market_state(id,stock,prices,treasury) VALUES(1,?,?,?) ON CONFLICT(id) DO UPDATE SET stock=excluded.stock,prices=excluded.prices,treasury=excluded.treasury""",(json.dumps(world.market_stock,sort_keys=True),json.dumps(world.market_prices,sort_keys=True),world.market_treasury))

    def load(self):
        row = self.connection.execute("SELECT seed,tick,rng_state FROM world WHERE id=1").fetchone()
        if row is None: return None
        agents = []
        for r in self.connection.execute("SELECT * FROM agents ORDER BY id"):
            agents.append(Agent(id=r["id"],name=r["name"],occupation=r["occupation"],sociability=r["sociability"],ambition=r["ambition"],generosity=r["generosity"],energy=r["energy"],wealth=r["wealth"],wellbeing=r["wellbeing"],goal=r["goal"],reputation=r["reputation"],memories=json.loads(r["memories"]),inventory=json.loads(r["inventory"])))
        world = World(agents,seed=row["seed"])
        world.tick_count = row["tick"]
        if row["rng_state"]: world.rng.setstate(_tuplify(json.loads(row["rng_state"])))
        for r in self.connection.execute("SELECT * FROM relationships"):
            world.agents[r["source_id"]].relationships[r["target_id"]] = r["affinity"]
        world.events = [WorldEvent(r["tick"],r["kind"],r["actor_id"],r["target_id"],r["description"],r["value"]) for r in self.connection.execute("SELECT tick,kind,actor_id,target_id,description,value FROM events ORDER BY id")]
        market = self.connection.execute("SELECT stock,prices,treasury FROM market_state WHERE id=1").fetchone()
        if market:
            world.market_stock=json.loads(market["stock"])
            world.market_prices=json.loads(market["prices"])
            world.market_treasury=market["treasury"]
        validate_market(world.market_stock,world.market_prices,world.market_treasury)
        return world

    def close(self): self.connection.close()
    def __enter__(self): return self
    def __exit__(self,*_): self.close()
