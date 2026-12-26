import { MailWarning } from "lucide-react";
import { Suspense, useEffect, useState } from "react";
import { Outlet, useLocation } from "react-router-dom";
import { Footer } from "@/components/layout/Footer";
import { Header } from "@/components/layout/Header";
import { Spinner } from "@/components/ui";
import { useAuth } from "@/context/auth";
import { useToast } from "@/context/toast";
import { authApi } from "@/services/api";
import { errorMessage } from "@/utils/validation";

function VerifyEmailBar() {
  const { user } = useAuth();
  const toast = useToast();
  const [sent, setSent] = useState(false);
  if (!user || user.email_verified) return null;
  const resend = async () => {
    try {
      await authApi.resendVerification(user.email);
      setSent(true);
    } catch (error) {
      toast.error(errorMessage(error));
    }
  };
  return (
    <div className="border-b border-line bg-surface">
      <p className="shell flex flex-wrap items-center gap-x-3 gap-y-1 py-2.5 text-sm">
        <MailWarning className="size-4" aria-hidden /> Verify {user.email} with the link we emailed you.
        {sent ? (
          <span className="font-semibold">New link sent.</span>
        ) : (
          <button type="button" onClick={() => void resend()} className="link font-semibold">
            Send it again
          </button>
        )}
      </p>
    </div>
  );
}

export function SiteLayout() {
  const { pathname } = useLocation();
  useEffect(() => {
    window.scrollTo({ top: 0, behavior: "instant" });
  }, [pathname]);
  return (
    <div className="flex min-h-dvh flex-col">
      <Header />
      <VerifyEmailBar />
      <main id="content" className="grow">
        <Suspense fallback={<Spinner />}>
          <Outlet />
        </Suspense>
      </main>
      <Footer />
    </div>
  );
}
