import type { StoreAdapter } from "../types";
import { cityHyperAdapter } from "./cityhyper";
import { grandHyperAdapter } from "./grandhyper";

/** Register new store adapters here (see docs/ADAPTERS.md). */
export const adapters: Record<string, StoreAdapter> = {
  cityhyper: cityHyperAdapter,
  grandhyper: grandHyperAdapter,
};