import type { ReactNode } from "react";
import { formatPrice } from "@/utils/format";

interface Totals {
  subtotal: number;
  shipping_fee: number;
  total: number;
}

export function OrderSummary({ totals, totalLabel = "Total", children }: { totals: Totals; totalLabel?: string; children?: ReactNode }) {
  return (
    <section aria-label="Order summary" className="rounded-md bg-surface p-5 sm:p-6">
      <h2 className="text-xl">Summary</h2>
      <dl className="mt-4 space-y-2 tabular-nums">
        <div className="flex justify-between">
          <dt>Subtotal</dt>
          <dd>{formatPrice(totals.subtotal)}</dd>
        </div>
        <div className="flex justify-between">
          <dt>Delivery</dt>
          <dd>{totals.shipping_fee ? formatPrice(totals.shipping_fee) : "Free"}</dd>
        </div>
        <div className="flex justify-between border-t border-line pt-3 text-lg font-bold">
          <dt>{totalLabel}</dt>
          <dd>{formatPrice(totals.total)}</dd>
        </div>
      </dl>
      {children}
    </section>
  );
}
