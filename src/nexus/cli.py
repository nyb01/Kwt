"""NEXUS command-line interface."""
from __future__ import annotations
import argparse
from .store import SQLiteStore
from .world import World

def main() -> None:
    parser = argparse.ArgumentParser(prog="nexus", description="NEXUS Living Society")
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run")
    run.add_argument("--ticks", type=int, default=10)
    run.add_argument("--agents", type=int, default=100)
    run.add_argument("--seed", type=int, default=42)
    run.add_argument("--db", default="data/nexus.db")
    status = sub.add_parser("status")
    status.add_argument("--db", default="data/nexus.db")
    events = sub.add_parser("events")
    events.add_argument("--db", default="data/nexus.db")
    events.add_argument("--limit", type=int, default=20)
    factions = sub.add_parser("factions")
    factions.add_argument("--db", default="data/nexus.db")
    dashboard = sub.add_parser("serve")
    dashboard.add_argument("--db", default="data/nexus.db")
    dashboard.add_argument("--host", default="127.0.0.1")
    dashboard.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    if args.command == "serve":
        from .server import serve
        serve(args.db, args.host, args.port)
        return
    with SQLiteStore(args.db) as db:
        world = db.load()
        if args.command == "run":
            if args.ticks < 0 or args.agents < 2:
                raise SystemExit("--ticks >= 0 and --agents >= 2 required")
            if world is None:
                world = World.seeded(args.agents, args.seed)
            elif len(world.agents) != args.agents:
                raise SystemExit(f"Database has {len(world.agents)} agents; choose matching --agents or another --db.")
            new_events = world.run(args.ticks)
            db.save(world)
            print(f"Advanced {args.ticks} ticks; recorded {len(new_events)} events.")
            print(world.summary())
        elif args.command == "status":
            if world is None:
                raise SystemExit("No saved world. Run nexus run first.")
            print(world.summary())
        elif args.command == "factions":
            from .factions import discover_factions
            if world is None:
                raise SystemExit("No saved world. Run nexus run first.")
            groups = discover_factions(world)
            if not groups:
                print("No factions have emerged yet.")
            for faction in groups:
                print(f"{faction.name} (ID {faction.id}) — {len(faction.member_ids)} members; cohesion {faction.cohesion:.1f}; shared goal: {faction.shared_goal}")
        elif args.command == "events":
            if world is None:
                raise SystemExit("No saved world. Run nexus run first.")
            if args.limit < 0:
                raise SystemExit("--limit must be >= 0")
            selected = world.events[-args.limit:] if args.limit else []
            for event in selected:
                print(f"[{event.tick:04d}] {event.kind}: {event.description} ({event.value:.2f})")

if __name__ == "__main__":
    main()
