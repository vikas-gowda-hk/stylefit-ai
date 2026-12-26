import { useQuery } from "@tanstack/react-query";
import { PackageX, ShoppingBag, Sparkles } from "lucide-react";
import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ProductImage, RatingLabel, WishlistButton } from "@/components/product/ProductCard";
import { ProductRail } from "@/components/product/ProductRail";
import { Reviews } from "@/components/product/Reviews";
import { Button, ButtonLink, EmptyState, ErrorState, Skeleton, buttonClass } from "@/components/ui";
import { useCart } from "@/hooks/useShopping";
import { usePageTitle } from "@/hooks/usePageTitle";
import { catalogueApi, recommendationApi } from "@/services/api";
import { ApiError } from "@/services/http";
import type { ProductDetail } from "@/types/api";
import { AREA_LABEL, capitalise, cx, formatPrice } from "@/utils/format";
import { errorMessage } from "@/utils/validation";

function Gallery({ product }: { product: ProductDetail }) {
  const [index, setIndex] = useState(0);
  const image = product.images[index] ?? product.images[0];
  return (
    <div className="flex flex-col-reverse gap-3 md:flex-row">
      {product.images.length > 1 && (
        <div className="flex gap-3 md:w-20 md:flex-col" role="group" aria-label="Product images">
          {product.images.map((entry, i) => (
            <button key={entry.id} type="button" onClick={() => setIndex(i)} aria-label={`Show ${entry.alt}`} aria-pressed={i === index} className={cx("aspect-3/4 w-20 overflow-hidden rounded-sm bg-tile outline-offset-2", i === index && "ring-2 ring-ink ring-offset-2 ring-offset-paper")}>
              <ProductImage src={entry.url} alt="" />
            </button>
          ))}
        </div>
      )}
      <div className="aspect-3/4 max-h-[46rem] grow overflow-hidden rounded-sm bg-tile">
        <ProductImage src={image?.url ?? null} alt={image?.alt ?? product.name} eager />
      </div>
    </div>
  );
}

function BuyBox({ product }: { product: ProductDetail }) {
  const { add, isAdding } = useCart();
  const [sizeId, setSizeId] = useState<string | null>(product.sizes.length === 1 ? (product.sizes[0]?.id ?? null) : null);
  const [missingSize, setMissingSize] = useState(false);
  const size = product.sizes.find((entry) => entry.id === sizeId);
  const submit = () => {
    if (!size) return setMissingSize(true);
    add(size.id);
  };
  return (
    <div className="mt-7">
      {product.variants.length > 1 && (
        <div className="mb-6">
          <p className="mb-2 text-sm font-semibold">Colour: {product.colour.name}</p>
          <div className="flex gap-2.5">
            {product.variants.map((variant) => (
              <Link
                key={variant.slug}
                to={`/products/${variant.slug}`}
                aria-label={variant.in_stock ? variant.colour.name : `${variant.colour.name}, sold out`}
                aria-current={variant.slug === product.slug ? "true" : undefined}
                className={cx("aspect-3/4 w-14 overflow-hidden rounded-sm bg-tile", variant.slug === product.slug && "ring-2 ring-ink ring-offset-2 ring-offset-paper", !variant.in_stock && "opacity-50")}
              >
                <ProductImage src={variant.image} alt="" />
              </Link>
            ))}
          </div>
        </div>
      )}
      <fieldset aria-describedby="size-note">
        <legend className="mb-2 text-sm font-semibold">Size</legend>
        <div className="flex flex-wrap gap-2">
          {product.sizes.map((entry) => (
            <button
              key={entry.id}
              type="button"
              disabled={entry.stock === 0}
              aria-pressed={entry.id === sizeId}
              aria-label={entry.stock === 0 ? `${entry.size}, sold out` : entry.size}
              onClick={() => {
                setSizeId(entry.id);
                setMissingSize(false);
              }}
              className={cx(
                "h-11 min-w-12 rounded-md border px-3 font-semibold disabled:cursor-not-allowed disabled:text-muted disabled:line-through disabled:opacity-60",
                entry.id === sizeId ? "border-primary bg-primary text-on-primary" : "border-field enabled:hover:border-ink",
              )}
            >
              {entry.size}
            </button>
          ))}
        </div>
        <p id="size-note" className={cx("mt-2 min-h-6 text-sm", missingSize ? "text-danger" : "text-muted")} role={missingSize ? "alert" : undefined}>
          {missingSize ? "Choose a size first." : size ? (size.stock <= 5 ? `Only ${size.stock} left in this size.` : `${size.stock} in stock.`) : product.in_stock ? "Pick a size to see availability." : "Every size is sold out right now."}
        </p>
      </fieldset>
      <div className="mt-4 grid gap-3 sm:grid-cols-2">
        <Button size="lg" icon={ShoppingBag} onClick={submit} loading={isAdding} disabled={!product.in_stock}>
          {product.in_stock ? "Add to cart" : "Sold out"}
        </Button>
        <ButtonLink to={`/try-on?product=${product.slug}`} variant="try" size="lg" icon={Sparkles}>
          Virtual try-on
        </ButtonLink>
      </div>
      <WishlistButton product={product} withLabel className={buttonClass("quiet", "md", "mt-2 -ml-3 px-3!")} />
    </div>
  );
}

export default function ProductPage() {
  const { slug = "" } = useParams();
  const query = useQuery({ queryKey: ["product", slug], queryFn: () => catalogueApi.product(slug) });
  const similar = useQuery({ queryKey: ["recommendations", "similar", slug], queryFn: () => recommendationApi.similar(slug), enabled: query.isSuccess });
  const product = query.data;
  usePageTitle(product ? `${product.name} in ${product.colour.name}` : "Product");

  if (query.isLoading)
    return (
      <div className="shell grid gap-10 py-10 lg:grid-cols-2" role="status" aria-label="Loading product">
        <Skeleton className="aspect-3/4 max-h-[46rem]" />
        <div className="space-y-4">
          <Skeleton className="h-10 w-3/4" />
          <Skeleton className="h-6 w-1/3" />
          <Skeleton className="h-32" />
        </div>
      </div>
    );
  if (!product)
    return (
      <div className="shell py-10">
        {query.error instanceof ApiError && query.error.status === 404 ? (
          <EmptyState icon={PackageX} title="This product is gone" action={<ButtonLink to="/shop">See all clothing</ButtonLink>}>
            It may have been removed or renamed.
          </EmptyState>
        ) : (
          <ErrorState message={errorMessage(query.error)} onRetry={() => void query.refetch()} />
        )}
      </div>
    );

  const specs = [
    ["Material", product.material],
    ["Fit", product.fit],
    ["Colour", product.colour.name],
    ["Style", product.styles.map(capitalise).join(", ")],
    ["Try-on area", AREA_LABEL[product.garment_area]],
    ["Care", product.care],
  ].filter(([, value]) => value);

  return (
    <div className="shell space-y-20 py-6 sm:py-8">
      <div>
        <nav aria-label="Breadcrumb" className="mb-5 text-sm text-muted">
          <ol className="flex flex-wrap gap-1.5">
            <li>
              <Link to="/shop" className="link">
                Shop
              </Link>{" "}
              /
            </li>
            <li>
              <Link to={`/shop/${product.category.audience}`} className="link">
                {capitalise(product.category.audience)}
              </Link>{" "}
              /
            </li>
            <li>
              <Link to={`/shop/${product.category.slug}`} className="link">
                {product.category.name}
              </Link>
            </li>
          </ol>
        </nav>
        <div className="grid gap-x-14 gap-y-8 lg:grid-cols-[1.15fr_1fr]">
          <Gallery key={product.id} product={product} />
          <div>
            <Link to={`/shop?brand=${product.brand_slug}`} className="link font-medium text-muted">
              {product.brand}
            </Link>
            <h1 className="mt-1.5 text-3xl sm:text-4xl">{product.name}</h1>
            <div className="mt-3 flex flex-wrap items-center gap-4">
              <p className="text-2xl font-semibold tabular-nums">{formatPrice(product.price)}</p>
              <RatingLabel rating={product.rating} />
            </div>
            <BuyBox key={product.id} product={product} />
            <p className="mt-7 max-w-prose text-lg">{product.description}</p>
            <dl className="mt-7 border-t border-line">
              {specs.map(([label, value]) => (
                <div key={label} className="grid grid-cols-[7.5rem_1fr] gap-4 border-b border-line py-2.5">
                  <dt className="text-muted">{label}</dt>
                  <dd>{value}</dd>
                </div>
              ))}
            </dl>
          </div>
        </div>
      </div>
      <ProductRail title="Similar products" items={similar.data} isLoading={similar.isLoading} />
      <Reviews slug={product.slug} />
    </div>
  );
}
