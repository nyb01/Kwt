import sys

import pytest

from nexus.cli import main
from nexus.store import SQLiteStore
from nexus.world import World


def run_cli(monkeypatch, args, capsys):
    monkeypatch.setattr(sys, "argv", ["nexus", *args])
    main()
    return capsys.readouterr()


def test_factions_command_reports_empty_community_state(tmp_path, monkeypatch, capsys):
    database = str(tmp_path / "world.db")
    with SQLiteStore(database) as store:
        store.save(World.seeded(8, 4))
    result = run_cli(monkeypatch, ["factions", "--db", database], capsys)
    assert "No factions have emerged yet." in result.out


def test_events_limit_zero_prints_no_events(tmp_path, monkeypatch, capsys):
    database = str(tmp_path / "world.db")
    world = World.seeded(8, 4)
    world.run(2)
    with SQLiteStore(database) as store:
        store.save(world)
    result = run_cli(monkeypatch, ["events", "--db", database, "--limit", "0"], capsys)
    assert result.out == ""


def test_events_reject_negative_limit(tmp_path, monkeypatch, capsys):
    database = str(tmp_path / "world.db")
    with SQLiteStore(database) as store:
        store.save(World.seeded(8, 4))
    with pytest.raises(SystemExit, match="--limit must be >= 0"):
        run_cli(monkeypatch, ["events", "--db", database, "--limit", "-1"], capsys)
