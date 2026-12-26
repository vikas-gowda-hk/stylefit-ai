import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { recommendationApi } from "@/services/api";
import { formatPrice } from "@/utils/format";
import { ProductImage } from "./ProductCard";

export function OutfitList({ title = "Outfits put together for you" }: { title?: string }) {
  const { data } = useQuery({ queryKey: ["recommendations", "outfits"], queryFn: recommendationApi.outfits });
  if (!data?.length) return null;
  return (
    <section>
      <h2 className="text-2xl sm:text-3xl">{title}</h2>
      <p className="mt-1.5 text-muted">Paired by occasion and colour from pieces in stock.</p>
      <div className="mt-6 grid gap-x-5 gap-y-10 lg:grid-cols-3">
        {data.map((outfit) => (
          <article key={outfit.title}>
            <div className="flex aspect-4/3 gap-1 overflow-hidden rounded-sm">
              {outfit.items.map((item) => (
                <Link key={item.id} to={`/products/${item.slug}`} aria-label={`${item.name} in ${item.colour.name}`} className="min-w-0 grow basis-0 bg-tile transition-[flex-grow] duration-300 hover:grow-[1.35]">
                  <ProductImage src={item.image} alt="" />
                </Link>
              ))}
            </div>
            <div className="mt-3 flex items-baseline justify-between gap-3">
              <h3 className="text-lg">{outfit.title}</h3>
              <p className="font-semibold tabular-nums">{formatPrice(outfit.total)}</p>
            </div>
            <p className="text-sm text-muted">
              {outfit.items.map((item) => item.name).join(", ")}. {outfit.reason}
            </p>
          </article>
        ))}
      </div>
    </section>
  );
}
