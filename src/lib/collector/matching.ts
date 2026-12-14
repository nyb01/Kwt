/**
 * Product identity safeguards. Cross-store matches are made ONLY on a valid GTIN/EAN barcode.
 * Name similarity is never enough to merge two products — similar names often differ in size or variant.
 */
export function isValidGtin(code: string | null | undefined): code is string {
  if (!code || !/^\d{8}$|^\d{12,14}$/.test(code)) return false;
  if (/^0+$/.test(code)) return false;
  const digits = code.split("").map(Number);
  const check = digits.pop() ?? -1;
  let sum = 0;
  digits.reverse().forEach((d, i) => {
    sum += d * (i % 2 === 0 ? 3 : 1);
  });
  return (10 - (sum % 10)) % 10 === check;
}

/** Normalises to GTIN-14 so EAN-13 and UPC-A of the same item compare equal. */
export function normalizeGtin(code: string | null | undefined): string | null {
  if (!isValidGtin(code)) return null;
  return code.padStart(14, "0");
}

export type MatchDecision =
  | { match: true; method: "gtin" }
  | { match: false; reason: string };

export function decideMatch(a: { gtin: string | null }, b: { gtin: string | null }): MatchDecision {
  const ga = normalizeGtin(a.gtin);
  const gb = normalizeGtin(b.gtin);
  if (!ga || !gb) return { match: false, reason: "missing_or_invalid_gtin" };
  if (ga !== gb) return { match: false, reason: "gtin_differs" };
  return { match: true, method: "gtin" };
}