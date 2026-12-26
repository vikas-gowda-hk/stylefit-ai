import type { ReactNode } from "react";
import type { ProductCard as Product } from "@/types/api";
import { GRID, ProductCard, ProductGridSkeleton } from "./ProductCard";

interface Props {
  title: string;
  description?: ReactNode;
  items: { product: Product; reason?: string }[] | undefined;
  isLoading: boolean;
  action?: ReactNode;
  count?: number;
}

/** A titled row of products. Renders nothing when there is nothing to show. */
export function ProductRail({ title, description, items, isLoading, action, count = 4 }: Props) {
  if (!isLoading && !items?.length) return null;
  return (
    <section>
      <div className="mb-6 flex flex-wrap items-end justify-between gap-3">
        <div>
          <h2 className="text-2xl sm:text-3xl">{title}</h2>
          {description && <p className="mt-1.5 text-muted">{description}</p>}
        </div>
        {action}
      </div>
      {isLoading ? (
        <ProductGridSkeleton count={count} />
      ) : (
        <div className={GRID}>{items?.map(({ product, reason }) => <ProductCard key={product.id} product={product} note={reason} />)}</div>
      )}
    </section>
  );
}
