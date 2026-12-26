import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CircleAlert, FlaskConical } from "lucide-react";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { Navigate, useNavigate } from "react-router-dom";
import { ADDRESS_FIELDS, AddressFields, EMPTY_ADDRESS } from "@/components/account/AddressFields";
import { OrderSummary } from "@/components/product/OrderSummary";
import { ProductImage } from "@/components/product/ProductCard";
import { Button, Checkbox, Notice, PageHeader, Spinner } from "@/components/ui";
import { useAuth } from "@/context/auth";
import { usePageTitle } from "@/hooks/usePageTitle";
import { useCart } from "@/hooks/useShopping";
import { orderApi, userApi } from "@/services/api";
import type { OrderInput } from "@/types/api";
import { cx, formatPrice } from "@/utils/format";
import { addressSchema, applyServerErrors } from "@/utils/validation";

const PAYMENTS = {
  approve: { title: "Test card, approved", text: "Simulates a successful card payment.", input: { payment_method: "mock_card", mock_payment_token: "mock_approve" } },
  decline: { title: "Test card, declined", text: "Simulates a refused card, to show how errors look.", input: { payment_method: "mock_card", mock_payment_token: "mock_decline" } },
  cod: { title: "Cash on delivery", text: "The order is marked unpaid until it is delivered.", input: { payment_method: "cash_on_delivery" } },
} as const satisfies Record<string, { title: string; text: string; input: Pick<OrderInput, "payment_method" | "mock_payment_token"> }>;

const optionClass = (active: boolean) =>
  cx("flex cursor-pointer gap-3 rounded-md border p-4 has-focus-visible:outline-3 has-focus-visible:outline-ink", active ? "border-primary bg-surface ring-1 ring-primary" : "border-field hover:border-ink");

export default function CheckoutPage() {
  usePageTitle("Checkout");
  const { user } = useAuth();
  const { cart, isLoading } = useCart();
  const client = useQueryClient();
  const navigate = useNavigate();
  const addresses = useQuery({ queryKey: ["addresses"], queryFn: userApi.addresses });
  const [selected, setSelected] = useState<string | null>(null);
  const [saveAddress, setSaveAddress] = useState(true);
  const [payment, setPayment] = useState<keyof typeof PAYMENTS>("approve");
  const [failure, setFailure] = useState<string | null>(null);
  const { register, handleSubmit, setError, formState: { errors } } = useForm({
    resolver: zodResolver(addressSchema),
    defaultValues: { ...EMPTY_ADDRESS, full_name: user?.full_name ?? "", phone: user?.phone ?? "" },
  });
  const chosen = selected ?? addresses.data?.[0]?.id ?? "new";

  const place = useMutation({
    mutationFn: (destination: Pick<OrderInput, "address" | "address_id" | "save_address">) => orderApi.create({ ...destination, ...PAYMENTS[payment].input }),
    onSuccess: (order) => {
      for (const key of ["cart", "orders", "addresses", "dashboard", "recommendations", "products", "product"]) void client.invalidateQueries({ queryKey: [key] });
      navigate(`/orders/${order.id}`, { replace: true, state: { justPlaced: true } });
    },
    onError: (error) => {
      setFailure(applyServerErrors(error, (name, value) => setError(name.replace("address.", "") as (typeof ADDRESS_FIELDS)[number], value), ADDRESS_FIELDS.map((f) => `address.${f}`)));
      void client.invalidateQueries({ queryKey: ["cart"] });
    },
  });
  const submit = () => {
    setFailure(null);
    if (chosen !== "new") return place.mutate({ address_id: chosen });
    void handleSubmit((address) => place.mutate({ address: { ...address, line2: address.line2 || null }, save_address: saveAddress }))();
  };

  if (isLoading || addresses.isLoading) return <Spinner label="Preparing checkout" />;
  if (!cart?.can_checkout && !place.isPending && !place.isSuccess) return <Navigate to="/cart" replace />;
  if (!cart) return null;

  return (
    <div className="shell py-8 sm:py-10">
      <PageHeader title="Checkout" />
      <div className="grid gap-10 lg:grid-cols-[1fr_22rem]">
        <div className="space-y-10">
          <fieldset>
            <legend className="mb-4 text-xl font-semibold">Delivery address</legend>
            <div className="space-y-3">
              {addresses.data?.map((address) => (
                <label key={address.id} className={optionClass(chosen === address.id)}>
                  <input type="radio" name="address" checked={chosen === address.id} onChange={() => setSelected(address.id)} className="mt-1 size-4 accent-primary" />
                  <span>
                    <span className="block font-semibold">{address.full_name}</span>
                    <span className="block text-muted">{[address.line1, address.line2, address.city, `${address.state} ${address.pincode}`].filter(Boolean).join(", ")}</span>
                    <span className="block text-muted">{address.phone}</span>
                  </span>
                </label>
              ))}
              {Boolean(addresses.data?.length) && (
                <label className={optionClass(chosen === "new")}>
                  <input type="radio" name="address" checked={chosen === "new"} onChange={() => setSelected("new")} className="mt-1 size-4 accent-primary" />
                  <span className="font-semibold">Use a new address</span>
                </label>
              )}
            </div>
            {chosen === "new" && (
              <div className="mt-5 space-y-4">
                <AddressFields register={register} errors={errors} />
                <Checkbox checked={saveAddress} onChange={(event) => setSaveAddress(event.target.checked)}>
                  Save this address for next time
                </Checkbox>
              </div>
            )}
          </fieldset>
          <fieldset>
            <legend className="mb-4 text-xl font-semibold">Payment</legend>
            <Notice icon={FlaskConical}>This shop uses a mock payment gateway. No card details are asked for and no money moves.</Notice>
            <div className="mt-4 space-y-3">
              {(Object.keys(PAYMENTS) as (keyof typeof PAYMENTS)[]).map((key) => (
                <label key={key} className={optionClass(payment === key)}>
                  <input type="radio" name="payment" checked={payment === key} onChange={() => { setPayment(key); setFailure(null); }} className="mt-1 size-4 accent-primary" />
                  <span>
                    <span className="block font-semibold">{PAYMENTS[key].title}</span>
                    <span className="block text-muted">{PAYMENTS[key].text}</span>
                  </span>
                </label>
              ))}
            </div>
          </fieldset>
        </div>
        <div className="lg:sticky lg:top-24 lg:self-start">
          <OrderSummary totals={cart}>
            <ul className="mt-5 space-y-3 border-t border-line pt-4">
              {cart.items.map((item) => (
                <li key={item.id} className="flex gap-3 text-sm">
                  <span className="aspect-3/4 w-12 shrink-0 rounded-sm bg-tile">
                    <ProductImage src={item.product.image} alt="" />
                  </span>
                  <span className="grow">
                    <span className="block font-semibold">{item.product.name}</span>
                    <span className="text-muted">
                      Size {item.size}, quantity {item.quantity}
                    </span>
                  </span>
                  <span className="tabular-nums">{formatPrice(item.line_total)}</span>
                </li>
              ))}
            </ul>
            {failure && (
              <div className="mt-5">
                <Notice tone="danger" icon={CircleAlert}>
                  {failure}
                </Notice>
              </div>
            )}
            <Button size="lg" className="mt-5 w-full" onClick={submit} loading={place.isPending}>
              Place order
            </Button>
          </OrderSummary>
        </div>
      </div>
    </div>
  );
}
