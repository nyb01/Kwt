/**
 * Deal verification: a store's "was" price is only a claim. We call a discount "verified" only when
 * our own collected history shows a higher price for the same listing within the lookback window.
 */
export type DealVerdict = "verified" | "claimed_unverified" | "no_discount" | "insufficient_history";
export function verifyDeal(
  current: { priceFils: number; listPriceFils: number | null },
  history: { priceFils: number; collectedAt: string }[],
  now: Date = new Date(),
  lookbackDays = 30,
): DealVerdict {
  const since = now.getTime() - lookbackDays * 86400_000;
  const prior = history.filter((h) => new Date(h.collectedAt).getTime() >= since && h.priceFils > current.priceFils);
  if (prior.length > 0) return "verified";
  if (current.listPriceFils && current.listPriceFils > current.priceFils)
    return history.length > 1 ? "claimed_unverified" : "insufficient_history";
  return "no_discount";
}