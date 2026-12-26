import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { Search } from "lucide-react";
import { useDeferredValue, useState } from "react";
import { ProductImage } from "@/components/product/ProductCard";
import { Dialog, Pagination, Skeleton } from "@/components/ui";
import { catalogueApi } from "@/services/api";
import type { ProductCard } from "@/types/api";
import { formatPrice } from "@/utils/format";

export function ProductPicker({ open, onClose, onPick }: { open: boolean; onClose: () => void; onPick: (product: ProductCard) => void }) {
  const [text, setText] = useState("");
  const [page, setPage] = useState(1);
  const q = useDeferredValue(text.trim());
  const { data } = useQuery({
    queryKey: ["products", "picker", q, page],
    queryFn: () => catalogueApi.products({ q, page, page_size: 9 }),
    enabled: open,
    placeholderData: keepPreviousData,
  });
  return (
    <Dialog open={open} onClose={onClose} title="Choose a piece to try on">
      <label className="relative block">
        <span className="sr-only">Search products</span>
        <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted" aria-hidden />
        <input
          type="search"
          value={text}
          onChange={(event) => {
            setText(event.target.value);
            setPage(1);
          }}
          placeholder="Search, for example “kurti” or “denim”"
          className="h-11 w-full rounded-md border border-field bg-paper pl-10 pr-3 text-base placeholder:text-muted"
        />
      </label>
      <ul className="mt-5 grid grid-cols-2 gap-4 sm:grid-cols-3">
        {data
          ? data.items.map((product) => (
              <li key={product.id}>
                <button type="button" onClick={() => onPick(product)} className="group block w-full text-left">
                  <span className="block aspect-3/4 overflow-hidden rounded-sm bg-tile">
                    <ProductImage src={product.image} alt="" />
                  </span>
                  <span className="mt-2 block text-sm font-semibold leading-snug group-hover:underline">{product.name}</span>
                  <span className="block text-sm text-muted">
                    {product.colour.name}, {formatPrice(product.price)}
                  </span>
                </button>
              </li>
            ))
          : Array.from({ length: 6 }, (_, i) => <Skeleton key={i} className="aspect-3/4" />)}
      </ul>
      {data?.items.length === 0 && <p className="text-muted">Nothing matches “{q}”. Try a simpler word.</p>}
      {data && <Pagination page={data.page} pages={data.pages} onChange={setPage} />}
    </Dialog>
  );
}
