import { extractSize, findProductLd, firstImage, firstOffer, normalizeCurrency, parseAvailability, parsePriceToFils, str } from "../parse";
import { normalizeGtin } from "../matching";
import type { ParseResult } from "../types";

/** Shared schema.org Product JSON-LD parser. Adapters add store-specific extras. */
export function parseProductJsonLd(
  html: string,
  url: string,
  storeId: string,
  extra: { gtin?: string | null; category?: string | null } = {},
): ParseResult {
  const p = findProductLd(html);
  if (!p) return { ok: false, error: "no_product_jsonld" };
  const offer = firstOffer(p);
  if (!offer) return { ok: false, error: "no_offer" };
  const currency = normalizeCurrency(offer["priceCurrency"]);
  if (!currency) return { ok: false, error: `unsupported_currency:${String(offer["priceCurrency"])}` };
  const priceFils = parsePriceToFils(offer["price"]);
  if (priceFils === null) return { ok: false, error: "unparseable_price" };
  const name = str(p["name"]);
  if (!name) return { ok: false, error: "missing_name" };
  const ldGtin = typeof p["gtin"] === "string" ? p["gtin"] : typeof p["gtin13"] === "string" ? p["gtin13"] : null;
  const gtin = normalizeGtin(ldGtin) ?? normalizeGtin(extra.gtin ?? null);
  return {
    ok: true,
    listing: {
      storeId,
      sourceUrl: url,
      sourceSku: str(p["sku"]),
      gtin,
      name,
      brand: str(p["brand"]),
      sizeText: extractSize(name),
      imageUrl: firstImage(p["image"]),
      category: extra.category ?? null,
      priceFils,
      listPriceFils: null,
      currency,
      availability: parseAvailability(offer["availability"]),
    },
  };
}

export const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));