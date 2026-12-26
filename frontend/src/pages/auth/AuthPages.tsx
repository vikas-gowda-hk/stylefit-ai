import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation } from "@tanstack/react-query";
import { CircleAlert, CircleCheck } from "lucide-react";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { useForm } from "react-hook-form";
import { Link, useLocation, useNavigate, useSearchParams } from "react-router-dom";
import { z } from "zod";
import { Button, ButtonLink, Notice, Spinner, TextField } from "@/components/ui";
import { useAuth } from "@/context/auth";
import { useToast } from "@/context/toast";
import { usePageTitle } from "@/hooks/usePageTitle";
import { authApi } from "@/services/api";
import { ApiError } from "@/services/http";
import { applyServerErrors, emailField, errorMessage, loginSchema, registerSchema, resetSchema } from "@/utils/validation";

function AuthLayout({ title, intro, children }: { title: string; intro?: ReactNode; children: ReactNode }) {
  usePageTitle(title);
  return (
    <div className="mx-auto w-full max-w-md px-4 py-12 sm:py-16">
      <h1 className="text-3xl sm:text-4xl">{title}</h1>
      {intro && <p className="mt-2 text-muted">{intro}</p>}
      <div className="mt-8">{children}</div>
    </div>
  );
}

const FormError = ({ message }: { message: string | null }) =>
  message ? (
    <Notice tone="danger" icon={CircleAlert}>
      {message}
    </Notice>
  ) : null;

/** Only follow paths inside this site. */
function useReturnPath(): string {
  const from = (useLocation().state as { from?: unknown } | null)?.from;
  return typeof from === "string" && from.startsWith("/") && !from.startsWith("//") ? from : "/account";
}

export function LoginPage() {
  const { startSession } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const returnTo = useReturnPath();
  const [failure, setFailure] = useState<{ message: string; code: string } | null>(null);
  const { register, handleSubmit, getValues, formState } = useForm({ resolver: zodResolver(loginSchema), defaultValues: { email: "", password: "" } });
  const resend = useMutation({ mutationFn: () => authApi.resendVerification(getValues("email")) });
  const submit = handleSubmit(async (data) => {
    setFailure(null);
    try {
      startSession(await authApi.login(data));
      navigate(returnTo, { replace: true });
    } catch (error) {
      setFailure({ message: errorMessage(error), code: error instanceof ApiError ? error.code : "" });
    }
  });
  return (
    <AuthLayout title="Sign in" intro={<>New here? <Link to="/register" state={location.state} className="link font-semibold text-ink">Create an account</Link></>}>
      <form onSubmit={submit} noValidate className="space-y-5">
        <FormError message={failure?.message ?? null} />
        {failure?.code === "email_not_verified" && (
          <Button variant="outline" onClick={() => resend.mutate()} loading={resend.isPending} disabled={resend.isSuccess}>
            {resend.isSuccess ? "New link sent" : "Send a new link"}
          </Button>
        )}
        <TextField label="Email" type="email" autoComplete="email" error={formState.errors.email?.message} {...register("email")} />
        <TextField label="Password" type="password" autoComplete="current-password" error={formState.errors.password?.message} {...register("password")} />
        <Button type="submit" size="lg" className="w-full" loading={formState.isSubmitting}>
          Sign in
        </Button>
        <p>
          <Link to="/forgot-password" className="link">
            Forgot your password?
          </Link>
        </p>
      </form>
    </AuthLayout>
  );
}

const REGISTER_FIELDS = ["full_name", "email", "phone", "password", "confirm_password"] as const;

export function RegisterPage() {
  const { startSession } = useAuth();
  const navigate = useNavigate();
  const toast = useToast();
  const location = useLocation();
  const returnTo = useReturnPath();
  const [failure, setFailure] = useState<string | null>(null);
  const [pendingEmail, setPendingEmail] = useState<string | null>(null);
  const { register, handleSubmit, setError, formState: { errors, isSubmitting } } = useForm({
    resolver: zodResolver(registerSchema),
    defaultValues: { full_name: "", email: "", phone: "", password: "", confirm_password: "" },
  });
  const submit = handleSubmit(async ({ phone, ...data }) => {
    setFailure(null);
    try {
      const { session } = await authApi.register({ ...data, ...(phone ? { phone } : {}) });
      if (!session) return setPendingEmail(data.email);
      startSession(session);
      toast.success(`Welcome, ${session.user.full_name.split(" ")[0]}. Your account is ready.`);
      navigate(returnTo, { replace: true });
    } catch (error) {
      setFailure(applyServerErrors(error, setError, REGISTER_FIELDS));
    }
  });
  if (pendingEmail)
    return (
      <AuthLayout title="Check your inbox">
        <p>We sent a verification link to {pendingEmail}. Open it, then sign in.</p>
        <ButtonLink to="/login" className="mt-6">
          Go to sign in
        </ButtonLink>
      </AuthLayout>
    );
  return (
    <AuthLayout title="Create your account" intro={<>Already have one? <Link to="/login" state={location.state} className="link font-semibold text-ink">Sign in</Link></>}>
      <form onSubmit={submit} noValidate className="space-y-5">
        <FormError message={failure} />
        <TextField label="Full name" autoComplete="name" error={errors.full_name?.message} {...register("full_name")} />
        <TextField label="Email" type="email" autoComplete="email" error={errors.email?.message} {...register("email")} />
        <TextField label="Phone" type="tel" autoComplete="tel" optional error={errors.phone?.message} {...register("phone")} />
        <TextField label="Password" type="password" autoComplete="new-password" hint="At least 8 characters, with a letter and a number." error={errors.password?.message} {...register("password")} />
        <TextField label="Confirm password" type="password" autoComplete="new-password" error={errors.confirm_password?.message} {...register("confirm_password")} />
        <Button type="submit" size="lg" className="w-full" loading={isSubmitting}>
          Create account
        </Button>
        <p className="text-sm text-muted">
          Photos you upload stay private to your account.{" "}
          <Link to="/privacy" className="link">
            Read the photo policy
          </Link>
        </p>
      </form>
    </AuthLayout>
  );
}

export function ForgotPasswordPage() {
  const [failure, setFailure] = useState<string | null>(null);
  const [sent, setSent] = useState<string | null>(null);
  const { register, handleSubmit, formState } = useForm({ resolver: zodResolver(z.object({ email: emailField })), defaultValues: { email: "" } });
  const submit = handleSubmit(async ({ email }) => {
    setFailure(null);
    try {
      setSent((await authApi.forgotPassword(email)).message);
    } catch (error) {
      setFailure(errorMessage(error));
    }
  });
  return (
    <AuthLayout title="Reset your password" intro={sent ? undefined : "Enter your email and we will send you a link to choose a new one."}>
      {sent ? (
        <div className="space-y-6">
          <Notice icon={CircleCheck}>{sent}</Notice>
          <ButtonLink to="/login" variant="outline">
            Back to sign in
          </ButtonLink>
        </div>
      ) : (
        <form onSubmit={submit} noValidate className="space-y-5">
          <FormError message={failure} />
          <TextField label="Email" type="email" autoComplete="email" error={formState.errors.email?.message} {...register("email")} />
          <Button type="submit" size="lg" className="w-full" loading={formState.isSubmitting}>
            Send reset link
          </Button>
        </form>
      )}
    </AuthLayout>
  );
}

export function ResetPasswordPage() {
  const token = useSearchParams()[0].get("token");
  const navigate = useNavigate();
  const toast = useToast();
  const [failure, setFailure] = useState<string | null>(null);
  const { register, handleSubmit, formState: { errors, isSubmitting } } = useForm({ resolver: zodResolver(resetSchema), defaultValues: { password: "", confirm_password: "" } });
  const submit = handleSubmit(async ({ password }) => {
    setFailure(null);
    try {
      toast.success((await authApi.resetPassword({ token: token!, password })).message);
      navigate("/login", { replace: true });
    } catch (error) {
      setFailure(errorMessage(error));
    }
  });
  if (!token)
    return (
      <AuthLayout title="This link is incomplete">
        <p className="text-muted">Open the newest link from your email, or ask for another one.</p>
        <ButtonLink to="/forgot-password" className="mt-6">
          Send a new link
        </ButtonLink>
      </AuthLayout>
    );
  return (
    <AuthLayout title="Choose a new password" intro="This signs you out on every device.">
      <form onSubmit={submit} noValidate className="space-y-5">
        <FormError message={failure} />
        <TextField label="New password" type="password" autoComplete="new-password" hint="At least 8 characters, with a letter and a number." error={errors.password?.message} {...register("password")} />
        <TextField label="Confirm new password" type="password" autoComplete="new-password" error={errors.confirm_password?.message} {...register("confirm_password")} />
        <Button type="submit" size="lg" className="w-full" loading={isSubmitting}>
          Change password
        </Button>
      </form>
    </AuthLayout>
  );
}

export function VerifyEmailPage() {
  const token = useSearchParams()[0].get("token");
  const { user, setUser } = useAuth();
  const started = useRef(false);
  const { mutate, ...verify } = useMutation({ mutationFn: (value: string) => authApi.verifyEmail(value) });
  useEffect(() => {
    if (!token || started.current) return; // the link works once, so it must be sent once
    started.current = true;
    mutate(token);
  }, [token, mutate]);
  const isDone = verify.isSuccess;
  useEffect(() => {
    if (isDone && user && !user.email_verified) setUser({ ...user, email_verified: true });
  }, [isDone, user, setUser]);
  if (token && !verify.isError && !isDone) return <Spinner label="Verifying your email" />;
  return (
    <AuthLayout title={isDone ? "Email verified" : "We could not verify this link"}>
      <p className="text-muted">{isDone ? "Your account is fully set up." : verify.error ? errorMessage(verify.error) : "Open the newest link from your email."}</p>
      <ButtonLink to={user ? "/account" : "/login"} className="mt-6">
        {user ? "Go to your account" : "Sign in"}
      </ButtonLink>
    </AuthLayout>
  );
}
