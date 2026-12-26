import { zodResolver } from "@hookform/resolvers/zod";
import { useState, type FormEvent } from "react";
import { useForm } from "react-hook-form";
import { useNavigate } from "react-router-dom";
import { z } from "zod";
import { Button, Dialog, PageHeader, TextField } from "@/components/ui";
import { useAuth } from "@/context/auth";
import { useToast } from "@/context/toast";
import { usePageTitle } from "@/hooks/usePageTitle";
import { authApi, userApi } from "@/services/api";
import { applyServerErrors, errorMessage, passwordField } from "@/utils/validation";

const schema = z.object({ current_password: z.string().min(1, "Enter your current password."), new_password: passwordField });

function DeleteAccount() {
  const { clearSession } = useAuth();
  const navigate = useNavigate();
  const toast = useToast();
  const [open, setOpen] = useState(false);
  const [error, setError] = useState<string>();
  const [busy, setBusy] = useState(false);
  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setBusy(true);
    try {
      await userApi.remove(String(new FormData(event.currentTarget).get("password")));
      clearSession();
      navigate("/", { replace: true });
      toast.success("Your account and photos are deleted.");
    } catch (failure) {
      setError(errorMessage(failure));
      setBusy(false);
    }
  };
  return (
    <section className="mt-16 max-w-xl border-t border-line pt-8">
      <h2 className="text-2xl">Delete account</h2>
      <p className="mt-2 text-muted">Removes your profile, addresses, wishlist, photos and try-ons. Past orders are kept for the shop’s records without your account attached.</p>
      <Button variant="danger" className="mt-5" onClick={() => setOpen(true)}>
        Delete account
      </Button>
      <Dialog open={open} onClose={() => setOpen(false)} title="Delete your account?">
        <form onSubmit={(event) => void submit(event)}>
          <p className="mb-5 text-muted">This cannot be undone. Enter your password to confirm.</p>
          <TextField label="Password" name="password" type="password" autoComplete="current-password" required error={error} />
          <Button type="submit" variant="danger" className="mt-6" loading={busy}>
            Delete account
          </Button>
        </form>
      </Dialog>
    </section>
  );
}

export default function SecurityPage() {
  usePageTitle("Security");
  const { startSession } = useAuth();
  const toast = useToast();
  const { register, handleSubmit, reset, setError, formState: { errors, isSubmitting } } = useForm({ resolver: zodResolver(schema), defaultValues: { current_password: "", new_password: "" } });
  const submit = handleSubmit(async (data) => {
    try {
      startSession(await authApi.changePassword(data));
      reset();
      toast.success("Password changed. Other devices are signed out.");
    } catch (error) {
      const message = applyServerErrors(error, setError, ["current_password", "new_password"]);
      if (message) toast.error(message);
    }
  });
  return (
    <div>
      <PageHeader title="Security" />
      <form onSubmit={submit} noValidate className="max-w-md space-y-5">
        <h2 className="text-2xl">Change password</h2>
        <TextField label="Current password" type="password" autoComplete="current-password" error={errors.current_password?.message} {...register("current_password")} />
        <TextField label="New password" type="password" autoComplete="new-password" hint="At least 8 characters, with a letter and a number." error={errors.new_password?.message} {...register("new_password")} />
        <Button type="submit" loading={isSubmitting}>
          Change password
        </Button>
      </form>
      <DeleteAccount />
    </div>
  );
}
