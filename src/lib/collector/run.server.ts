import { adapters } from "./adapters";
import { sleep } from "./adapters/common";
import { isSameObservation } from "./dedupe";
import { getSourceHealthUpdate } from "./health";
import { normalizeGtin } from "./matching";
import type { FetchText, NormalizedListing } from "./types";

const UA = "PriceRadarKuwait/0.1 (+price comparison research; respects robots.txt)";
const REQUEST_GAP_MS = 1500;
const NEW_PER_RUN = 6;
const REFRESH_PER_RUN = 10;
export const RUN_COOLDOWN_MIN = 30;
export const FAILED_RUN_COOLDOWN_MIN = 5;

export const fetchText: FetchText = async (url) => {
  const res = await fetch(url, { headers: { "User-Agent": UA, Accept: "text/html,application/xml" }, redirect: "follow" });
  return { status: res.status, text: await res.text() };
};

type Admin = (typeof import("@/integrations/supabase/client.server"))["supabaseAdmin"];

async function upsertListing(db: Admin, l: NormalizedListing, runId: string) {
  let canonicalId: string | null = null;
  const canonicalGtin = normalizeGtin(l.gtin);
  if (canonicalGtin) {
    const { data: c } = await db.from("canonical_products").select("id").eq("gtin", canonicalGtin).maybeSingle();
    if (c) canonicalId = c.id;
    else {
      const { data: ins, error } = await db
        .from("canonical_products")
        .insert({ gtin: canonicalGtin, name: l.name, brand: l.brand, size_text: l.sizeText })
        .select("id")
        .single();
      if (error) throw new Error(`canonical_insert:${error.message}`);
      canonicalId = ins.id;
    }
  }
  const now = new Date().toISOString();
  const { data: sp, error: spErr } = await db
    .from("source_products")
    .upsert(
      {
        store_id: l.storeId, source_url: l.sourceUrl, source_sku: l.sourceSku, gtin: l.gtin, name: l.name,
        brand: l.brand, size_text: l.sizeText, image_url: l.imageUrl, category: l.category,
        canonical_product_id: canonicalId, match_method: canonicalId ? "gtin" : null, last_seen_at: now,
      },
      { onConflict: "store_id,source_url" },
    )
    .select("id")
    .single();
  if (spErr) throw new Error(`source_product_upsert:${spErr.message}`);

  const { data: last } = await db
    .from("price_observations")
    .select("id, price_fils, list_price_fils, availability")
    .eq("source_product_id", sp.id)
    .order("collected_at", { ascending: false })
    .limit(1)
    .maybeSingle();
  const next = { priceFils: l.priceFils, listPriceFils: l.listPriceFils, availability: l.availability };
  const prev = last
    ? { priceFils: last.price_fils, listPriceFils: last.list_price_fils, availability: last.availability as NormalizedListing["availability"] }
    : null;
  if (last && isSameObservation(prev, next)) {
    await db.from("price_observations").update({ last_confirmed_at: now }).eq("id", last.id);
    return "unchanged" as const;
  }
  const { error } = await db.from("price_observations").insert({
    source_product_id: sp.id, run_id: runId, price_fils: l.priceFils, list_price_fils: l.listPriceFils,
    currency: l.currency, availability: l.availability, source_url: l.sourceUrl, collected_at: now, last_confirmed_at: now,
  });
  if (error) throw new Error(`observation_insert:${error.message}`);
  return "new" as const;
}

/** Runs one polite, small collection batch for a store. Skips when a run happened within the cooldown. */
export async function runCollection(storeId: string, trigger: "manual" | "cron") {
  const adapter = adapters[storeId];
  if (!adapter) throw new Error("unknown_store");
  const { supabaseAdmin: db } = await import("@/integrations/supabase/client.server");

  const since = new Date(Date.now() - RUN_COOLDOWN_MIN * 60_000).toISOString();
  const { data: recent } = await db.from("collection_runs").select("status, started_at").eq("store_id", storeId).gte("started_at", since);
  const failedSince = Date.now() - FAILED_RUN_COOLDOWN_MIN * 60_000;
  const blocking = (recent ?? []).some((r) => r.status !== "failed" || new Date(r.started_at).getTime() >= failedSince);
  if (blocking) return { skipped: true as const, reason: "cooldown" };

  const { data: run, error: runErr } = await db.from("collection_runs").insert({ store_id: storeId, trigger }).select("id").single();
  if (runErr) throw new Error(runErr.message);
  const stats = { pages_attempted: 0, products_ok: 0, products_failed: 0, observations_new: 0, observations_unchanged: 0 };
  const errors: string[] = [];

  try {
    const { data: knownRows } = await db.from("source_products").select("source_url, last_seen_at").eq("store_id", storeId).order("last_seen_at", { ascending: true });
    const known = new Set((knownRows ?? []).map((r) => r.source_url));
    const refresh = (knownRows ?? []).slice(0, REFRESH_PER_RUN).map((r) => r.source_url);
    let fresh: string[] = [];
    try {
      fresh = await adapter.discover(fetchText, NEW_PER_RUN, known);
    } catch (e) {
      errors.push(`discover:${e instanceof Error ? e.message : String(e)}`);
    }
    for (const url of [...refresh, ...fresh]) {
      stats.pages_attempted++;
      try {
        const res = await fetchText(url);
        if (res.status !== 200) throw new Error(`http_${res.status}`);
        const parsed = adapter.parseProductPage(res.text, url);
        if (!parsed.ok) throw new Error(parsed.error);
        const r = await upsertListing(db, parsed.listing, run.id);
        stats.products_ok++;
        if (r === "new") stats.observations_new++;
        else stats.observations_unchanged++;
      } catch (e) {
        stats.products_failed++;
        errors.push(`${url} → ${e instanceof Error ? e.message : String(e)}`);
      }
      await sleep(REQUEST_GAP_MS);
    }
  } catch (e) {
    errors.push(e instanceof Error ? e.message : String(e));
  }

  const status = stats.products_ok === 0 ? "failed" : stats.products_failed > 0 ? "partial" : "success";
  const now = new Date().toISOString();
  await db.from("collection_runs").update({ ...stats, status, finished_at: now, error_summary: errors.slice(0, 10).join("\n") || null }).eq("id", run.id);
  const { data: h } = await db.from("source_health").select("consecutive_failures, last_success_at").eq("store_id", storeId).maybeSingle();
  await db.from("source_health").upsert({
    store_id: storeId,
    ...getSourceHealthUpdate(
      status,
      {
        consecutiveFailures: h?.consecutive_failures ?? 0,
        lastSuccessAt: h?.last_success_at ?? null,
        lastError: null,
      },
      now,
      errors[0] ?? null,
    ),
  });
  // A partial run is useful data, but it is not a fully successful connection check.
  if (status === "success") await db.from("stores").update({ adapter_status: "connected" }).eq("id", storeId);
  return { skipped: false as const, status, ...stats, errors: errors.slice(0, 5) };
}