/** Shared types for store adapters. Browser-safe (no I/O). */
export type Availability = "in_stock" | "out_of_stock" | "unknown";

/** A product+price exactly as read from a store page, normalised. */
export interface NormalizedListing {
  storeId: string;
  sourceUrl: string;
  sourceSku: string | null;
  gtin: string | null;
  name: string;
  brand: string | null;
  sizeText: string | null;
  imageUrl: string | null;
  category: string | null;
  /** Current selling price in fils (1 KWD = 1000 fils). */
  priceFils: number;
  /** Previous/list price in fils, only when the page shows one higher than the current price. */
  listPriceFils: number | null;
  currency: "KWD";
  availability: Availability;
}

export type FetchText = (url: string) => Promise<{ status: number; text: string }>;

export type ParseResult =
  | { ok: true; listing: NormalizedListing }
  | { ok: false; error: string };

export interface StoreAdapter {
  storeId: string;
  /** Returns candidate product URLs allowed by the store's robots.txt. */
  discover(fetchText: FetchText, limit: number, known: Set<string>): Promise<string[]>;
  /** Parses one product page's HTML. Pure function — testable offline. */
  parseProductPage(html: string, url: string): ParseResult;
}