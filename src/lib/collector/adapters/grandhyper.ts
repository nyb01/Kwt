import type { StoreAdapter } from "../types";
import { parseProductJsonLd } from "./common";
import { parsePriceToFils } from "../parse";

const HOME = "https://kw.grandhyper.com/kw/en";
const productUrl = (slug: string) => `https://kw.grandhyper.com/kw/en/product/${slug}`;

/** Grand Hyper image filenames are the barcode, e.g. products/6294003597795_1.webp */
function gtinFromImage(html: string): string | null {
  const m = /"image"\s*:\s*"[^"]*\/products\/(\d{8,14})_\d+\.\w+"/.exec(html);
  return m?.[1] ?? null;
}

/**
 * The page's embedded Next.js data carries the regular price ("prices") and the offer price
 * ("specialPrices") for the product whose "model" equals its barcode.
 */
export function grandHyperListPrice(html: string, gtin: string | null): number | null {
  if (!gtin) return null;
  const raw = gtin.replace(/^0+/, "");
  const idx = html.indexOf(`\\"model\\":\\"${raw}\\"`);
  if (idx < 0) return null;
  const block = html.slice(idx, idx + 4000);
  const reg = /\\"prices\\":\[\{(?:\\"id\\":\\"\w+\\",)?\\"price\\":([\d.]+)/.exec(block);
  const sp = /\\"specialPrices\\":\[\{(?:\\"id\\":\\"\w+\\",)?\\"price\\":([\d.]+)/.exec(block);
  if (!reg?.[1] || !sp?.[1]) return null;
  const r = parsePriceToFils(reg[1]);
  const s = parsePriceToFils(sp[1]);
  return r && s && r > s ? r : null;
}

export const grandHyperAdapter: StoreAdapter = {
  storeId: "grandhyper",
  async discover(fetchText, limit, known) {
    const res = await fetchText(HOME);
    if (res.status !== 200) throw new Error(`home_http_${res.status}`);
    const slugs = new Set<string>();
    // Only product objects carry "codAvailable" right before "meta"; category objects also have slugs.
    const re = /codAvailable\\":(?:true|false),\\"meta\\":\{\\"slug\\":\\"([a-z0-9-]+)\\"/g;
    let m: RegExpExecArray | null;
    while ((m = re.exec(res.text))) if (m[1]) slugs.add(m[1]);
    return [...slugs].map(productUrl).filter((u) => !known.has(u)).slice(0, limit);
  },
  parseProductPage(html, url) {
    const r = parseProductJsonLd(html, url, "grandhyper", { gtin: gtinFromImage(html) });
    if (!r.ok) return r;
    const list = grandHyperListPrice(html, r.listing.gtin);
    if (list && list > r.listing.priceFils) r.listing.listPriceFils = list;
    // JSON-LD sku is a placeholder ("1") on this site; do not store it as an identifier.
    r.listing.sourceSku = null;
    return r;
  },
};