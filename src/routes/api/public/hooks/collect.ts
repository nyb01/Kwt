import { createFileRoute } from "@tanstack/react-router";
import { authenticateCronRequest } from "@/integrations/supabase/cron-auth";

export const Route = createFileRoute("/api/public/hooks/collect")({
  server: {
    handlers: {
      POST: async ({ request }) => {
        const denied = await authenticateCronRequest(request);
        if (denied) return denied;
        const { runCollection } = await import("@/lib/collector/run.server");
        const results: Record<string, unknown> = {};
        for (const id of ["cityhyper", "grandhyper"]) {
          try {
            const r = await runCollection(id, "cron");
            results[id] = { skipped: r.skipped, status: "status" in r ? r.status : null };
          } catch (e) {
            results[id] = { error: e instanceof Error ? e.message : "unknown" };
          }
        }
        return Response.json({ ok: true, results });
      },
    },
  },
});