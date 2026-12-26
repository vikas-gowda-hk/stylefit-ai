import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CircleCheck, PackageOpen } from "lucide-react";
import { useState } from "react";
import { Link, useLocation, useParams } from "react-router-dom";
import { ORDER_STEPS, StatusLabel, paymentText } from "@/components/account/OrderBits";
import { OrderSummary } from "@/components/product/OrderSummary";
import { ProductImage } from "@/components/product/ProductCard";
import { Button, ButtonLink, ConfirmDialog, EmptyState, ErrorState, Notice, PageHeader, Pagination, Spinner } from "@/components/ui";
import { useToast } from "@/context/toast";
import { usePageTitle } from "@/hooks/usePageTitle";
import { orderApi } from "@/services/api";
import type { Order } from "@/types/api";
import { capitalise, cx, formatDate, formatDateTime, formatPrice, plural } from "@/utils/format";
import { errorMessage } from "@/utils/validation";

export function OrderRow({ order }: { order: Order }) {
  return (
    <Link to={`/orders/${order.id}`} className="grid gap-x-6 gap-y-3 border-t border-line py-5 hover:bg-surface sm:grid-cols-[1fr_auto] sm:items-center">
      <span>
        <span className="flex flex-wrap items-center gap-3">
          <span className="text-lg font-semibold">{order.number}</span>
          <StatusLabel status={order.status} />
        </span>
        <span className="mt-1 block text-muted">
          {formatDate(order.created_at)}, {plural(order.item_count, "item")}, {formatPrice(order.total)}
        </span>
      </span>
      <span className="flex gap-2">
        {order.items.slice(0, 4).map((item) => (
          <span key={item.id} className="aspect-3/4 w-14 rounded-sm bg-tile">
            <ProductImage src={item.image} alt="" />
          </span>
        ))}
      </span>
    </Link>
  );
}

export function OrdersPage() {
  usePageTitle("Orders");
  const [page, setPage] = useState(1);
  const orders = useQuery({ queryKey: ["orders", page], queryFn: () => orderApi.list(page) });
  if (orders.isLoading) return <Spinner label="Loading your orders" />;
  return (
    <div>
      <PageHeader title="Orders" />
      {orders.isError ? (
        <ErrorState message={errorMessage(orders.error)} onRetry={() => void orders.refetch()} />
      ) : orders.data?.items.length ? (
        <>
          <div className="border-b border-line">
            {orders.data.items.map((order) => (
              <OrderRow key={order.id} order={order} />
            ))}
          </div>
          <Pagination page={orders.data.page} pages={orders.data.pages} onChange={setPage} />
        </>
      ) : (
        <EmptyState icon={PackageOpen} title="No orders yet" action={<ButtonLink to="/shop">Browse clothing</ButtonLink>}>
          Your orders and their delivery status will show up here.
        </EmptyState>
      )}
    </div>
  );
}

export function OrderPage() {
  const { id = "" } = useParams();
  const client = useQueryClient();
  const toast = useToast();
  const justPlaced = Boolean((useLocation().state as { justPlaced?: boolean } | null)?.justPlaced);
  const [confirming, setConfirming] = useState(false);
  const query = useQuery({ queryKey: ["orders", "detail", id], queryFn: () => orderApi.get(id) });
  const order = query.data;
  usePageTitle(order ? `Order ${order.number}` : "Order");
  const cancel = useMutation({
    mutationFn: () => orderApi.cancel(id),
    onSuccess: (updated) => {
      client.setQueryData(["orders", "detail", id], updated);
      for (const key of ["orders", "dashboard", "products", "product"]) void client.invalidateQueries({ queryKey: [key] });
      setConfirming(false);
      toast.success(`Order ${updated.number} is cancelled.`);
    },
    onError: (error) => toast.error(errorMessage(error)),
  });
  if (query.isLoading) return <Spinner label="Loading your order" />;
  if (!order) return <ErrorState message={errorMessage(query.error)} onRetry={() => void query.refetch()} />;
  const reached = ORDER_STEPS.indexOf(order.status);

  return (
    <div>
      {justPlaced && order.status === "placed" && (
        <div className="mb-8">
          <Notice icon={CircleCheck}>
            <p className="font-semibold">Order placed. Thank you!</p>
            <p>{order.is_mock_payment ? "This was a simulated payment, so nothing was charged." : "Pay in cash when it arrives."}</p>
          </Notice>
        </div>
      )}
      <PageHeader title={`Order ${order.number}`} action={order.can_cancel && <Button variant="danger" onClick={() => setConfirming(true)}>Cancel order</Button>}>
        Placed {formatDateTime(order.created_at)}
      </PageHeader>
      {order.status === "cancelled" ? (
        <div className="mb-8">
          <StatusLabel status="cancelled" />
        </div>
      ) : (
        <ol className="mb-10 grid grid-cols-4" aria-label="Order progress">
          {ORDER_STEPS.map((step, index) => (
            <li key={step} aria-current={index === reached ? "step" : undefined} className={cx("border-t-4 pt-2 text-sm", index <= reached ? "border-primary font-semibold" : "border-line text-muted")}>
              {capitalise(step)}
            </li>
          ))}
        </ol>
      )}
      <div className="grid gap-10 lg:grid-cols-[1fr_20rem]">
        <ul className="border-b border-line">
          {order.items.map((item) => (
            <li key={item.id} className="grid grid-cols-[5rem_1fr_auto] gap-4 border-t border-line py-4">
              <span className="aspect-3/4 rounded-sm bg-tile">
                <ProductImage src={item.image} alt="" />
              </span>
              <span>
                {item.product_id ? (
                  <Link to={`/products/${item.product_id}`} className="font-semibold underline-offset-4 hover:underline">
                    {item.product_name}
                  </Link>
                ) : (
                  <span className="font-semibold">{item.product_name}</span>
                )}
                <span className="block text-sm text-muted">
                  {item.brand_name}, {item.colour_name}, size {item.size}
                </span>
                <span className="block text-sm text-muted">
                  {item.quantity} x {formatPrice(item.unit_price)}
                </span>
              </span>
              <span className="font-semibold tabular-nums">{formatPrice(item.line_total)}</span>
            </li>
          ))}
        </ul>
        <div className="space-y-6">
          <OrderSummary totals={order}>
            <p className="mt-4 text-sm text-muted">{paymentText(order)}</p>
            {order.payment_reference && <p className="text-sm text-muted">Reference {order.payment_reference}</p>}
          </OrderSummary>
          <section>
            <h2 className="text-lg">Delivery address</h2>
            <address className="mt-2 not-italic text-muted">
              {order.address.full_name}
              <br />
              {order.address.line1}
              {order.address.line2 && (
                <>
                  <br />
                  {order.address.line2}
                </>
              )}
              <br />
              {order.address.city}, {order.address.state} {order.address.pincode}
              <br />
              {order.address.phone}
            </address>
          </section>
        </div>
      </div>
      <ConfirmDialog open={confirming} title={`Cancel order ${order.number}?`} confirmLabel="Cancel order" onClose={() => setConfirming(false)} onConfirm={() => cancel.mutate()} loading={cancel.isPending}>
        The items go back into stock. This cannot be undone.
      </ConfirmDialog>
    </div>
  );
}
