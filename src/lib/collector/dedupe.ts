import type { Availability } from "./types";

export interface ObservationValues {
  priceFils: number;
  listPriceFils: number | null;
  availability: Availability;
}

/**
 * Duplicate-observation rule: when price, list price and availability equal the latest stored
 * observation, we only extend its last_confirmed_at instead of inserting a new history row.
 */
export function isSameObservation(prev: ObservationValues | null, next: ObservationValues): boolean {
  if (!prev) return false;
  return (
    prev.priceFils === next.priceFils &&
    prev.listPriceFils === next.listPriceFils &&
    prev.availability === next.availability
  );
}

/** Data freshness label used across the UI. */
export type Freshness = "live" | "stale";
export const STALE_AFTER_HOURS = 36;
export function freshness(lastConfirmedAt: string | Date, now: Date = new Date()): Freshness {
  const t = new Date(lastConfirmedAt).getTime();
  return now.getTime() - t > STALE_AFTER_HOURS * 3600_000 ? "stale" : "live";
}