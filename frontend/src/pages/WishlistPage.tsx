import { Heart, ShoppingBag } from "lucide-react";
import { useState } from "react";
import { GRID, ProductCard, ProductGridSkeleton } from "@/components/product/ProductCard";
import { Button, ButtonLink, EmptyState, ErrorState, PageHeader } from "@/components/ui";
import { usePageTitle } from "@/hooks/usePageTitle";
import { useCart, useWishlist } from "@/hooks/useShopping";
import type { ProductCard as Product } from "@/types/api";
import { plural } from "@/utils/format";
import { errorMessage } from "@/utils/validation";

function MoveToCart({ product }: { product: Product }) {
  const { addAsync, isAdding } = useCart();
  const { toggle } = useWishlist();
  const [sizeId, setSizeId] = useState("");
  if (!product.in_stock) return <p className="mt-2 text-sm text-muted">Sold out in every size.</p>;
  const move = async () => {
    try {
      await addAsync({ sizeId });
      toggle(product);
    } catch {
      // The cart hook has already shown what went wrong. The item stays in the wishlist.
    }
  };
  return (
    <div className="mt-2 flex gap-2">
      <select aria-label={`Size of ${product.name}`} value={sizeId} onChange={(event) => setSizeId(event.target.value)} className="h-9 min-w-0 rounded-md border border-field bg-paper px-1.5 text-sm">
        <option value="">Size</option>
        {product.sizes.map((size) => (
          <option key={size.id} value={size.id} disabled={size.stock === 0}>
            {size.size}
          </option>
        ))}
      </select>
      <Button size="sm" icon={ShoppingBag} className="grow px-2!" disabled={!sizeId} loading={isAdding} onClick={() => void move()}>
        Move to cart
      </Button>
    </div>
  );
}

export default function WishlistPage() {
  usePageTitle("Wishlist");
  const { items, isLoading, isError, error, refetch } = useWishlist();
  return (
    <div className="shell py-8 sm:py-10">
      <PageHeader title="Wishlist">{items.length > 0 && plural(items.length, "saved piece")}</PageHeader>
      {isLoading ? (
        <ProductGridSkeleton count={4} />
      ) : isError ? (
        <ErrorState message={errorMessage(error)} onRetry={() => void refetch()} />
      ) : items.length ? (
        <div className={GRID}>
          {items.map((product) => (
            <div key={product.id}>
              <ProductCard product={product} />
              <MoveToCart product={product} />
            </div>
          ))}
        </div>
      ) : (
        <EmptyState icon={Heart} title="Nothing saved yet" action={<ButtonLink to="/shop">Browse clothing</ButtonLink>}>
          Press the heart on any piece to keep it here. Your saves also shape your recommendations.
        </EmptyState>
      )}
    </div>
  );
}
