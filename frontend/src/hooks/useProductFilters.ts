import { useMemo } from "react";
import { useSearchParams } from "react-router-dom";
import type { ProductQuery, SortKey } from "@/types/api";

export const SORTS: Record<SortKey, string> = {
  featured: "Featured",
  newest: "Newest",
  price_asc: "Price: low to high",
  price_desc: "Price: high to low",
  name: "Name",
};
type ListKey = "brand" | "size" | "colour";

const toNumber = (value: string | null): number | undefined => {
  const parsed = Number(value);
  return value !== null && value !== "" && Number.isFinite(parsed) && parsed >= 0 ? parsed : undefined;
};

/** Filters live in the URL, so a filtered page can be shared, bookmarked and restored with Back. */
export function useProductFilters(category?: string) {
  const [params, setParams] = useSearchParams();
  const filters = useMemo<ProductQuery>(() => {
    const sort = params.get("sort");
    return {
      q: params.get("q") ?? undefined,
      category,
      brand: params.getAll("brand"),
      size: params.getAll("size"),
      colour: params.getAll("colour"),
      min_price: toNumber(params.get("min_price")),
      max_price: toNumber(params.get("max_price")),
      in_stock: params.get("in_stock") === "1",
      sort: sort && sort in SORTS ? (sort as SortKey) : "featured",
      page: Math.max(1, Math.trunc(toNumber(params.get("page")) ?? 1)),
      page_size: 12,
    };
  }, [params, category]);

  const change = (edit: (next: URLSearchParams) => void, keepPage = false) =>
    setParams((current) => {
      const next = new URLSearchParams(current);
      edit(next);
      if (!keepPage) next.delete("page");
      return next;
    });

  return {
    filters,
    activeCount:
      (filters.brand?.length ?? 0) + (filters.size?.length ?? 0) + (filters.colour?.length ?? 0) + Number(filters.min_price !== undefined || filters.max_price !== undefined) + Number(filters.in_stock),
    toggle: (key: ListKey, value: string) =>
      change((next) => {
        const values = next.getAll(key);
        next.delete(key);
        (values.includes(value) ? values.filter((entry) => entry !== value) : [...values, value]).forEach((entry) => next.append(key, entry));
      }),
    set: (key: string, value: string | null) => change((next) => (value ? next.set(key, value) : next.delete(key))),
    setPrice: (min: string, max: string) =>
      change((next) => {
        for (const [key, value] of [["min_price", min], ["max_price", max]] as const) {
          if (value) next.set(key, value);
          else next.delete(key);
        }
      }),
    setPage: (page: number) => {
      change((next) => next.set("page", String(page)), true);
      window.scrollTo({ top: 0 });
    },
    clear: () => change((next) => ["brand", "size", "colour", "min_price", "max_price", "in_stock"].forEach((key) => next.delete(key))),
  };
}
