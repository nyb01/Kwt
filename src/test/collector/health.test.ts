import { describe, expect, it } from "vitest";
import { getSourceHealthUpdate } from "@/lib/collector/health";

describe("source health updates", () => {
  const previous = {
    consecutiveFailures: 2,
    lastSuccessAt: "2026-12-13T10:00:00.000Z",
    lastError: "previous error",
  };
  const now = "2026-12-14T10:00:00.000Z";

  it("does not promote a partial run to a full success", () => {
    expect(getSourceHealthUpdate("partial", previous, now, "one product failed")).toEqual({
      state: "degraded",
      last_attempt_at: now,
      last_success_at: previous.lastSuccessAt,
      last_error: "one product failed",
      consecutive_failures: 2,
      updated_at: now,
    });
  });

  it("increments consecutive failures only for a failed run", () => {
    expect(getSourceHealthUpdate("failed", previous, now, "all pages failed")).toMatchObject({
      state: "error",
      last_success_at: previous.lastSuccessAt,
      consecutive_failures: 3,
    });
  });

  it("clears errors and resets failures after a full success", () => {
    expect(getSourceHealthUpdate("success", previous, now, null)).toMatchObject({
      state: "healthy",
      last_success_at: now,
      last_error: null,
      consecutive_failures: 0,
    });
  });
});
