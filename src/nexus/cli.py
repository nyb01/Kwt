"""NEXUS command-line interface."""
from __future__ import annotations
import argparse
from .store import SQLiteStore
from .world import World

def main() -> None:
    parser = argparse.ArgumentParser(prog="nexus", description="NEXUS Living Society")
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="create or advance a simulation")
    run.add_argument("--ticks", type=int, default=10)
    run.add_argument("--agents", type=int, default=100)
    run.add_argument("--seed", type=int, default=42)
    run.add_argument("--db", default="data/nexus.db")
    status = sub.add_parser("status", help="show saved world statistics")
    status.add_argument("--db", default="data/nexus.db")
    events = sub.add_parser("events", help="show recent events")
    events.add_argument("--db", default="data/nexus.db")
    events.add_argument("--limit", type=int, default=20)
    serve = sub.add_parser("serve", help="start the local web dashboard")
    serve.add_argument("--db", default="data/nexus.db")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()

    if args.command == "serve":
        from .server import serve as run_server
        run_server(args.db, args.host, args.port)
        return

    with SQLiteStore(args.db) as store:
        world = store.load()
        if args.command == "run":
            if args.ticks < 0 or args.agents < 2:
                raise SystemExit("--ticks must be >= 0 and --agents >= 2")
            if world is None:
                world = World.seeded(args.agents, args.seed)
            elif len(world.agents) != args.agents:
                raise SystemExit(f"Database contains {len(world.agents)} agents; use that population or another --db.")
            new_events = world.run(args.ticks)
            store.save(world)
            print(f"Advanced {args.ticks} ticks; recorded {len(new_events)} new events.")
            print(world.summary())
        elif args.command == "status":
            if world is None:
                raise SystemExit("No saved world. Run 'nexus run' first.")
            print(world.summary())
        elif args.command == "events":
            if world is None:
                raise SystemExit("No saved world. Run 'nexus run' first.")
            for event in world.events[-max(0, args.limit):]:
                print(f"[{event.tick:04d}] {event.kind}: {event.description} ({event.value:.2f})")

if __name__ == "__main__":
    main()
