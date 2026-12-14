# Kuwait Price Radar

An evidence-first price intelligence engine for Kuwait. It collects publicly accessible product listings from supported retailers, records price observations, and compares products only when a valid GTIN is available.

## Current scope

- City Hypermarket and Grand Hyper Kuwait adapters.
- Price values stored as integer fils (1 KWD = 1,000 fils).
- Source URLs and collection timestamps retained with observations.
- Historical price evidence required before a discount is labelled verified.
- Public read access; privileged database writes stay server-side.

## Development

Requires Bun (lockfile: bun.lock) and environment variables documented in `.env.example`.

```sh
bun install
bun run dev
bun run test
bun run lint
bun run build
```

## Environment

Copy `.env.example` to `.env` and supply credentials through your local environment. Never commit `.env`, Supabase service-role keys, cron secrets, or other credentials.

## Data collection

See [docs/ADAPTERS.md](docs/ADAPTERS.md) for supported sources, discovery limits, and responsible collection rules. Collection is intentionally rate-limited and does not bypass login, CAPTCHAs, or access controls.

## Project status

This repository is an active development snapshot, not a production-ready price comparison service. Source coverage, matching quality, scheduled collection, and deployment must be independently verified before public launch.
