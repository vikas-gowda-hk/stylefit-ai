import { Ban, CircleCheck, Package, PackageCheck, Truck, type LucideIcon } from "lucide-react";
import type { Order, OrderStatus } from "@/types/api";
import { capitalise } from "@/utils/format";

const ICONS: Record<OrderStatus, LucideIcon> = { placed: CircleCheck, packed: Package, shipped: Truck, delivered: PackageCheck, cancelled: Ban };
export const ORDER_STEPS: OrderStatus[] = ["placed", "packed", "shipped", "delivered"];

export function StatusLabel({ status }: { status: OrderStatus }) {
  const Icon = ICONS[status];
  return (
    <span className="inline-flex items-center gap-1.5 rounded-full border border-field px-2.5 py-0.5 text-sm font-medium whitespace-nowrap">
      <Icon className="size-4" aria-hidden /> {capitalise(status)}
    </span>
  );
}

export function paymentText(order: Order): string {
  const method = order.is_mock_payment ? "Test card (no real payment)" : "Cash on delivery";
  const state = { pending: "to be paid on delivery", paid: "paid", refunded: "refunded", void: "nothing to pay" }[order.payment_status];
  return `${method}, ${state}`;
}
