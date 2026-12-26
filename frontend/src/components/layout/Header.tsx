import { Heart, LogOut, Menu, Moon, Search, ShoppingBag, Sun, User as UserIcon } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Link, NavLink, useNavigate, useSearchParams } from "react-router-dom";
import { ButtonLink, Dialog } from "@/components/ui";
import { useAuth } from "@/context/auth";
import { useToast } from "@/context/toast";
import { useCart, useWishlist } from "@/hooks/useShopping";
import { useTheme } from "@/hooks/useTheme";
import { cx } from "@/utils/format";
import { Logo } from "./Logo";

const LINKS = [
  { to: "/shop/men", label: "Men" },
  { to: "/shop/women", label: "Women" },
  { to: "/shop/unisex", label: "Unisex" },
];

function SearchForm({ onDone, className, id }: { onDone?: () => void; className?: string; id: string }) {
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const text = String(new FormData(event.currentTarget).get("q") ?? "").trim();
    navigate(text ? `/shop?q=${encodeURIComponent(text)}` : "/shop");
    onDone?.();
  };
  return (
    <form role="search" onSubmit={submit} className={cx("relative", className)}>
      <label htmlFor={id} className="sr-only">
        Search products
      </label>
      <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted" aria-hidden />
      <input
        key={params.get("q")}
        id={id}
        name="q"
        type="search"
        defaultValue={params.get("q") ?? ""}
        placeholder="Search clothes or brands"
        className="h-11 w-full rounded-md border border-transparent bg-surface pl-10 pr-3 text-base placeholder:text-muted hover:border-field"
      />
    </form>
  );
}

function CountLink({ to, label, count, icon: Icon, className }: { to: string; label: string; count: number; icon: typeof Heart; className?: string }) {
  return (
    <Link to={to} aria-label={count ? `${label}, ${count}` : label} className={cx("relative rounded-md p-2.5 hover:bg-surface", className)}>
      <Icon className="size-5" aria-hidden />
      {count > 0 && (
        <span className="absolute right-0.5 top-0.5 grid h-4.5 min-w-4.5 place-items-center rounded-full bg-primary px-1 text-[0.7rem] font-bold text-on-primary" aria-hidden>
          {count > 99 ? "99+" : count}
        </span>
      )}
    </Link>
  );
}

export function Header() {
  const [menuOpen, setMenuOpen] = useState(false);
  const { user, signOut } = useAuth();
  const { count } = useCart();
  const wishlist = useWishlist();
  const { theme, toggle } = useTheme();
  const toast = useToast();
  const navigate = useNavigate();
  const close = () => setMenuOpen(false);
  const leave = async () => {
    close();
    await navigate("/"); // first, so a protected page does not redirect to sign in
    await signOut();
    toast.success("You are signed out.");
  };
  const themeLabel = theme === "dark" ? "Use light theme" : "Use dark theme";

  return (
    <header className="sticky top-0 z-40 border-b border-line bg-paper">
      <a href="#content" className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-3 focus:z-50 focus:rounded-md focus:bg-paper focus:px-4 focus:py-2">
        Skip to content
      </a>
      <div className="shell flex h-16 items-center gap-2 lg:gap-8">
        <button type="button" onClick={() => setMenuOpen(true)} aria-label="Open menu" className="-ml-2.5 rounded-md p-2.5 hover:bg-surface lg:hidden">
          <Menu className="size-5" />
        </button>
        <Logo />
        <nav aria-label="Main" className="hidden items-center gap-1 lg:flex">
          {LINKS.map((link) => (
            <NavLink key={link.to} to={link.to} className={({ isActive }) => cx("rounded-md px-3 py-2 font-medium hover:bg-surface", isActive && "underline decoration-2 underline-offset-8")}>
              {link.label}
            </NavLink>
          ))}
          <NavLink to="/try-on" className="ml-2 rounded-md bg-try px-3 py-2 font-semibold text-on-try hover:bg-try-hover">
            Virtual try-on
          </NavLink>
        </nav>
        <SearchForm id="search-desktop" className="ml-auto hidden w-full max-w-72 md:block" />
        <div className="ml-auto flex items-center md:ml-0">
          <button type="button" onClick={toggle} aria-label={themeLabel} title={themeLabel} className="hidden rounded-md p-2.5 hover:bg-surface sm:block">
            {theme === "dark" ? <Sun className="size-5" aria-hidden /> : <Moon className="size-5" aria-hidden />}
          </button>
          <CountLink to="/wishlist" label="Wishlist" count={wishlist.items.length} icon={Heart} className="hidden xs:block" />
          <CountLink to="/cart" label="Cart" count={count} icon={ShoppingBag} />
          {user ? (
            <Link to="/account" aria-label="Your account" className="ml-1 grid size-9 place-items-center rounded-full bg-primary text-sm font-bold text-on-primary">
              {user.full_name.charAt(0).toUpperCase()}
            </Link>
          ) : (
            <Link to="/login" aria-label="Sign in" className="flex items-center gap-2 rounded-md p-2.5 font-medium hover:bg-surface">
              <UserIcon className="size-5" aria-hidden />
              <span className="hidden xl:inline">Sign in</span>
            </Link>
          )}
        </div>
      </div>

      <Dialog open={menuOpen} onClose={close} title="Menu" side>
        <SearchForm id="search-menu" onDone={close} className="mb-5 md:hidden" />
        <nav aria-label="Menu" className="flex flex-col text-lg font-medium">
          {[...LINKS, { to: "/shop", label: "All clothing" }, { to: "/wishlist", label: "Wishlist" }].map((link) => (
            <Link key={link.to} to={link.to} onClick={close} className="border-b border-line py-3">
              {link.label}
            </Link>
          ))}
          {user?.role === "admin" && (
            <Link to="/admin" onClick={close} className="border-b border-line py-3">
              Store admin
            </Link>
          )}
        </nav>
        <ButtonLink to="/try-on" variant="try" onClick={close} className="mt-5 w-full">
          Virtual try-on
        </ButtonLink>
        <div className="mt-5 flex flex-col items-start gap-1">
          <button type="button" onClick={toggle} className="flex items-center gap-3 py-2">
            {theme === "dark" ? <Sun className="size-5" aria-hidden /> : <Moon className="size-5" aria-hidden />} {themeLabel}
          </button>
          {user && (
            <button type="button" onClick={() => void leave()} className="flex items-center gap-3 py-2">
              <LogOut className="size-5" aria-hidden /> Sign out
            </button>
          )}
        </div>
      </Dialog>
    </header>
  );
}
