import { createServerFn } from "@tanstack/react-start";
import { z } from "zod";

async function db() {
  const { supabase } = await import("@/integrations/supabase/client");
  return supabase;
}

export const getOverview = createServerFn({ method: "GET" }).handler(async () => {
  const s = await db();
  const [stores, health, runs, sp, obs, canon] = await Promise.all([
    s.from("stores").select("id, name_en, name_ar, base_url, adapter_status, notes").order("id"),
    s.from("source_health").select("*"),
    s.from("collection_runs").select("*").order("started_at", { ascending: false }).limit(10),
    s.from("source_products").select("id", { count: "exact", head: true }),
    s.from("price_observations").select("id", { count: "exact", head: true }),
    s.from("source_products").select("canonical_product_id").not("canonical_product_id", "is", null),
  ]);
  if (stores.error) throw new Error(stores.error.message);
  const byCanon = new Map<string, number>();
  for (const r of canon.data ?? []) if (r.canonical_product_id) byCanon.set(r.canonical_product_id, (byCanon.get(r.canonical_product_id) ?? 0) + 1);
  return {
    stores: stores.data ?? [],
    health: health.data ?? [],
    runs: runs.data ?? [],
    counts: {
      sourceProducts: sp.count ?? 0,
      observations: obs.count ?? 0,
      crossStoreMatches: [...byCanon.values()].filter((n) => n > 1).length,
    },
  };
});

export const searchProducts = createServerFn({ method: "GET" })
  .inputValidator((d) => z.object({ q: z.string().max(100) }).parse(d))
  .handler(async ({ data }) => {
    const s = await db();
    let q = s
      .from("source_products")
      .select("id, store_id, name, brand, size_text, gtin, image_url, source_url, canonical_product_id, category, price_observations(price_fils, list_price_fils, availability, collected_at, last_confirmed_at, currency)")
      .order("last_seen_at", { ascending: false })
      .order("collected_at", { referencedTable: "price_observations", ascending: false })
      .limit(60);
    const term = data.q.trim().replace(/[%,()]/g, "");
    if (term) q = q.or(`name.ilike.%${term}%,gtin.ilike.%${term}%`);
    const { data: rows, error } = await q;
    if (error) throw new Error(error.message);
    return (rows ?? []).map((r) => ({
      ...r,
      history: r.price_observations.map((o) => ({ priceFils: o.price_fils, collectedAt: o.collected_at })),
      latest: r.price_observations[0] ?? null,
    }));
  });

export const triggerCollection = createServerFn({ method: "POST" })
  .inputValidator((d) => z.object({ storeId: z.enum(["cityhyper", "grandhyper"]) }).parse(d))
  .handler(async ({ data }) => {
    const { runCollection } = await import("./collector/run.server");
    try {
      return await runCollection(data.storeId, "manual");
    } catch (e) {
      console.error("collection failed", e);
      return { skipped: false as const, status: "failed", errors: [e instanceof Error ? e.message : "unknown"] };
    }
  });