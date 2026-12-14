import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { formatKwd, normalizeCurrency, parsePriceToFils } from "@/lib/collector/parse";
import { decideMatch, isValidGtin, normalizeGtin } from "@/lib/collector/matching";
import { freshness, isSameObservation } from "@/lib/collector/dedupe";
import { cityHyperAdapter } from "@/lib/collector/adapters/cityhyper";
import { grandHyperAdapter } from "@/lib/collector/adapters/grandhyper";

const fx = (n: string) => readFileSync(join(__dirname, "fixtures", n), "utf8");

describe("price parsing", () => {
  it("parses 3-decimal KWD strings to fils", () => {
    expect(parsePriceToFils("2.450")).toBe(2450);
    expect(parsePriceToFils("KWD 1.395")).toBe(1395);
    expect(parsePriceToFils("1,250.500")).toBe(1250500);
    expect(parsePriceToFils("0.75")).toBe(750);
    expect(parsePriceToFils(1.59)).toBe(1590);
    expect(parsePriceToFils("٠٫٧٥٠ د.ك")).toBe(750);
  });
  it("rejects garbage, zero, negative and over-precise prices", () => {
    expect(parsePriceToFils("")).toBeNull();
    expect(parsePriceToFils("free")).toBeNull();
    expect(parsePriceToFils("0.000")).toBeNull();
    expect(parsePriceToFils(-1)).toBeNull();
    expect(parsePriceToFils("1.2345")).toBeNull();
  });
});

describe("currency", () => {
  it("accepts only KWD", () => {
    expect(normalizeCurrency("kwd")).toBe("KWD");
    expect(normalizeCurrency("KD")).toBe("KWD");
    expect(normalizeCurrency("USD")).toBeNull();
  });
  it("formats with 3 decimals", () => {
    expect(formatKwd(2450, "en")).toMatch(/2\.450/);
  });
});

describe("product matching safeguards", () => {
  it("validates GTIN check digits", () => {
    expect(isValidGtin("5027952011187")).toBe(true);
    expect(isValidGtin("5027952011188")).toBe(false);
    expect(isValidGtin("1")).toBe(false);
    expect(isValidGtin("0000000000000")).toBe(false);
  });
  it("matches only on equal valid barcodes", () => {
    expect(decideMatch({ gtin: "5027952011187" }, { gtin: "05027952011187" })).toEqual({ match: true, method: "gtin" });
    expect(decideMatch({ gtin: "5027952011187" }, { gtin: "6294003597795" }).match).toBe(false);
    expect(decideMatch({ gtin: null }, { gtin: null }).match).toBe(false);
    expect(normalizeGtin("bad")).toBeNull();
  });
});

describe("duplicate observations", () => {
  const base = { priceFils: 1000, listPriceFils: null, availability: "in_stock" as const };
  it("treats identical values as duplicate", () => expect(isSameObservation(base, { ...base })).toBe(true));
  it("records any price, list or stock change", () => {
    expect(isSameObservation(base, { ...base, priceFils: 990 })).toBe(false);
    expect(isSameObservation(base, { ...base, listPriceFils: 1200 })).toBe(false);
    expect(isSameObservation(base, { ...base, availability: "out_of_stock" })).toBe(false);
    expect(isSameObservation(null, base)).toBe(false);
  });
  it("marks data older than 36h as stale", () => {
    const now = new Date("2026-12-14T12:00:00Z");
    expect(freshness("2026-12-14T00:00:00Z", now)).toBe("live");
    expect(freshness("2026-12-12T00:00:00Z", now)).toBe("stale");
  });
});

describe("adapters (real-page fixtures)", () => {
  it("City Hyper: reads JSON-LD product", () => {
    const r = cityHyperAdapter.parseProductPage(fx("cityhyper-product.html"), "https://www.cityhyper.com/grocery/x/");
    expect(r.ok).toBe(true);
    if (!r.ok) return;
    expect(r.listing.priceFils).toBe(2450);
    expect(r.listing.currency).toBe("KWD");
    expect(r.listing.gtin).toBe("05027952011187");
    expect(r.listing.availability).toBe("in_stock");
  });
  it("Grand Hyper: reads offer price, regular price and barcode", () => {
    const r = grandHyperAdapter.parseProductPage(fx("grandhyper-product.html"), "https://kw.grandhyper.com/kw/en/product/x");
    expect(r.ok).toBe(true);
    if (!r.ok) return;
    expect(r.listing.priceFils).toBe(1395);
    expect(r.listing.listPriceFils).toBe(1590);
    expect(r.listing.gtin).toBe("06294003597795");
    expect(r.listing.sourceSku).toBeNull();
  });
  it("source errors: reports a reason instead of inventing data", () => {
    expect(cityHyperAdapter.parseProductPage("<html>login required</html>", "u")).toEqual({ ok: false, error: "no_product_jsonld" });
    const usd = fx("cityhyper-product.html").replace('"priceCurrency":"KWD"', '"priceCurrency":"USD"');
    expect(cityHyperAdapter.parseProductPage(usd, "u")).toEqual({ ok: false, error: "unsupported_currency:USD" });
    const noPrice = fx("cityhyper-product.html").replace('"price":"2.450"', '"price":""');
    expect(cityHyperAdapter.parseProductPage(noPrice, "u")).toEqual({ ok: false, error: "unparseable_price" });
  });
  it("discovery failure throws a clear error", async () => {
    await expect(cityHyperAdapter.discover(async () => ({ status: 403, text: "" }), 5, new Set())).rejects.toThrow("sitemap_http_403");
  });
});

import { verifyDeal } from "@/lib/collector/deals";
describe("deal verification", () => {
  const now = new Date("2026-12-14T00:00:00Z");
  it("verified only when our history saw a higher price", () => {
    expect(verifyDeal({ priceFils: 900, listPriceFils: 1200 }, [{ priceFils: 1100, collectedAt: "2026-12-01T00:00:00Z" }, { priceFils: 900, collectedAt: "2026-12-13T00:00:00Z" }], now)).toBe("verified");
  });
  it("a store 'was' price alone is not proof", () => {
    expect(verifyDeal({ priceFils: 900, listPriceFils: 1200 }, [{ priceFils: 900, collectedAt: "2026-12-13T00:00:00Z" }], now)).toBe("insufficient_history");
    expect(verifyDeal({ priceFils: 900, listPriceFils: 1200 }, [{ priceFils: 900, collectedAt: "2026-12-01T00:00:00Z" }, { priceFils: 900, collectedAt: "2026-12-13T00:00:00Z" }], now)).toBe("claimed_unverified");
  });
  it("ignores higher prices older than the lookback", () => {
    expect(verifyDeal({ priceFils: 900, listPriceFils: null }, [{ priceFils: 1500, collectedAt: "2026-09-01T00:00:00Z" }], now)).toBe("no_discount");
  });
});

describe("Grand Hyper discovery", () => {
  it("keeps product slugs and skips category slugs", async () => {
    const page = String.raw`{\"slug\":\"bakery-products-kuwait\"} {\"codAvailable\":true,\"meta\":{\"slug\":\"red-onion-1kg-kuwait\"}}`;
    const urls = await grandHyperAdapter.discover(async () => ({ status: 200, text: page }), 10, new Set());
    expect(urls).toEqual(["https://kw.grandhyper.com/kw/en/product/red-onion-1kg-kuwait"]);
  });
});