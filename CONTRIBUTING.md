# Contributing to NEXUS

## Development setup

```bash
python -m pip install -e ".[dev]"
pytest
```

## Engineering expectations

- Keep the simulation core deterministic and independent of wall-clock time.
- Use the world's seeded random generator for all simulation randomness.
- Add tests for invariants, edge cases, and save/resume behavior when state changes.
- Make SQLite schema changes additive and include a migration test.
- Keep analysis/reporting code read-only unless state mutation is explicitly part of the feature.
- Do not add network calls or heavyweight model dependencies to the core tick loop.
- Preserve localhost-only dashboard binding unless a separately reviewed security design changes it.

## Pull requests

Describe the behavioral change, persistence impact, performance implications, and tests run. Include a small deterministic scenario that demonstrates new simulation behavior.
