"""NEXUS command-line interface."""
from __future__ import annotations
import argparse
from .store import SQLiteStore
from .world import World

def main() -> None:
    p=argparse.ArgumentParser(prog="nexus",description="NEXUS Living Society")
    sub=p.add_subparsers(dest="command",required=True)
    run=sub.add_parser("run"); run.add_argument("--ticks",type=int,default=10); run.add_argument("--agents",type=int,default=100); run.add_argument("--seed",type=int,default=42); run.add_argument("--db",default="data/nexus.db")
    status=sub.add_parser("status"); status.add_argument("--db",default="data/nexus.db")
    events=sub.add_parser("events"); events.add_argument("--db",default="data/nexus.db"); events.add_argument("--limit",type=int,default=20)
    serve=sub.add_parser("serve"); serve.add_argument("--db",default="data/nexus.db"); serve.add_argument("--host",default="127.0.0.1"); serve.add_argument("--port",type=int,default=8765)
    a=p.parse_args()
    if a.command=="serve":
        from .server import serve as start
        start(a.db,a.host,a.port); return
    with SQLiteStore(a.db) as db:
        w=db.load()
        if a.command=="run":
            if a.ticks<0 or a.agents<2: raise SystemExit("--ticks >= 0 and --agents >= 2 required")
            if w is None: w=World.seeded(a.agents,a.seed)
            elif len(w.agents)!=a.agents: raise SystemExit(f"Database has {len(w.agents)} agents; choose matching --agents or another --db.")
            new=w.run(a.ticks); db.save(w); print(f"Advanced {a.ticks} ticks; recorded {len(new)} events."); print(w.summary())
        elif a.command=="status":
            if w is None: raise SystemExit("No saved world. Run nexus run first.")
            print(w.summary())
        elif a.command=="events":
            if w is None: raise SystemExit("No saved world. Run nexus run first.")
            for e in w.events[-max(0,a.limit):]: print(f"[{e.tick:04d}] {e.kind}: {e.description} ({e.value:.2f})")

if __name__=="__main__": main()
