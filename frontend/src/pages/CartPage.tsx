import { Minus, Plus, ShoppingBag, Trash2 } from "lucide-react";
import { Link } from "react-router-dom";
import { OrderSummary } from "@/components/product/OrderSummary";
import { ProductImage } from "@/components/product/ProductCard";
import { ButtonLink, EmptyState, ErrorState, PageHeader, Spinner, buttonClass } from "@/components/ui";
import { usePageTitle } from "@/hooks/usePageTitle";
import { useCart } from "@/hooks/useShopping";
import type { CartItem } from "@/types/api";
import { formatPrice, plural } from "@/utils/format";
import { errorMessage } from "@/utils/validation";

function CartLine({ item }: { item: CartItem }) {
  const { update, remove, isChanging } = useCart();
  const { product } = item;
  const stepper = "grid size-10 place-items-center hover:bg-surface disabled:opacity-40";
  return (
    <li className="grid grid-cols-[6rem_1fr] gap-4 border-t border-line py-5 sm:grid-cols-[8rem_1fr] sm:gap-6">
      <Link to={`/products/${product.slug}`} className="aspect-3/4 rounded-sm bg-tile" tabIndex={-1} aria-hidden>
        <ProductImage src={product.image} alt="" />
      </Link>
      <div className="flex flex-col">
        <div className="flex items-start justify-between gap-4">
          <div>
            <Link to={`/products/${product.slug}`} className="font-semibold underline-offset-4 hover:underline">
              {product.name}
            </Link>
            <p className="text-sm text-muted">
              {product.brand}, {product.colour.name}
            </p>
          </div>
          <p className="font-semibold tabular-nums">{formatPrice(item.line_total)}</p>
        </div>
        {item.problem && (
          <p role="alert" className="mt-2 text-sm text-danger">
            {item.problem}
          </p>
        )}
        <div className="mt-auto flex flex-wrap items-center gap-3 pt-4">
          <label className="flex items-center gap-2 text-sm">
            Size
            <select value={item.product_size_id} disabled={isChanging} onChange={(event) => update({ id: item.id, product_size_id: event.target.value })} className="h-10 rounded-md border border-field bg-paper px-2 font-medium">
              {product.sizes.map((size) => (
                <option key={size.id} value={size.id} disabled={size.stock === 0 && size.id !== item.product_size_id}>
                  {size.size}
                  {size.stock === 0 ? " (sold out)" : ""}
                </option>
              ))}
            </select>
          </label>
          <div role="group" aria-label={`Quantity of ${product.name}`} className="flex items-center overflow-hidden rounded-md border border-field">
            <button type="button" className={stepper} aria-label="Decrease quantity" disabled={isChanging || item.quantity <= 1} onClick={() => update({ id: item.id, quantity: item.quantity - 1 })}>
              <Minus className="size-4" />
            </button>
            <span className="w-8 text-center font-semibold tabular-nums" aria-live="polite">
              {item.quantity}
            </span>
            <button type="button" className={stepper} aria-label="Increase quantity" disabled={isChanging || item.quantity >= Math.min(10, item.available)} onClick={() => update({ id: item.id, quantity: item.quantity + 1 })}>
              <Plus className="size-4" />
            </button>
          </div>
          <button type="button" onClick={() => remove(item.id)} disabled={isChanging} className={buttonClass("quiet", "sm")}>
            <Trash2 className="size-4" aria-hidden /> Remove
          </button>
        </div>
      </div>
    </li>
  );
}

export default function CartPage() {
  usePageTitle("Cart");
  const { cart, isLoading, isError, error, refetch } = useCart();
  if (isLoading) return <Spinner label="Loading your cart" />;
  if (isError || !cart)
    return (
      <div className="shell py-10">
        <ErrorState message={errorMessage(error)} onRetry={() => void refetch()} />
      </div>
    );
  const untilFree = cart.free_shipping_threshold - cart.subtotal;
  return (
    <div className="shell py-8 sm:py-10">
      <PageHeader title="Cart">{cart.item_count > 0 && plural(cart.item_count, "item")}</PageHeader>
      {cart.items.length === 0 ? (
        <EmptyState icon={ShoppingBag} title="Your cart is empty" action={<><ButtonLink to="/shop">Browse clothing</ButtonLink><ButtonLink to="/wishlist" variant="outline">Open wishlist</ButtonLink></>}>
          Add a piece and it will wait here, on any device you sign in to.
        </EmptyState>
      ) : (
        <div className="grid gap-10 lg:grid-cols-[1fr_22rem]">
          <ul className="border-b border-line">
            {cart.items.map((item) => (
              <CartLine key={item.id} item={item} />
            ))}
          </ul>
          <div className="lg:sticky lg:top-24 lg:self-start">
            <OrderSummary totals={cart} totalLabel="Estimated total">
              {untilFree > 0 && <p className="mt-3 text-sm text-muted">Add {formatPrice(untilFree)} more for free delivery.</p>}
              {cart.can_checkout ? (
                <ButtonLink to="/checkout" size="lg" className="mt-5 w-full">
                  Go to checkout
                </ButtonLink>
              ) : (
                <p className="mt-5 text-sm text-danger">Fix the items marked above to continue.</p>
              )}
            </OrderSummary>
          </div>
        </div>
      )}
    </div>
  );
}
