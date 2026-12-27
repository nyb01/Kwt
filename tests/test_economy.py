from nexus.economy import GOODS, initial_market_state, reprice, validate_market
from nexus.store import SQLiteStore
from nexus.world import World
import pytest

def test_occupation_work_produces_goods():
    world=World.seeded(6,8); emitted=[]
    for a in world.agents.values(): world._work(a,emitted)
    assert world.agents[0].inventory["grain"]>0
    assert world.agents[1].inventory["timber"]>0
    assert world.agents[3].inventory["tools"]>0
    assert any(e.kind=="production" for e in emitted)

def test_market_transaction_conserves_cash():
    world=World.seeded(30,99); agent=world.agents[0]
    total=round(agent.wealth+world.market_treasury,2)
    world._market_trade(agent,[])
    assert round(agent.wealth+world.market_treasury,2)==total

def test_prices_respond_to_scarcity_and_stay_bounded():
    stock,prices,treasury=initial_market_state(); stock["grain"]=1
    updated=reprice(stock,prices)
    assert updated["grain"]>prices["grain"]
    assert 1<=updated["grain"]<=5
    validate_market(stock,updated,treasury)

def test_invalid_market_state_is_rejected():
    stock,prices,treasury=initial_market_state(); stock["grain"]=-1
    with pytest.raises(ValueError): validate_market(stock,prices,treasury)

def test_market_inventory_and_rng_resume_exactly():
    whole=World.seeded(36,20261227); whole.run(24)
    split=World.seeded(36,20261227); split.run(9)
    with SQLiteStore(":memory:") as db:
        db.save(split); resumed=db.load(); resumed.run(15)
    assert resumed.summary()==whole.summary()
    assert resumed.market_summary()==whole.market_summary()
    assert resumed.events==whole.events
    assert resumed.market_stock==whole.market_stock
    assert resumed.market_prices==whole.market_prices
    assert resumed.agents==whole.agents

def test_old_schema_gets_default_market_and_empty_inventory():
    import sqlite3
    conn=sqlite3.connect(":memory:")
    conn.executescript("""
      CREATE TABLE world(id INTEGER PRIMARY KEY CHECK(id=1),seed INTEGER NOT NULL,tick INTEGER NOT NULL,rng_state TEXT);
      CREATE TABLE agents(id INTEGER PRIMARY KEY,name TEXT NOT NULL,occupation TEXT NOT NULL,sociability REAL NOT NULL,ambition REAL NOT NULL,generosity REAL NOT NULL,energy REAL NOT NULL,wealth REAL NOT NULL,wellbeing REAL NOT NULL,goal TEXT NOT NULL,memories TEXT NOT NULL,reputation REAL NOT NULL DEFAULT 0);
      CREATE TABLE relationships(source_id INTEGER NOT NULL,target_id INTEGER NOT NULL,affinity REAL NOT NULL,PRIMARY KEY(source_id,target_id));
      CREATE TABLE events(id INTEGER PRIMARY KEY AUTOINCREMENT,tick INTEGER NOT NULL,kind TEXT NOT NULL,actor_id INTEGER,target_id INTEGER,description TEXT NOT NULL,value REAL NOT NULL);
      INSERT INTO world VALUES(1,12,4,NULL);
      INSERT INTO agents VALUES(0,'Ari-000','grower',.5,.5,.5,80,20,60,'create','[]',0);
      INSERT INTO agents VALUES(1,'Mira-001','builder',.5,.5,.5,80,20,60,'create','[]',0);
    """)
    db=SQLiteStore(":memory:"); db.connection.close(); db.connection=conn; db.connection.row_factory=sqlite3.Row; db._initialize()
    loaded=db.load()
    assert loaded.tick_count==4
    assert loaded.agents[0].inventory=={}
    assert loaded.market_stock["grain"]==GOODS["grain"]["target"]
    db.close()
