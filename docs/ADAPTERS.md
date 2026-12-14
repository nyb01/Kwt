# Store adapters — Price Radar Kuwait

## Verified sources (inspected 2026-12-14)

| Store | Discovery | Product data | Limitations |
|---|---|---|---|
| City Hypermarket (`www.cityhyper.com`; `new.cityhyper.com` serves the same robots/sitemaps) | Public `sitemap/products-1`, `products-2` (~50k URLs). Only `/grocery/`, `/fresh-food/`, `/home-living/` are used. | schema.org `Product` JSON-LD: name, sku, GTIN, brand, image, KWD price, availability; breadcrumb category. | No previous/list price in JSON-LD, so `list_price_fils` stays empty. `/product-search` is disallowed by robots.txt and is not used. |
| Grand Hyper Kuwait (`kw.grandhyper.com`) | No product sitemap. Product slugs are read from the public homepage listings (~50). | schema.org `Product` JSON-LD: name, brand, image, KWD price (offer price), availability. Barcode taken from the image filename; regular price from the page's embedded data block for that barcode. | JSON-LD `sku` is a placeholder (`"1"`), so it is not stored. Discovery is limited to homepage items; category pages / hotDeals (~16 MB) are not used. The embedded-data format is undocumented and may change. |

Neither site requires login for these pages. We never use cart, account, checkout or search endpoints, never bypass CAPTCHAs, and identify ourselves with a descriptive User-Agent.

## Politeness limits
- Max 6 new + 10 refresh product pages per store per run, 1.5 s between requests.
- 30-minute cooldown per store between runs (manual or scheduled).

## Adding a store
1. Check robots.txt and the terms of use; confirm product pages are public.
2. Create `src/lib/collector/adapters/<store>.ts` implementing `StoreAdapter` (`discover`, pure `parseProductPage`). Reuse `parseProductJsonLd` when the site has schema.org JSON-LD.
3. Register it in `adapters/index.ts`, add a `stores` + `source_health` row (adapter_status `candidate`).
4. Save a trimmed real page under `src/test/collector/fixtures/` and add parsing + error tests.
5. Only after a real collection run succeeds does the store become `connected`.