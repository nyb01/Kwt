import { createFileRoute, Link } from "@tanstack/react-router";
import { queryOptions, useMutation, useQueryClient, useSuspenseQuery } from "@tanstack/react-query";
import { useServerFn } from "@tanstack/react-start";
import { useEffect, useState, type ReactNode } from "react";
import { z } from "zod";
import { toast } from "sonner";
import { Activity, AlertTriangle, BellRing, Radar, RefreshCw, Search, ShieldCheck, Store } from "lucide-react";
import { getOverview, searchProducts, triggerCollection } from "@/lib/dashboard.functions";
import { formatKwd } from "@/lib/collector/parse";
import { freshness } from "@/lib/collector/dedupe";
import { verifyDeal, type DealVerdict } from "@/lib/collector/deals";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

const overviewQ = queryOptions({ queryKey: ["overview"], queryFn: () => getOverview() });
const searchQ = (q: string) => queryOptions({ queryKey: ["search", q], queryFn: () => searchProducts({ data: { q } }) });

export const Route = createFileRoute("/")({
  validateSearch: z.object({ q: z.string().default("").catch("") }),
  loaderDeps: ({ search }) => ({ q: search.q }),
  loader: async ({ context, deps }) => {
    await Promise.all([context.queryClient.ensureQueryData(overviewQ), context.queryClient.ensureQueryData(searchQ(deps.q))]);
  },
  head: () => ({
    meta: [
      { title: "رادار الأسعار الكويت — لوحة الأسعار الحقيقية | Price Radar Kuwait" },
      { name: "description", content: "Source-verified grocery and household prices from City Hyper and Grand Hyper Kuwait, with honest freshness labels." },
      { property: "og:title", content: "Price Radar Kuwait — real price dashboard" },
      { property: "og:description", content: "Source-verified grocery prices from Kuwait stores, in KWD, with clear live/stale status." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary" },
    ],
  }),
  errorComponent: ({ error }) => (
    <div className="p-10 text-center">
      <p className="font-semibold">تعذر تحميل اللوحة · Dashboard failed to load</p>
      <p className="text-sm text-muted-foreground">{error instanceof Error ? error.message : ""}</p>
    </div>
  ),
  notFoundComponent: () => <div className="p-10 text-center">غير موجود · Not found</div>,
  component: Dashboard,
});

type Status = "live" | "stale" | "sample" | "error" | "unconnected";
const STATUS: Record<Status, { ar: string; en: string; cls: string }> = {
  live: { ar: "مباشر", en: "LIVE", cls: "bg-live text-live-foreground" },
  stale: { ar: "قديم", en: "STALE", cls: "bg-stale text-stale-foreground" },
  sample: { ar: "عينة", en: "SAMPLE/DEMO", cls: "bg-sample text-sample-foreground" },
  error: { ar: "خطأ في المصدر", en: "SOURCE ERROR", cls: "bg-destructive text-destructive-foreground" },
  unconnected: { ar: "غير متصل", en: "NOT CONNECTED", cls: "bg-muted text-muted-foreground border border-dashed" },
};
function StatusBadge({ s }: { s: Status }) {
  const v = STATUS[s];
  return (
    <span className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-semibold ${v.cls}`}>
      {v.ar} <span className="font-mono text-[10px] opacity-80">{v.en}</span>
    </span>
  );
}

const DEAL: Record<DealVerdict, { ar: string; en: string; cls: string }> = {
  verified: { ar: "تخفيض مؤكد من سجلنا", en: "Verified by our history", cls: "text-live" },
  claimed_unverified: { ar: "تخفيض مُعلن، غير مؤكد", en: "Store claim, not confirmed", cls: "text-stale-foreground" },
  insufficient_history: { ar: "سعر سابق مُعلن — سجل غير كافٍ", en: "Claimed; not enough history", cls: "text-muted-foreground" },
  no_discount: { ar: "لا يوجد تخفيض", en: "No discount", cls: "text-muted-foreground" },
};

function Section({ title, en, icon, children, extra }: { title: string; en: string; icon: ReactNode; children: ReactNode; extra?: ReactNode }) {
  return (
    <section className="rounded-2xl border bg-card p-5 shadow-xs">
      <div className="mb-4 grid grid-cols-[minmax(0,1fr)_auto] items-center gap-3">
        <h2 className="flex min-w-0 items-center gap-2 text-lg font-bold">
          <span className="shrink-0 text-primary">{icon}</span>
          <span className="truncate">{title}</span>
          <span className="truncate text-xs font-normal text-muted-foreground">{en}</span>
        </h2>
        {extra}
      </div>
      {children}
    </section>
  );
}

const dt = (s: string | null | undefined) => (s ? new Date(s).toLocaleString("ar-KW", { dateStyle: "medium", timeStyle: "short", timeZone: "Asia/Kuwait" }) : "—");

function Dashboard() {
  const { q } = Route.useSearch();
  const { data: ov } = useSuspenseQuery(overviewQ);
  const { data: rows } = useSuspenseQuery(searchQ(q));
  const navigate = Route.useNavigate();
  const [term, setTerm] = useState(q);
  const [hydrated, setHydrated] = useState(false);
  useEffect(() => setHydrated(true), []);
  const qc = useQueryClient();
  const collect = useServerFn(triggerCollection);
  const mut = useMutation({
    mutationFn: (storeId: "cityhyper" | "grandhyper") => collect({ data: { storeId } }),
    onSuccess: (r) => {
      if (r.skipped) toast.info("تم التجميع مؤخراً — انتظر ٣٠ دقيقة بين الدفعات · Cooldown active");
      else toast.success(`اكتملت الدفعة: ${r.status}`);
      void qc.invalidateQueries();
    },
    onError: () => toast.error("فشل التجميع · Collection failed"),
  });

  const healthOf = (id: string) => ov.health.find((h) => h.store_id === id);
  const storeName = (id: string) => ov.stores.find((s) => s.id === id)?.name_ar ?? id;

  // Group by canonical product (barcode match) for comparison.
  const groups = new Map<string, typeof rows>();
  for (const r of rows) {
    const k = r.canonical_product_id ?? `solo:${r.id}`;
    groups.set(k, [...(groups.get(k) ?? []), r]);
  }

  return (
    <div className="min-h-screen">
      <header className="bg-ink text-ink-foreground">
        <div className="mx-auto flex max-w-7xl flex-col gap-4 px-4 py-6 sm:flex-row sm:items-end sm:justify-between">
          <div className="flex items-center gap-3">
            <div className="grid size-12 shrink-0 place-items-center rounded-xl bg-primary text-primary-foreground"><Radar /></div>
            <div className="min-w-0">
              <h1 className="text-2xl font-bold">رادار الأسعار الكويت</h1>
              <p className="text-sm opacity-75">Price Radar Kuwait · بقالة ومستلزمات منزلية · أسعار حقيقية من المصدر فقط</p>
            </div>
          </div>
          <div className="flex flex-wrap gap-2 text-xs">
            {(Object.keys(STATUS) as Status[]).map((s) => <StatusBadge key={s} s={s} />)}
          </div>
        </div>
      </header>

      <main data-hydrated={hydrated ? "yes" : "no"} className="mx-auto grid max-w-7xl gap-5 px-4 py-6">
        <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
          <Metric label="منتجات مجمعة" en="Collected listings" v={ov.counts.sourceProducts} />
          <Metric label="ملاحظات أسعار" en="Price observations" v={ov.counts.observations} />
          <Metric label="مطابقات بين المتاجر" en="Barcode matches across stores" v={ov.counts.crossStoreMatches} />
          <Metric label="مصادر متصلة" en="Connected sources" v={`${ov.stores.filter((s) => s.adapter_status === "connected").length} / ${ov.stores.length}`} />
        </div>

        <Section title="صحة المصادر" en="Source health" icon={<Activity className="size-5" />}>
          <div className="grid gap-3 md:grid-cols-2">
            {ov.stores.map((s) => {
              const h = healthOf(s.id);
              const st: Status = !h || h.state === "unconnected" ? "unconnected" : h.state === "error" ? "error" : h.last_success_at && freshness(h.last_success_at) === "live" ? "live" : "stale";
              return (
                <div key={s.id} className="rounded-xl border p-4">
                  <div className="grid grid-cols-[minmax(0,1fr)_auto] items-start gap-2">
                    <div className="min-w-0">
                      <p className="flex items-center gap-2 font-semibold"><Store className="size-4 shrink-0" /><span className="truncate">{s.name_ar}</span></p>
                      <p className="truncate text-xs text-muted-foreground" dir="ltr">{s.name_en} · {s.base_url}</p>
                    </div>
                    <StatusBadge s={st} />
                  </div>
                  <dl className="mt-3 grid grid-cols-2 gap-1 text-xs">
                    <dt className="text-muted-foreground">آخر نجاح</dt><dd>{dt(h?.last_success_at)}</dd>
                    <dt className="text-muted-foreground">آخر محاولة</dt><dd>{dt(h?.last_attempt_at)}</dd>
                    <dt className="text-muted-foreground">إخفاقات متتالية</dt><dd>{h?.consecutive_failures ?? 0}</dd>
                  </dl>
                  {h?.last_error && <p className="mt-2 line-clamp-2 rounded bg-muted p-2 font-mono text-[11px]" dir="ltr">{h.last_error}</p>}
                  <p className="mt-2 text-xs text-muted-foreground">{s.notes}</p>
                  <Button size="sm" variant="outline" className="mt-3" disabled={mut.isPending} onClick={() => mut.mutate(s.id as "cityhyper" | "grandhyper")}>
                    <RefreshCw className={`size-4 ${mut.isPending && mut.variables === s.id ? "animate-spin" : ""}`} />
                    تجميع دفعة صغيرة الآن <span className="text-[10px] opacity-70">Collect batch</span>
                  </Button>
                </div>
              );
            })}
          </div>
          {ov.runs.length > 0 && (
            <div className="mt-4 overflow-x-auto">
              <table className="w-full text-xs">
                <thead className="text-muted-foreground"><tr className="text-start"><th className="p-1 text-start">المتجر</th><th className="p-1 text-start">البداية</th><th className="p-1 text-start">الحالة</th><th className="p-1 text-start">ناجح/فاشل</th><th className="p-1 text-start">جديد/بلا تغيير</th></tr></thead>
                <tbody>{ov.runs.map((r) => (
                  <tr key={r.id} className="border-t"><td className="p-1">{storeName(r.store_id)}</td><td className="p-1">{dt(r.started_at)}</td><td className="p-1 font-mono">{r.status}</td><td className="p-1">{r.products_ok}/{r.products_failed}</td><td className="p-1">{r.observations_new}/{r.observations_unchanged}</td></tr>
                ))}</tbody>
              </table>
            </div>
          )}
        </Section>

        <Section title="البحث والمقارنة" en="Product search & comparison" icon={<Search className="size-5" />}>
          <form className="mb-4 flex gap-2" onSubmit={(e) => { e.preventDefault(); void navigate({ to: ".", search: { q: term } }); }}>
            <Input value={term} onChange={(e) => setTerm(e.target.value)} placeholder="ابحث بالاسم أو الباركود · Search name or barcode" aria-label="بحث" />
            <Button type="submit">بحث</Button>
          </form>
          {rows.length === 0 ? (
            <div className="rounded-xl border border-dashed p-8 text-center text-sm text-muted-foreground">
              {q ? "لا توجد نتائج مجمعة لهذا البحث." : "لا توجد بيانات أسعار بعد. شغّل دفعة تجميع من قسم صحة المصادر — لا نعرض أي أسعار غير مجمعة من المتجر."}
              <p className="mt-1 text-xs">No collected data yet — nothing is shown that was not read from a store page.</p>
            </div>
          ) : (
            <div className="grid gap-3">
              {[...groups.entries()].map(([k, items]) => (
                <div key={k} className="rounded-xl border p-3">
                  {items.length > 1 && <p className="mb-2 text-xs font-semibold text-primary">مطابق بالباركود في {items.length} متاجر · Barcode-matched</p>}
                  <div className="grid gap-2">
                    {items.map((r) => {
                      const l = r.latest;
                      const st: Status = l ? freshness(l.last_confirmed_at) : "error";
                      const verdict = l ? verifyDeal({ priceFils: l.price_fils, listPriceFils: l.list_price_fils }, r.history) : null;
                      return (
                        <div key={r.id} className="grid grid-cols-[auto_minmax(0,1fr)] gap-3 sm:grid-cols-[auto_minmax(0,1fr)_auto]">
                          {r.image_url ? <img src={r.image_url} alt="" loading="lazy" className="size-14 shrink-0 rounded-lg border bg-background object-contain" /> : <div className="size-14 rounded-lg bg-muted" />}
                          <div className="min-w-0">
                            <p className="truncate font-medium" dir="auto">{r.name}</p>
                            <p className="truncate text-xs text-muted-foreground">{storeName(r.store_id)} · {r.size_text ?? "—"} · <span dir="ltr" className="font-mono">{r.gtin ?? "no barcode"}</span></p>
                            <p className="text-xs">
                              <a href={r.source_url} target="_blank" rel="noreferrer" className="text-primary underline">المصدر</a>
                              {" · "}جُمع {dt(l?.collected_at)} · تأكيد {dt(l?.last_confirmed_at)}
                              {l && <> · {l.availability === "in_stock" ? "متوفر" : l.availability === "out_of_stock" ? "غير متوفر" : "التوفر غير معروف"}</>}
                            </p>
                            {verdict && verdict !== "no_discount" && <p className={`text-xs font-semibold ${DEAL[verdict].cls}`}><ShieldCheck className="inline size-3" /> {DEAL[verdict].ar} <span className="font-normal opacity-70">{DEAL[verdict].en}</span></p>}
                            {r.history.length > 1 && (
                              <p className="text-[11px] text-muted-foreground">السجل · History: {r.history.slice(0, 6).map((h) => formatKwd(h.priceFils)).join(" ← ")}</p>
                            )}
                          </div>
                          <div className="col-span-2 flex items-center gap-2 sm:col-span-1 sm:flex-col sm:items-end">
                            <StatusBadge s={st} />
                            {l && <span className="text-lg font-bold">{formatKwd(l.price_fils)}</span>}
                            {l?.list_price_fils && <span className="text-xs text-muted-foreground line-through">{formatKwd(l.list_price_fils)}</span>}
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </div>
              ))}
            </div>
          )}
        </Section>

        <div className="grid gap-5 md:grid-cols-2">
          <Section title="قائمة المراقبة" en="Watchlist" icon={<BellRing className="size-5" />} extra={<StatusBadge s="unconnected" />}>
            <p className="text-sm text-muted-foreground">لم يتم ربط هذه الميزة بعد. ستتيح تنبيهات عند تغيّر السعر بعد إضافة حسابات المستخدمين.</p>
            <p className="mt-1 text-xs text-muted-foreground">Not yet connected — requires user accounts. No alerts are sent.</p>
          </Section>
          <Section title="كيف نتحقق" en="How we verify" icon={<AlertTriangle className="size-5" />}>
            <ul className="list-disc space-y-1 ps-5 text-sm text-muted-foreground">
              <li>الأسعار تُقرأ من بيانات المنتج المنظمة المنشورة في صفحات المتجر العامة فقط.</li>
              <li>مطابقة المنتجات بين المتاجر بالباركود الصحيح فقط، وليس بتشابه الأسماء.</li>
              <li>«السعر السابق» من المتجر ادعاء؛ نؤكد التخفيض فقط من سجلنا.</li>
              <li>البيانات التي لم تُؤكد خلال ٣٦ ساعة تظهر كـ «قديم».</li>
            </ul>
            <Link to="/" search={{ q: "" }} className="mt-2 inline-block text-xs text-primary underline">عرض الكل</Link>
          </Section>
        </div>
      </main>
    </div>
  );
}

function Metric({ label, en, v }: { label: string; en: string; v: number | string }) {
  return (
    <div className="rounded-2xl border bg-card p-4">
      <p className="text-3xl font-bold tabular-nums">{v}</p>
      <p className="text-sm font-medium">{label}</p>
      <p className="text-xs text-muted-foreground">{en}</p>
    </div>
  );
}