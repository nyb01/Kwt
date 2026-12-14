import type { Availability } from "./types";

/**
 * Parses a price string into integer fils (KWD has 3 decimals).
 * Accepts "2.450", "KWD 1.395", "1,250.500", "د.ك 0.750", numbers. Returns null when unparseable,
 * negative, or zero — a zero price is treated as a parse failure, never a real price.
 */
export function parsePriceToFils(input: unknown): number | null {
  if (typeof input === "number") {
    if (!Number.isFinite(input) || input <= 0) return null;
    return Math.round(input * 1000);
  }
  if (typeof input !== "string") return null;
  const arabicDigits = "٠١٢٣٤٥٦٧٨٩";
  let s = input.replace(/[٠-٩]/g, (d) => String(arabicDigits.indexOf(d))).replace(/٫/g, ".");
  s = s.replace(/KWD|KD|د\.ك\.?|دينار/gi, "").replace(/\s/g, "");
  if (!/^\d{1,3}(,\d{3})*(\.\d+)?$|^\d+(\.\d+)?$/.test(s)) return null;
  s = s.replace(/,/g, "");
  const [whole = "", frac = ""] = s.split(".");
  if (frac.length > 3) return null;
  const fils = Number(whole) * 1000 + Number(frac.padEnd(3, "0") || "0");
  return fils > 0 ? fils : null;
}

/** Normalises a currency code; only KWD is accepted in this milestone. */
export function normalizeCurrency(input: unknown): "KWD" | null {
  if (typeof input !== "string") return null;
  const c = input.trim().toUpperCase();
  if (c === "KWD" || c === "KD" || input.trim() === "د.ك" || input.trim() === "د.ك.") return "KWD";
  return null;
}

/** Formats fils as Kuwaiti Dinar with 3 decimals. */
export function formatKwd(fils: number, locale: "ar" | "en" = "ar"): string {
  return new Intl.NumberFormat(locale === "ar" ? "ar-KW" : "en-KW", {
    style: "currency",
    currency: "KWD",
    minimumFractionDigits: 3,
    maximumFractionDigits: 3,
  }).format(fils / 1000);
}

export function parseAvailability(input: unknown): Availability {
  if (typeof input !== "string") return "unknown";
  if (/InStock|LimitedAvailability/i.test(input)) return "in_stock";
  if (/OutOfStock|SoldOut|Discontinued/i.test(input)) return "out_of_stock";
  return "unknown";
}

/** Extracts all JSON-LD blocks from HTML, ignoring malformed ones. */
export function extractJsonLd(html: string): unknown[] {
  const out: unknown[] = [];
  const re = /<script[^>]*type=["']application\/ld\+json["'][^>]*>([\s\S]*?)<\/script>/gi;
  let m: RegExpExecArray | null;
  while ((m = re.exec(html))) {
    try {
      const v: unknown = JSON.parse(m[1] ?? "");
      if (Array.isArray(v)) out.push(...v);
      else out.push(v);
    } catch {
      /* skip malformed block */
    }
  }
  return out;
}

export type JsonObj = Record<string, unknown>;
const isObj = (v: unknown): v is JsonObj => typeof v === "object" && v !== null && !Array.isArray(v);

export function findProductLd(html: string): JsonObj | null {
  for (const b of extractJsonLd(html)) {
    if (isObj(b) && b["@type"] === "Product") return b;
  }
  return null;
}

export function firstOffer(p: JsonObj): JsonObj | null {
  const o = p["offers"];
  if (Array.isArray(o)) return isObj(o[0]) ? o[0] : null;
  return isObj(o) ? o : null;
}

export function str(v: unknown): string | null {
  if (typeof v === "string" && v.trim()) return v.trim();
  if (isObj(v) && typeof v["name"] === "string") return v["name"].trim() || null;
  return null;
}

export function firstImage(v: unknown): string | null {
  if (Array.isArray(v)) return typeof v[0] === "string" ? v[0] : null;
  return typeof v === "string" ? v : null;
}

/** Pulls a pack size like "550G", "1.5 L", "24 x 20g" from a product name. */
export function extractSize(name: string): string | null {
  const m = /(\d+\s*[x×]\s*,?\s*)?\d+(?:\.\d+)?\s*(kg|g|gm|ml|l|ltr|pcs|pc|s)\b/i.exec(name);
  return m ? m[0].replace(/\s+/g, " ").trim() : null;
}