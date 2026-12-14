# Price Radar Kuwait — engineering rules

- Collection code lives in `src/lib/collector/`; adapters are pure parsers + discovery, I/O only in `run.server.ts` — keeps parsing testable offline.
- Prices are stored as integer fils (1 KWD = 1000 fils) — avoids float rounding with 3-decimal KWD.
- Cross-store matching uses valid GTIN only, never name similarity — similar names often differ in size/variant.
- Unchanged observations extend `last_confirmed_at` instead of inserting rows — history rows mean real changes.
- Freshness: data unconfirmed for 36h is STALE (`dedupe.ts`) — single source of truth for UI labels.
- A "was" price is a store claim; a deal is verified only from our own history (`deals.ts`).
- Public DB tables are read-only for anon; only server code with the admin client writes — prices are public, writes are not.
- Scheduled collection hits `/api/public/hooks/collect`, authenticated with the generated cron secret.
- Test fixtures are trimmed real pages, used only in tests; never seed fixture data into the database.
- See docs/ADAPTERS.md for source limitations and adding a store.