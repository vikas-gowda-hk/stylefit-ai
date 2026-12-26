import { useQuery } from "@tanstack/react-query";
import { PlugZap } from "lucide-react";
import { Link } from "react-router-dom";
import { StatusLabel } from "@/components/account/OrderBits";
import { DailyBars } from "@/components/admin/DailyBars";
import { ErrorState, Notice, PageHeader, Spinner } from "@/components/ui";
import { usePageTitle } from "@/hooks/usePageTitle";
import { adminApi } from "@/services/api";
import { formatDateTime, formatPrice, plural } from "@/utils/format";
import { errorMessage } from "@/utils/validation";

export default function OverviewPage() {
  usePageTitle("Store overview");
  const query = useQuery({ queryKey: ["admin", "dashboard"], queryFn: adminApi.dashboard });
  if (query.isLoading) return <Spinner label="Loading the overview" />;
  if (!query.data) return <ErrorState message={errorMessage(query.error)} onRetry={() => void query.refetch()} />;
  const data = query.data;
  const finished = data.tryon.completed + data.tryon.failed;
  return (
    <div className="space-y-14">
      <div>
        <PageHeader title="Overview">Money figures come from the mock payment gateway.</PageHeader>
        <dl className="grid grid-cols-2 gap-y-5 border-y border-line py-5 md:grid-cols-4">
          {[
            ["Paid orders", formatPrice(data.revenue)],
            ["Open orders", `${data.orders_open} of ${data.orders_total}`],
            ["Customers", data.customers.toLocaleString("en-IN")],
            ["Products on sale", data.active_products.toLocaleString("en-IN")],
          ].map(([label, value]) => (
            <div key={label}>
              <dt className="text-sm text-muted">{label}</dt>
              <dd className="mt-0.5 text-2xl font-bold">{value}</dd>
            </div>
          ))}
        </dl>
      </div>
      <section aria-label="Daily activity" className="grid gap-12 xl:grid-cols-2">
        <DailyBars title="Paid order value" points={data.daily.map((d) => ({ day: d.day, value: d.revenue }))} format={formatPrice} />
        <DailyBars title="Virtual try-ons" points={data.daily.map((d) => ({ day: d.day, value: d.tryons }))} format={(value) => value.toLocaleString("en-IN")} />
      </section>
      <section>
        <h2 className="mb-4 text-2xl">Virtual try-on</h2>
        {!data.tryon.configured && (
          <div className="mb-5">
            <Notice tone="try" icon={PlugZap}>
              {data.tryon.message} The setup steps are in docs/ai-integration.md.
            </Notice>
          </div>
        )}
        <div className="grid gap-8 md:grid-cols-2">
          <dl className="space-y-1.5">
            {[
              ["Started", data.tryon.total],
              ["Completed", data.tryon.completed],
              ["Failed", data.tryon.failed],
              ["Success rate", finished ? `${Math.round((data.tryon.completed / finished) * 100)}%` : "No data yet"],
              ["Average time", data.tryon.average_seconds === null ? "No data yet" : `${data.tryon.average_seconds} s`],
            ].map(([label, value]) => (
              <div key={label} className="flex justify-between border-b border-line pb-1.5">
                <dt className="text-muted">{label}</dt>
                <dd className="font-semibold tabular-nums">{value}</dd>
              </div>
            ))}
          </dl>
          <div>
            <h3 className="text-base">Most tried on</h3>
            {data.tryon.top_products.length ? (
              <ol className="mt-2 space-y-1.5">
                {data.tryon.top_products.map((product) => (
                  <li key={product.name} className="flex justify-between">
                    {product.name} <span className="text-muted">{plural(product.count, "time")}</span>
                  </li>
                ))}
              </ol>
            ) : (
              <p className="mt-2 text-muted">Appears after the first try-on.</p>
            )}
          </div>
        </div>
      </section>
      <div className="grid gap-12 xl:grid-cols-[1.3fr_1fr]">
        <section>
          <div className="mb-3 flex items-baseline justify-between">
            <h2 className="text-2xl">Recent orders</h2>
            <Link to="/admin/orders" className="link font-semibold">
              All orders
            </Link>
          </div>
          <ul className="border-t border-line">
            {data.recent_orders.length === 0 && <li className="py-4 text-muted">No orders yet.</li>}
            {data.recent_orders.map((order) => (
              <li key={order.id} className="flex flex-wrap items-center justify-between gap-3 border-b border-line py-3">
                <span>
                  <span className="font-semibold">{order.number}</span> <span className="text-muted">{order.customer_email ?? "Deleted account"}</span>
                  <span className="block text-sm text-muted">{formatDateTime(order.created_at)}</span>
                </span>
                <span className="flex items-center gap-3">
                  <StatusLabel status={order.status} />
                  <span className="font-semibold tabular-nums">{formatPrice(order.total)}</span>
                </span>
              </li>
            ))}
          </ul>
        </section>
        <section>
          <h2 className="mb-3 text-2xl">Low stock</h2>
          <ul className="border-t border-line">
            {data.low_stock.length === 0 && <li className="py-4 text-muted">Every size has more than 5 left.</li>}
            {data.low_stock.map((entry) => (
              <li key={`${entry.product_id}${entry.size}`} className="flex items-center justify-between gap-3 border-b border-line py-2.5">
                <Link to={`/admin/products/${entry.product_id}`} className="underline-offset-4 hover:underline">
                  {entry.name}, {entry.colour}, {entry.size}
                </Link>
                <span className="shrink-0 font-semibold">{entry.stock === 0 ? "Sold out" : `${entry.stock} left`}</span>
              </li>
            ))}
          </ul>
        </section>
      </div>
    </div>
  );
}
