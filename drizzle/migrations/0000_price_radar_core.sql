CREATE TABLE public.stores (
  id text PRIMARY KEY,
  name_en text NOT NULL,
  name_ar text NOT NULL,
  base_url text NOT NULL,
  adapter_status text NOT NULL DEFAULT 'unconnected',
  notes text,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE public.canonical_products (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  gtin text UNIQUE,
  name text NOT NULL,
  brand text,
  size_text text,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE public.source_products (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  store_id text NOT NULL REFERENCES public.stores(id) ON DELETE CASCADE,
  source_url text NOT NULL,
  source_sku text,
  gtin text,
  name text NOT NULL,
  brand text,
  size_text text,
  image_url text,
  category text,
  canonical_product_id uuid REFERENCES public.canonical_products(id) ON DELETE SET NULL,
  match_method text,
  first_seen_at timestamptz NOT NULL DEFAULT now(),
  last_seen_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (store_id, source_url)
);
CREATE INDEX source_products_canonical_idx ON public.source_products(canonical_product_id);
CREATE INDEX source_products_gtin_idx ON public.source_products(gtin);
CREATE INDEX source_products_name_idx ON public.source_products USING gin (to_tsvector('simple', name));
CREATE TABLE public.collection_runs (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  store_id text NOT NULL REFERENCES public.stores(id) ON DELETE CASCADE,
  trigger text NOT NULL DEFAULT 'manual',
  status text NOT NULL DEFAULT 'running',
  started_at timestamptz NOT NULL DEFAULT now(),
  finished_at timestamptz,
  pages_attempted int NOT NULL DEFAULT 0,
  products_ok int NOT NULL DEFAULT 0,
  products_failed int NOT NULL DEFAULT 0,
  observations_new int NOT NULL DEFAULT 0,
  observations_unchanged int NOT NULL DEFAULT 0,
  error_summary text
);
CREATE INDEX collection_runs_store_idx ON public.collection_runs(store_id, started_at DESC);
CREATE TABLE public.price_observations (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  source_product_id uuid NOT NULL REFERENCES public.source_products(id) ON DELETE CASCADE,
  run_id uuid REFERENCES public.collection_runs(id) ON DELETE SET NULL,
  price_fils int NOT NULL,
  list_price_fils int,
  currency text NOT NULL DEFAULT 'KWD',
  availability text NOT NULL DEFAULT 'unknown',
  collection_status text NOT NULL DEFAULT 'ok',
  source_url text NOT NULL,
  collected_at timestamptz NOT NULL DEFAULT now(),
  last_confirmed_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX price_observations_sp_idx ON public.price_observations(source_product_id, collected_at DESC);
CREATE INDEX price_observations_run_idx ON public.price_observations(run_id);
CREATE TABLE public.source_health (
  store_id text PRIMARY KEY REFERENCES public.stores(id) ON DELETE CASCADE,
  state text NOT NULL DEFAULT 'unconnected',
  last_success_at timestamptz,
  last_attempt_at timestamptz,
  last_error text,
  consecutive_failures int NOT NULL DEFAULT 0,
  updated_at timestamptz NOT NULL DEFAULT now()
);
GRANT SELECT ON public.stores, public.canonical_products, public.source_products, public.collection_runs, public.price_observations, public.source_health TO anon, authenticated;
GRANT ALL ON public.stores, public.canonical_products, public.source_products, public.collection_runs, public.price_observations, public.source_health TO service_role;
ALTER TABLE public.stores ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.canonical_products ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.source_products ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.collection_runs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.price_observations ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.source_health ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Public read" ON public.stores FOR SELECT TO anon, authenticated USING (true);
CREATE POLICY "Public read" ON public.canonical_products FOR SELECT TO anon, authenticated USING (true);
CREATE POLICY "Public read" ON public.source_products FOR SELECT TO anon, authenticated USING (true);
CREATE POLICY "Public read" ON public.collection_runs FOR SELECT TO anon, authenticated USING (true);
CREATE POLICY "Public read" ON public.price_observations FOR SELECT TO anon, authenticated USING (true);
CREATE POLICY "Public read" ON public.source_health FOR SELECT TO anon, authenticated USING (true);
INSERT INTO public.stores (id, name_en, name_ar, base_url, adapter_status, notes) VALUES
 ('cityhyper', 'City Hypermarket', 'سيتي هايبر ماركت', 'https://www.cityhyper.com', 'candidate', 'Product pages expose schema.org Product JSON-LD. Discovery via public products sitemap.'),
 ('grandhyper', 'Grand Hyper Kuwait', 'جراند هايبر الكويت', 'https://kw.grandhyper.com', 'candidate', 'Product pages expose schema.org Product JSON-LD. No product sitemap; discovery from public homepage product listings.');
INSERT INTO public.source_health (store_id, state) VALUES ('cityhyper','unconnected'),('grandhyper','unconnected');