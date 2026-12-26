import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { PackageOpen } from "lucide-react";
import { useState } from "react";
import { StatusLabel, paymentText } from "@/components/account/OrderBits";
import { AdminSearch, AdminTable } from "@/components/admin/AdminTable";
import { Button, EmptyState, ErrorState, PageHeader, Pagination, Spinner } from "@/components/ui";
import { useToast } from "@/context/toast";
import { usePageTitle } from "@/hooks/usePageTitle";
import { adminApi } from "@/services/api";
import type { OrderStatus } from "@/types/api";
import { capitalise, formatDateTime, formatPrice } from "@/utils/format";
import { errorMessage } from "@/utils/validation";

const STATUSES: OrderStatus[] = ["placed", "packed", "shipped", "delivered", "cancelled"];
const ACTION: Record<OrderStatus, string> = { placed: "", packed: "Mark packed", shipped: "Mark shipped", delivered: "Mark delivered", cancelled: "Cancel" };

export default function OrdersPage() {
  usePageTitle("Manage orders");
  const client = useQueryClient();
  const toast = useToast();
  const [q, setQ] = useState("");
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);
  const orders = useQuery({ queryKey: ["admin", "orders", q, status, page], queryFn: () => adminApi.orders({ q, status, page }), placeholderData: keepPreviousData });
  const change = useMutation({
    mutationFn: ({ id, next }: { id: string; next: OrderStatus }) => adminApi.updateOrder(id, next),
    onSuccess: (order) => {
      toast.success(`${order.number} is now ${order.status}.`);
      for (const key of ["admin", "orders", "dashboard"]) void client.invalidateQueries({ queryKey: [key] });
    },
    onError: (error) => toast.error(errorMessage(error)),
  });
  return (
    <div>
      <PageHeader title="Orders" />
      <div className="flex flex-wrap gap-3">
        <AdminSearch label="Search by order number or email" onSearch={(text) => { setQ(text); setPage(1); }} />
        <select aria-label="Status" value={status} onChange={(event) => { setStatus(event.target.value); setPage(1); }} className="h-11 rounded-md border border-field bg-paper px-3">
          <option value="">Every status</option>
          {STATUSES.map((entry) => (
            <option key={entry} value={entry}>
              {capitalise(entry)}
            </option>
          ))}
        </select>
      </div>
      <div className="mt-6">
        {orders.isLoading ? (
          <Spinner label="Loading orders" />
        ) : orders.isError ? (
          <ErrorState message={errorMessage(orders.error)} onRetry={() => void orders.refetch()} />
        ) : orders.data?.items.length ? (
          <>
            <AdminTable label="Orders" head={["Order", "Customer", "Items", "Total", "Status", "Actions"]}>
              {orders.data.items.map((order) => (
                <tr key={order.id} className="align-top">
                  <td>
                    <span className="font-semibold">{order.number}</span>
                    <span className="block text-sm text-muted">{formatDateTime(order.created_at)}</span>
                  </td>
                  <td>
                    {order.address.full_name}
                    <span className="block text-sm text-muted">{order.customer_email ?? "Deleted account"}</span>
                    <span className="block text-sm text-muted">
                      {order.address.city} {order.address.pincode}
                    </span>
                  </td>
                  <td className="text-sm">
                    {order.items.map((item) => (
                      <span key={item.id} className="block">
                        {item.quantity} x {item.product_name}, {item.size}
                      </span>
                    ))}
                  </td>
                  <td>
                    <span className="font-semibold tabular-nums">{formatPrice(order.total)}</span>
                    <span className="block max-w-40 text-sm text-muted">{paymentText(order)}</span>
                  </td>
                  <td>
                    <StatusLabel status={order.status} />
                  </td>
                  <td>
                    <div className="flex flex-col items-start gap-1.5">
                      {order.next_statuses.map((next) => (
                        <Button key={next} size="sm" variant={next === "cancelled" ? "quiet" : "outline"} disabled={change.isPending} onClick={() => change.mutate({ id: order.id, next })}>
                          {ACTION[next]}
                        </Button>
                      ))}
                    </div>
                  </td>
                </tr>
              ))}
            </AdminTable>
            <Pagination page={orders.data.page} pages={orders.data.pages} onChange={setPage} />
          </>
        ) : (
          <EmptyState icon={PackageOpen} title="No orders found">
            {q || status ? "Try another search or status." : "Orders appear here as soon as customers place them."}
          </EmptyState>
        )}
      </div>
    </div>
  );
}
