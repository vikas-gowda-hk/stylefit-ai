import { Boxes, LayoutDashboard, PackageOpen, Tags, Users } from "lucide-react";
import { NavLink, Outlet } from "react-router-dom";
import { cx } from "@/utils/format";

const LINKS = [
  { to: "/admin", label: "Overview", icon: LayoutDashboard, end: true },
  { to: "/admin/products", label: "Products", icon: Boxes },
  { to: "/admin/orders", label: "Orders", icon: PackageOpen },
  { to: "/admin/catalogue", label: "Categories and brands", icon: Tags },
  { to: "/admin/users", label: "Users", icon: Users },
];

export function AdminLayout() {
  return (
    <div className="shell grid grid-cols-1 gap-8 py-8 lg:grid-cols-[14rem_1fr] lg:gap-12 lg:py-10">
      <div className="min-w-0">
        <p className="mb-3 px-3 font-bold max-lg:hidden">Store admin</p>
        <nav aria-label="Admin" className="no-scrollbar -mx-4 flex gap-1 overflow-x-auto px-4 lg:mx-0 lg:flex-col lg:px-0">
          {LINKS.map(({ to, label, icon: Icon, end }) => (
            <NavLink key={to} to={to} end={end} className={({ isActive }) => cx("flex shrink-0 items-center gap-2.5 rounded-md px-3 py-2 font-medium whitespace-nowrap", isActive ? "bg-primary text-on-primary" : "hover:bg-surface")}>
              <Icon className="size-4.5" aria-hidden /> {label}
            </NavLink>
          ))}
        </nav>
      </div>
      <div className="min-w-0">
        <Outlet />
      </div>
    </div>
  );
}
