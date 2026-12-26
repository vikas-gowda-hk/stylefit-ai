import { ShieldAlert } from "lucide-react";
import { Navigate, Outlet, useLocation } from "react-router-dom";
import { ButtonLink, EmptyState, Spinner } from "@/components/ui";
import { useAuth } from "@/context/auth";

export function RequireAuth() {
  const { user, isRestoring } = useAuth();
  const location = useLocation();
  if (isRestoring) return <Spinner />;
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname + location.search }} />;
  return <Outlet />;
}

/** Hides admin screens. The API enforces the same rule on every admin request. */
export function RequireAdmin() {
  const { user, isRestoring } = useAuth();
  const location = useLocation();
  if (isRestoring) return <Spinner />;
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  if (user.role !== "admin")
    return (
      <div className="shell py-10">
        <EmptyState icon={ShieldAlert} title="This area is for store admins" action={<ButtonLink to="/">Go to the shop</ButtonLink>}>
          Your account does not have admin access.
        </EmptyState>
      </div>
    );
  return <Outlet />;
}

/** Signed-in visitors have no use for the sign-in pages. */
export function GuestOnly() {
  const { user, isRestoring } = useAuth();
  const location = useLocation();
  if (isRestoring) return <Spinner />;
  if (user) return <Navigate to={(location.state as { from?: string } | null)?.from ?? "/account"} replace />;
  return <Outlet />;
}
