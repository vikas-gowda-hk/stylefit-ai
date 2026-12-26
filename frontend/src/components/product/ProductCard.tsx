import { Heart, Sparkles, Star } from "lucide-react";
import { Link } from "react-router-dom";
import { ButtonLink, Skeleton } from "@/components/ui";
import { useWishlist } from "@/hooks/useShopping";
import { assetUrl } from "@/services/http";
import type { ProductCard as Product, Rating } from "@/types/api";
import { cx, formatPrice, plural } from "@/utils/format";

export function ProductImage({ src, alt, className, eager }: { src: string | null; alt: string; className?: string; eager?: boolean }) {
  if (!src) return <div className={cx("grid place-items-center text-sm text-[#56607f]", className)}>No image yet</div>;
  return <img src={assetUrl(src)} alt={alt} loading={eager ? "eager" : "lazy"} decoding="async" className={cx("size-full object-contain", className)} />;
}

export function RatingLabel({ rating, className }: { rating: Rating | null; className?: string }) {
  if (!rating) return null;
  return (
    <span className={cx("inline-flex items-center gap-1 text-sm", className)} role="img" aria-label={`Rated ${rating.average} out of 5 from ${plural(rating.count, "review")}`}>
      <Star className="size-3.5 fill-current" aria-hidden /> {rating.average.toFixed(1)} <span className="text-muted">({rating.count})</span>
    </span>
  );
}

export function WishlistButton({ product, className, withLabel }: { product: Product; className?: string; withLabel?: boolean }) {
  const { has, toggle, isChanging } = useWishlist();
  const saved = has(product.id);
  const label = saved ? "Remove from wishlist" : "Add to wishlist";
  return (
    <button type="button" onClick={() => toggle(product)} disabled={isChanging} aria-pressed={saved} aria-label={withLabel ? undefined : `${label}: ${product.name}`} className={className}>
      <Heart className={cx("size-5", saved && "fill-[#b3263e] text-[#b3263e]")} aria-hidden />
      {withLabel && (saved ? "Saved" : "Save")}
    </button>
  );
}

export function ProductCard({ product, note }: { product: Product; note?: string }) {
  const href = `/products/${product.slug}`;
  return (
    <article className="group flex flex-col" aria-label={`${product.name}, ${product.colour.name}`}>
      <div className="relative aspect-3/4 overflow-hidden rounded-sm bg-tile">
        <Link to={href} tabIndex={-1} aria-hidden className="block size-full">
          <ProductImage src={product.image} alt="" className={cx(product.hover_image && "transition-opacity duration-200 [@media(hover:hover)]:group-hover:opacity-0")} />
          {product.hover_image && (
            <img src={assetUrl(product.hover_image)} alt="" loading="lazy" className="absolute inset-0 size-full object-contain opacity-0 transition-opacity duration-200 [@media(hover:hover)]:group-hover:opacity-100" />
          )}
        </Link>
        <WishlistButton product={product} className="absolute right-2 top-2 rounded-full bg-white p-2 text-[#161d3d] hover:bg-[#f4f6fa]" />
        {!product.in_stock && <p className="absolute inset-x-0 bottom-0 bg-[#161d3d] py-1.5 text-center text-sm font-semibold text-white">Sold out</p>}
      </div>
      <div className="flex grow flex-col pt-3">
        {note && <p className="mb-1 text-sm font-medium text-muted">{note}</p>}
        <div className="flex items-baseline justify-between gap-3">
          <h3 className="text-[0.95rem] leading-snug font-semibold tracking-normal" style={{ fontStretch: "100%" }}>
            <Link to={href} className="underline-offset-4 hover:underline">
              {product.name}
            </Link>
          </h3>
          <p className="shrink-0 font-semibold tabular-nums">{formatPrice(product.price)}</p>
        </div>
        <p className="mt-0.5 text-sm text-muted">
          {product.brand}, {product.category.name}
        </p>
        <div className="mt-1.5 flex flex-wrap items-center gap-x-3 gap-y-1 text-sm text-muted">
          <span className="inline-flex items-center gap-1.5">
            <span className="size-3 rounded-full border border-black/20" style={{ backgroundColor: product.colour.hex }} aria-hidden /> {product.colour.name}
          </span>
          <span role="img" aria-label={`Sizes: ${product.sizes.map((s) => (s.stock ? s.size : `${s.size} sold out`)).join(", ")}`} className="flex flex-wrap gap-x-1.5">
            {product.sizes.map((size) => (
              <span key={size.id} aria-hidden className={cx(size.stock === 0 && "line-through")}>
                {size.size}
              </span>
            ))}
          </span>
          <RatingLabel rating={product.rating} className="text-ink" />
        </div>
        <div className="mt-auto grid grid-cols-2 gap-2 pt-3">
          <ButtonLink to={href} variant="outline" size="sm" className="px-2!" aria-label={`View product: ${product.name}`}>
            <span>
              View<span className="hidden sm:inline"> product</span>
            </span>
          </ButtonLink>
          <ButtonLink to={`/try-on?product=${product.slug}`} variant="try" size="sm" icon={Sparkles} className="px-2!" aria-label={`Virtual try-on: ${product.name}`}>
            Try on
          </ButtonLink>
        </div>
      </div>
    </article>
  );
}

export const GRID = "grid grid-cols-2 gap-x-3 gap-y-9 sm:gap-x-5 md:grid-cols-3 xl:grid-cols-4";

export function ProductGridSkeleton({ count = 8, className = GRID }: { count?: number; className?: string }) {
  return (
    <div className={className} role="status" aria-label="Loading products">
      {Array.from({ length: count }, (_, i) => (
        <div key={i}>
          <Skeleton className="aspect-3/4" />
          <Skeleton className="mt-3 h-4 w-3/4" />
          <Skeleton className="mt-2 h-4 w-1/2" />
        </div>
      ))}
    </div>
  );
}
