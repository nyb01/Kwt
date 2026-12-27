"""NEXUS command-line interface."""
from __future__ import annotations
import argparse
from .store import SQLiteStore

def main():
    parser=argparse.ArgumentParser(prog="nexus",description="NEXUS Living Society")
    sub=parser.add_subparsers(dest="command",required=True)
    run=sub.add_parser("run"); run.add_argument("--ticks",type=int,default=10); run.add_argument("--agents",type=int,default=100); run.add_argument("--seed",type=int,default=42); run.add_argument("--db",default="data/nexus.db")
    status=sub.add_parser("status"); status.add_argument("--db",default="data/nexus.db")
    events=sub.add_parser("events"); events.add_argument("--db",default="data/nexus.db"); events.add_argument("--limit",type=int,default=20)
    factions=sub.add_parser("factions"); factions.add_argument("--db",default="data/nexus.db")
    market=sub.add_parser("market"); market.add_argument("--db",default="data/nexus.db")
    dashboard=sub.add_parser("serve"); dashboard.add_argument("--db",default="data/nexus.db"); dashboard.add_argument("--host",default="127.0.0.1"); dashboard.add_argument("--port",type=int,default=8765)
    args=parser.parse_args()
    if args.command=="serve":
        from .server import serve
        serve(args.db,args.host,args.port); return
    with SQLiteStore(args.db) as db:
        world=db.load()
        if args.command=="run":
            if args.ticks<0 or args.agents<2: raise SystemExit("--ticks >= 0 and --agents >= 2 required")
            if world is None:
                from .world import World
                world=World.seeded(args.agents,args.seed)
            elif len(world.agents)!=args.agents: raise SystemExit(f"Database has {len(world.agents)} agents; choose matching --agents or another --db.")
            new_events=world.run(args.ticks); db.save(world)
            print(f"Advanced {args.ticks} ticks; recorded {len(new_events)} events."); print(world.summary())
        elif args.command=="status":
            if world is None: raise SystemExit("No saved world. Run nexus run first.")
            print(world.summary())
        elif args.command=="factions":
            from .factions import discover_factions
            if world is None: raise SystemExit("No saved world. Run nexus run first.")
            groups=discover_factions(world)
            if not groups: print("No factions have emerged yet.")
            for f in groups: print(f"{f.name} (ID {f.id}) — {len(f.member_ids)} members; cohesion {f.cohesion:.1f}; shared goal: {f.shared_goal}")
        elif args.command=="market":
            if world is None: raise SystemExit("No saved world. Run nexus run first.")
            report=world.market_summary()
            print(f"Tick: {world.tick_count} | Treasury: {report['treasury']:.2f} | Total stock: {report['total_stock']:.2f}")
            print("GOOD       STOCK       PRICE")
            for good in report["stock"]: print(f"{good:<10} {report['stock'][good]:>8.2f}   {report['prices'][good]:>7.2f}")
            print(f"Transactions: {report['transactions']} | Production: {report['production_events']} | Shortages: {report['shortages']}")
        elif args.command=="events":
            if world is None: raise SystemExit("No saved world. Run nexus run first.")
            if args.limit<0: raise SystemExit("--limit must be >= 0")
            for e in (world.events[-args.limit:] if args.limit else []): print(f"[{e.tick:04d}] {e.kind}: {e.description} ({e.value:.2f})")

if __name__=="__main__": main()
