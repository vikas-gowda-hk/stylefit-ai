import { lazy } from "react";
import { Route, Routes } from "react-router-dom";
import { AccountLayout } from "@/layouts/AccountLayout";
import { AdminLayout } from "@/layouts/AdminLayout";
import { GuestOnly, RequireAdmin, RequireAuth } from "@/layouts/guards";
import { SiteLayout } from "@/layouts/SiteLayout";
import HomePage from "@/pages/HomePage";

const ShopPage = lazy(() => import("@/pages/ShopPage"));
const ProductPage = lazy(() => import("@/pages/ProductPage"));
const TryOnPage = lazy(() => import("@/pages/TryOnPage"));
const PrivacyPage = lazy(() => import("@/pages/PrivacyPage"));
const NotFoundPage = lazy(() => import("@/pages/NotFoundPage"));
const LoginPage = lazy(() => import("@/pages/auth/AuthPages").then((m) => ({ default: m.LoginPage })));
const RegisterPage = lazy(() => import("@/pages/auth/AuthPages").then((m) => ({ default: m.RegisterPage })));
const ForgotPasswordPage = lazy(() => import("@/pages/auth/AuthPages").then((m) => ({ default: m.ForgotPasswordPage })));
const ResetPasswordPage = lazy(() => import("@/pages/auth/AuthPages").then((m) => ({ default: m.ResetPasswordPage })));
const VerifyEmailPage = lazy(() => import("@/pages/auth/AuthPages").then((m) => ({ default: m.VerifyEmailPage })));
const CartPage = lazy(() => import("@/pages/CartPage"));
const WishlistPage = lazy(() => import("@/pages/WishlistPage"));
const CheckoutPage = lazy(() => import("@/pages/CheckoutPage"));
const OrdersPage = lazy(() => import("@/pages/OrdersPages").then((m) => ({ default: m.OrdersPage })));
const OrderPage = lazy(() => import("@/pages/OrdersPages").then((m) => ({ default: m.OrderPage })));
const DashboardPage = lazy(() => import("@/pages/account/DashboardPage"));
const TryOnHistoryPage = lazy(() => import("@/pages/account/TryOnHistoryPage"));
const ProfilePage = lazy(() => import("@/pages/account/ProfilePage"));
const PreferencesPage = lazy(() => import("@/pages/account/PreferencesPage"));
const SecurityPage = lazy(() => import("@/pages/account/SecurityPage"));
const OverviewPage = lazy(() => import("@/pages/admin/OverviewPage"));
const AdminProductsPage = lazy(() => import("@/pages/admin/ProductsPage"));
const ProductEditorPage = lazy(() => import("@/pages/admin/ProductEditorPage"));
const AdminOrdersPage = lazy(() => import("@/pages/admin/OrdersPage"));
const CataloguePage = lazy(() => import("@/pages/admin/CataloguePage"));
const UsersPage = lazy(() => import("@/pages/admin/UsersPage"));

export default function App() {
  return (
    <Routes>
      <Route element={<SiteLayout />}>
        <Route index element={<HomePage />} />
        <Route path="shop/:category?" element={<ShopPage />} />
        <Route path="products/:slug" element={<ProductPage />} />
        <Route path="try-on" element={<TryOnPage />} />
        <Route path="privacy" element={<PrivacyPage />} />
        <Route path="verify-email" element={<VerifyEmailPage />} />
        <Route path="reset-password" element={<ResetPasswordPage />} />
        <Route element={<GuestOnly />}>
          <Route path="login" element={<LoginPage />} />
          <Route path="register" element={<RegisterPage />} />
          <Route path="forgot-password" element={<ForgotPasswordPage />} />
        </Route>
        <Route element={<RequireAuth />}>
          <Route path="cart" element={<CartPage />} />
          <Route path="wishlist" element={<WishlistPage />} />
          <Route path="checkout" element={<CheckoutPage />} />
          <Route element={<AccountLayout />}>
            <Route path="account" element={<DashboardPage />} />
            <Route path="account/try-ons" element={<TryOnHistoryPage />} />
            <Route path="account/profile" element={<ProfilePage />} />
            <Route path="account/preferences" element={<PreferencesPage />} />
            <Route path="account/settings" element={<SecurityPage />} />
            <Route path="orders" element={<OrdersPage />} />
            <Route path="orders/:id" element={<OrderPage />} />
          </Route>
        </Route>
        <Route path="admin" element={<RequireAdmin />}>
          <Route element={<AdminLayout />}>
            <Route index element={<OverviewPage />} />
            <Route path="products" element={<AdminProductsPage />} />
            <Route path="products/new" element={<ProductEditorPage />} />
            <Route path="products/:id" element={<ProductEditorPage />} />
            <Route path="orders" element={<AdminOrdersPage />} />
            <Route path="catalogue" element={<CataloguePage />} />
            <Route path="users" element={<UsersPage />} />
          </Route>
        </Route>
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  );
}
