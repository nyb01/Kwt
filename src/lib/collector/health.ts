export type CollectionStatus = "success" | "partial" | "failed";

export interface PreviousSourceHealth {
  consecutiveFailures: number;
  lastSuccessAt: string | null;
  lastError: string | null;
}

/** Derive health fields without treating a partial collection as a full success. */
export function getSourceHealthUpdate(
  status: CollectionStatus,
  previous: PreviousSourceHealth,
  now: string,
  error: string | null,
) {
  return {
    state: status === "success" ? "healthy" : status === "partial" ? "degraded" : "error",
    last_attempt_at: now,
    last_success_at: status === "success" ? now : previous.lastSuccessAt,
    last_error: status === "success" ? null : error ?? previous.lastError,
    consecutive_failures:
      status === "success"
        ? 0
        : status === "failed"
          ? previous.consecutiveFailures + 1
          : previous.consecutiveFailures,
    updated_at: now,
  };
}
