import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { SearchX, SlidersHorizontal } from "lucide-react";
import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { FilterPanel } from "@/components/product/FilterPanel";
import { ProductCard, ProductGridSkeleton } from "@/components/product/ProductCard";
import { Button, ButtonLink, Dialog, EmptyState, ErrorState, Pagination } from "@/components/ui";
import { SORTS, useProductFilters } from "@/hooks/useProductFilters";
import { usePageTitle } from "@/hooks/usePageTitle";
import { catalogueApi } from "@/services/api";
import { cx, plural } from "@/utils/format";
import { errorMessage } from "@/utils/validation";

const GRID = "grid grid-cols-2 gap-x-3 gap-y-9 sm:gap-x-5 md:grid-cols-3";

export default function ShopPage() {
  const { category } = useParams();
  const controls = useProductFilters(category);
  const { filters, activeCount } = controls;
  const [panelOpen, setPanelOpen] = useState(false);
  const products = useQuery({ queryKey: ["products", filters], queryFn: ({ signal }) => catalogueApi.products(filters, signal), placeholderData: keepPreviousData });
  const facets = useQuery({ queryKey: ["facets", filters.q, category], queryFn: () => catalogueApi.facets({ q: filters.q, category }) });
  const categories = useQuery({ queryKey: ["categories"], queryFn: catalogueApi.categories });

  const audience = categories.data?.find((entry) => entry.slug === category || entry.children.some((child) => child.slug === category));
  const current = audience?.slug === category ? audience : audience?.children.find((child) => child.slug === category);
  const place = !category ? "All clothing" : current && audience ? (current === audience ? audience.name : `${audience.name}'s ${current.name.toLowerCase()}`.replace("Unisex's", "Unisex")) : "";
  const title = filters.q ? `Results for “${filters.q}”` : place;
  usePageTitle(title || "Shop");
  const tabs = audience ? [{ ...audience, name: `All ${audience.name.toLowerCase()}` }, ...audience.children] : (categories.data ?? []);

  return (
    <div className="shell py-8 sm:py-10">
      <h1 className="min-h-[1.2em] text-3xl sm:text-4xl">{title}</h1>
      <nav aria-label="Categories" className="no-scrollbar -mx-4 mt-5 flex gap-2 overflow-x-auto px-4 pb-1 sm:mx-0 sm:flex-wrap sm:px-0">
        {audience && (
          <Link to="/shop" className="inline-flex min-h-9 shrink-0 items-center rounded-full border border-field px-3.5 text-sm font-medium hover:border-ink">
            All clothing
          </Link>
        )}
        {tabs.map((tab) => (
          <Link
            key={tab.slug}
            to={`/shop/${tab.slug}`}
            aria-current={tab.slug === category ? "page" : undefined}
            className={cx("inline-flex min-h-9 shrink-0 items-center rounded-full border px-3.5 text-sm font-medium", tab.slug === category ? "border-primary bg-primary text-on-primary" : "border-field hover:border-ink")}
          >
            {tab.name}
          </Link>
        ))}
      </nav>

      <div className="mt-6 flex flex-wrap items-center justify-between gap-3 border-y border-line py-3">
        <p className="text-muted" aria-live="polite">
          {products.data ? plural(products.data.total, "product") : "Loading products"}
        </p>
        <div className="flex items-center gap-2">
          <Button variant="outline" size="sm" icon={SlidersHorizontal} onClick={() => setPanelOpen(true)} className="lg:hidden">
            Filters{activeCount > 0 && ` (${activeCount})`}
          </Button>
          <label className="flex items-center gap-2 text-sm">
            <span className="sr-only sm:not-sr-only">Sort by</span>
            <select value={filters.sort} onChange={(event) => controls.set("sort", event.target.value)} className="h-9 rounded-md border border-field bg-paper px-2 font-medium">
              {Object.entries(SORTS).map(([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </select>
          </label>
        </div>
      </div>

      <div className="mt-8 grid gap-10 lg:grid-cols-[15rem_1fr]">
        <aside aria-label="Filters" className="hidden lg:block">
          {facets.data && <FilterPanel facets={facets.data} controls={controls} />}
          {activeCount > 0 && (
            <button type="button" onClick={controls.clear} className="link mt-7 font-semibold">
              Clear filters
            </button>
          )}
        </aside>
        <div>
          {products.isLoading ? (
            <ProductGridSkeleton count={9} className={GRID} />
          ) : products.isError ? (
            <ErrorState message={errorMessage(products.error)} onRetry={() => void products.refetch()} />
          ) : products.data?.items.length ? (
            <>
              <div className={cx(GRID, "transition-opacity", products.isPlaceholderData && "opacity-50")}>
                {products.data.items.map((product) => (
                  <ProductCard key={product.id} product={product} />
                ))}
              </div>
              <Pagination page={products.data.page} pages={products.data.pages} onChange={controls.setPage} />
            </>
          ) : (
            <EmptyState
              icon={SearchX}
              title="Nothing matches that"
              action={
                <>
                  {activeCount > 0 && <Button onClick={controls.clear}>Clear filters</Button>}
                  <ButtonLink to="/shop" variant="outline">
                    See all clothing
                  </ButtonLink>
                </>
              }
            >
              Try fewer filters, or a simpler word such as “shirt” or “navy”.
            </EmptyState>
          )}
        </div>
      </div>

      <Dialog open={panelOpen} onClose={() => setPanelOpen(false)} title="Filters">
        {facets.data && <FilterPanel facets={facets.data} controls={controls} />}
        <div className="sticky bottom-0 -mx-5 -mb-5 mt-7 flex gap-3 border-t border-line bg-paper p-4">
          <Button variant="outline" onClick={controls.clear} disabled={activeCount === 0} className="grow">
            Clear
          </Button>
          <Button onClick={() => setPanelOpen(false)} className="grow">
            Show {plural(products.data?.total ?? 0, "product")}
          </Button>
        </div>
      </Dialog>
    </div>
  );
}
