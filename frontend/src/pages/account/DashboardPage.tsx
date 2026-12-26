import { useQuery } from "@tanstack/react-query";
import { Eye, Heart, PackageOpen, Sparkles } from "lucide-react";
import { Link } from "react-router-dom";
import { ProductRail } from "@/components/product/ProductRail";
import { OutfitList } from "@/components/product/OutfitList";
import { TryOnThumb } from "@/components/tryon/TryOnThumb";
import { ButtonLink, ErrorState, PageHeader, Spinner } from "@/components/ui";
import { useAuth } from "@/context/auth";
import { usePageTitle } from "@/hooks/usePageTitle";
import { recommendationApi, userApi } from "@/services/api";
import { capitalise, formatDateTime } from "@/utils/format";
import { errorMessage } from "@/utils/validation";
import { OrderRow } from "../OrdersPages";

const ICONS = { order: PackageOpen, wishlist: Heart, view: Eye, tryon: Sparkles };

export default function DashboardPage() {
  usePageTitle("Your account");
  const { user } = useAuth();
  const dashboard = useQuery({ queryKey: ["dashboard"], queryFn: userApi.dashboard });
  const picks = useQuery({ queryKey: ["recommendations", "me", 4], queryFn: () => recommendationApi.forMe(4) });
  if (dashboard.isLoading) return <Spinner label="Loading your dashboard" />;
  if (!dashboard.data || !user) return <ErrorState message={errorMessage(dashboard.error)} onRetry={() => void dashboard.refetch()} />;
  const data = dashboard.data;
  const profile = user.profile;
  const details = [
    ["Shopping for", profile.shopping_for && capitalise(profile.shopping_for)],
    ["Size", profile.preferred_size],
    ["Height", profile.height_cm && `${profile.height_cm} cm`],
    ["Location", profile.location],
  ].filter(([, value]) => value);

  return (
    <div className="space-y-16">
      <div>
        <PageHeader title={`Hello, ${user.full_name.split(" ")[0]}`}>{user.email}</PageHeader>
        <dl className="grid grid-cols-3 divide-x divide-line border-y border-line">
          {[
            ["Orders", data.order_count, "/orders"],
            ["Wishlist", data.wishlist_count, "/wishlist"],
            ["Saved try-ons", data.saved_tryon_count, "/account/try-ons"],
          ].map(([label, count, to]) => (
            <div key={label} className="px-3 py-4 first:pl-0 sm:px-6">
              <dt className="text-sm text-muted">{label}</dt>
              <dd>
                <Link to={String(to)} className="text-3xl font-bold underline-offset-4 hover:underline">
                  {count}
                </Link>
              </dd>
            </div>
          ))}
        </dl>
        <div className="mt-6 flex flex-wrap items-center gap-x-8 gap-y-3">
          {details.length ? (
            details.map(([label, value]) => (
              <p key={label}>
                <span className="text-muted">{label}</span> <span className="font-semibold">{value}</span>
              </p>
            ))
          ) : (
            <p className="text-muted">Add your size to your profile, and the recommendations below get sharper.</p>
          )}
          <Link to="/account/profile" className="link font-semibold">
            Edit profile
          </Link>
          <Link to="/account/preferences" className="link font-semibold">
            Edit preferences
          </Link>
        </div>
      </div>

      <ProductRail
        title={picks.data?.personalised ? "Picked for you" : "Start here"}
        description={picks.data?.personalised ? "Based on your preferences, views and saves." : "Save a few pieces or set your preferences to make this personal."}
        items={picks.data?.items}
        isLoading={picks.isLoading}
      />

      <div className="grid gap-12 xl:grid-cols-[1.4fr_1fr]">
        <section>
          <h2 className="mb-4 text-2xl">Recent orders</h2>
          {data.recent_orders.length ? (
            <div className="border-b border-line">
              {data.recent_orders.map((order) => (
                <OrderRow key={order.id} order={order} />
              ))}
            </div>
          ) : (
            <p className="border-t border-line py-5 text-muted">No orders yet.</p>
          )}
        </section>
        <section>
          <h2 className="mb-4 text-2xl">Recent activity</h2>
          {data.activity.length ? (
            <ul className="border-t border-line">
              {data.activity.map((entry) => {
                const Icon = ICONS[entry.kind];
                return (
                  <li key={`${entry.kind}${entry.at}`} className="flex items-start gap-3 border-b border-line py-2.5">
                    <Icon className="mt-1 size-4 shrink-0 text-muted" aria-hidden />
                    <span className="grow">{entry.link ? <Link to={entry.link} className="underline-offset-4 hover:underline">{entry.text}</Link> : entry.text}</span>
                    <time dateTime={entry.at} className="shrink-0 text-sm text-muted">
                      {formatDateTime(entry.at)}
                    </time>
                  </li>
                );
              })}
            </ul>
          ) : (
            <p className="border-t border-line py-5 text-muted">Products you view and save will appear here.</p>
          )}
        </section>
      </div>

      <section>
        <h2 className="text-2xl">Saved try-ons</h2>
        {data.recent_tryons.length ? (
          <ul className="mt-4 grid grid-cols-2 gap-4 sm:grid-cols-4">
            {data.recent_tryons.map((tryOn) => (
              <li key={tryOn.id}>
                <Link to={`/account/try-ons?open=${tryOn.id}`} className="block aspect-3/4 overflow-hidden rounded-sm bg-tile text-[#161d3d]">
                  <TryOnThumb tryOn={tryOn} />
                </Link>
                <p className="mt-2 text-sm font-semibold">{tryOn.product?.name ?? "Removed product"}</p>
              </li>
            ))}
          </ul>
        ) : (
          <div className="mt-4 border-t border-line py-5">
            <p className="text-muted">Previews you save are kept here, visible only to you.</p>
            <ButtonLink to="/try-on" variant="try" icon={Sparkles} className="mt-4">
              Virtual try-on
            </ButtonLink>
          </div>
        )}
      </section>
      <OutfitList />
    </div>
  );
}
