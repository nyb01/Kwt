import type { StoreAdapter } from "../types";
import { parseProductJsonLd } from "./common";
import { extractJsonLd } from "../parse";

const SITEMAPS = ["https://www.cityhyper.com/sitemap/products-1", "https://www.cityhyper.com/sitemap/products-2"];
/** Grocery & household scope only. robots.txt allows these paths. */
const ALLOWED_PREFIXES = ["https://www.cityhyper.com/grocery/", "https://www.cityhyper.com/fresh-food/", "https://www.cityhyper.com/home-living/"];

function breadcrumbCategory(html: string): string | null {
  for (const b of extractJsonLd(html)) {
    if (b && typeof b === "object" && (b as Record<string, unknown>)["@type"] === "BreadcrumbList") {
      const items = (b as Record<string, unknown>)["itemListElement"];
      if (Array.isArray(items)) {
        const last = items[items.length - 1] as Record<string, unknown> | undefined;
        if (last && typeof last["name"] === "string") return last["name"];
      }
    }
  }
  return null;
}

export const cityHyperAdapter: StoreAdapter = {
  storeId: "cityhyper",
  async discover(fetchText, limit, known) {
    const out: string[] = [];
    for (const sm of SITEMAPS) {
      const res = await fetchText(sm);
      if (res.status !== 200) throw new Error(`sitemap_http_${res.status}`);
      const re = /<loc>([^<]+)<\/loc>/g;
      let m: RegExpExecArray | null;
      while ((m = re.exec(res.text)) && out.length < limit) {
        const u = m[1] ?? "";
        if (ALLOWED_PREFIXES.some((p) => u.startsWith(p)) && !known.has(u)) out.push(u);
      }
      if (out.length >= limit) break;
    }
    return out;
  },
  parseProductPage(html, url) {
    return parseProductJsonLd(html, url, "cityhyper", { category: breadcrumbCategory(html) });
  },
};