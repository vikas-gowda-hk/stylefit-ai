import { SlidersHorizontal, Heart, History, LayoutDashboard, LogOut, PackageOpen, Settings, Store, UserRound } from "lucide-react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "@/context/auth";
import { cx } from "@/utils/format";

const LINKS = [
  { to: "/account", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/orders", label: "Orders", icon: PackageOpen },
  { to: "/account/try-ons", label: "Try-ons", icon: History },
  { to: "/wishlist", label: "Wishlist", icon: Heart },
  { to: "/account/profile", label: "Profile", icon: UserRound },
  { to: "/account/preferences", label: "Preferences", icon: SlidersHorizontal },
  { to: "/account/settings", label: "Security", icon: Settings },
];

export function AccountLayout() {
  const { user, signOut } = useAuth();
  const navigate = useNavigate();
  const leave = async () => {
    await navigate("/"); // first, so this page's guard does not redirect to sign in
    await signOut();
  };
  const item = "flex shrink-0 items-center gap-2.5 rounded-md px-3 py-2 font-medium whitespace-nowrap hover:bg-surface";
  return (
    <div className="shell grid grid-cols-1 gap-8 py-8 lg:grid-cols-[13rem_1fr] lg:gap-14 lg:py-10">
      <nav aria-label="Account" className="no-scrollbar -mx-4 flex gap-1 overflow-x-auto px-4 lg:mx-0 lg:flex-col lg:px-0">
        {LINKS.map(({ to, label, icon: Icon, end }) => (
          <NavLink key={to} to={to} end={end} className={({ isActive }) => cx(item, isActive && "bg-primary text-on-primary hover:bg-primary")}>
            <Icon className="size-4.5" aria-hidden /> {label}
          </NavLink>
        ))}
        {user?.role === "admin" && (
          <NavLink to="/admin" className={item}>
            <Store className="size-4.5" aria-hidden /> Store admin
          </NavLink>
        )}
        <button type="button" className={item} onClick={() => void leave()}>
          <LogOut className="size-4.5" aria-hidden /> Sign out
        </button>
      </nav>
      <div className="min-w-0">
        <Outlet />
      </div>
    </div>
  );
}
