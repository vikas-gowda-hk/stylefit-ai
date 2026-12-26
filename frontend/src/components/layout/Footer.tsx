import { Link } from "react-router-dom";
import { Logo } from "./Logo";

const COLUMNS = [
  { title: "Shop", links: [["/shop/men", "Men"], ["/shop/women", "Women"], ["/shop/unisex", "Unisex"], ["/shop?sort=newest", "New in"]] },
  { title: "Try-on", links: [["/try-on", "Virtual try-on"], ["/account/try-ons", "Your try-ons"], ["/privacy", "Photo privacy"]] },
  { title: "Account", links: [["/account", "Dashboard"], ["/orders", "Orders"], ["/wishlist", "Wishlist"], ["/account/profile", "Profile"]] },
] as const;

export function Footer() {
  return (
    <footer className="mt-24 border-t border-line bg-surface">
      <div className="shell grid gap-10 py-14 sm:grid-cols-3 lg:grid-cols-[2fr_1fr_1fr_1fr]">
        <div className="max-w-sm sm:col-span-3 lg:col-span-1">
          <Logo />
          <p className="mt-4 text-muted">See clothes on your own photo before you order them.</p>
        </div>
        {COLUMNS.map((column) => (
          <nav key={column.title} aria-label={column.title}>
            <h2 className="text-base">{column.title}</h2>
            <ul className="mt-3 space-y-2">
              {column.links.map(([to, label]) => (
                <li key={to}>
                  <Link to={to} className="text-muted underline-offset-4 hover:text-ink hover:underline">
                    {label}
                  </Link>
                </li>
              ))}
            </ul>
          </nav>
        ))}
      </div>
      <div className="border-t border-line">
        <p className="shell py-5 text-sm text-muted">StyleFit AI is a student project. Brands, products and prices are samples, and payments are simulated.</p>
      </div>
    </footer>
  );
}
