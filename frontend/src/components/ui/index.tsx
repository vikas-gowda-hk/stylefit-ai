import { ChevronLeft, ChevronRight, CircleAlert, LoaderCircle, X, type LucideIcon } from "lucide-react";
import {
  useEffect,
  useId,
  useRef,
  type ButtonHTMLAttributes,
  type ComponentProps,
  type InputHTMLAttributes,
  type ReactNode,
  type SelectHTMLAttributes,
  type TextareaHTMLAttributes,
} from "react";
import { Link } from "react-router-dom";
import { cx } from "@/utils/format";

// ---------------------------------------------------------------- buttons

type Variant = "primary" | "try" | "outline" | "quiet" | "danger";
type Size = "sm" | "md" | "lg";

const VARIANTS: Record<Variant, string> = {
  primary: "bg-primary text-on-primary hover:bg-primary-hover",
  try: "bg-try text-on-try hover:bg-try-hover",
  outline: "border border-field text-ink hover:border-ink hover:bg-surface",
  quiet: "text-ink hover:bg-surface",
  danger: "border border-danger text-danger hover:bg-danger hover:text-paper",
};
const SIZES: Record<Size, string> = { sm: "min-h-9 px-3 text-sm", md: "min-h-11 px-5 text-[0.95rem]", lg: "min-h-13 px-7 text-base" };

export function buttonClass(variant: Variant = "primary", size: Size = "md", extra?: string): string {
  return cx(
    "inline-flex items-center justify-center gap-2 rounded-md text-center font-semibold leading-tight transition-colors disabled:cursor-not-allowed disabled:opacity-50",
    VARIANTS[variant],
    SIZES[size],
    extra,
  );
}

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant;
  size?: Size;
  loading?: boolean;
  icon?: LucideIcon;
}

export function Button({ variant, size, loading, icon: Icon, className, children, disabled, type = "button", ...rest }: ButtonProps) {
  return (
    <button type={type} className={buttonClass(variant, size, className)} disabled={disabled || loading} aria-busy={loading || undefined} {...rest}>
      {loading ? <LoaderCircle className="size-4 shrink-0 animate-spin" aria-hidden /> : Icon && <Icon className="size-4 shrink-0" aria-hidden />}
      {children}
    </button>
  );
}

export function ButtonLink({ variant, size, icon: Icon, className, children, ...rest }: ComponentProps<typeof Link> & { variant?: Variant; size?: Size; icon?: LucideIcon }) {
  return (
    <Link className={buttonClass(variant, size, className)} {...rest}>
      {Icon && <Icon className="size-4 shrink-0" aria-hidden />}
      {children}
    </Link>
  );
}

// ---------------------------------------------------------------- form fields

const CONTROL =
  "w-full rounded-md border bg-paper px-3 text-base text-ink placeholder:text-muted/80 aria-invalid:border-danger disabled:opacity-60 border-field hover:border-ink";

interface FieldShellProps {
  label: string;
  error?: string;
  hint?: ReactNode;
  optional?: boolean;
  className?: string;
}

function FieldShell({ label, error, hint, optional, className, id, children }: FieldShellProps & { id: string; children: ReactNode }) {
  return (
    <div className={className}>
      <label htmlFor={id} className="mb-1.5 block text-sm font-semibold">
        {label} {optional && <span className="font-normal text-muted">(optional)</span>}
      </label>
      {children}
      {hint && !error && (
        <p id={`${id}-note`} className="mt-1.5 text-sm text-muted">
          {hint}
        </p>
      )}
      {error && (
        <p id={`${id}-note`} role="alert" className="mt-1.5 flex items-start gap-1.5 text-sm text-danger">
          <CircleAlert className="mt-0.5 size-4 shrink-0" aria-hidden /> {error}
        </p>
      )}
    </div>
  );
}

function useControl({ error, hint, id }: { error?: string; hint?: ReactNode; id?: string }) {
  const generated = useId();
  const controlId = id ?? generated;
  return { id: controlId, "aria-invalid": error ? true : undefined, "aria-describedby": error || hint ? `${controlId}-note` : undefined };
}

export function TextField({ label, error, hint, optional, className, id, ...rest }: FieldShellProps & InputHTMLAttributes<HTMLInputElement>) {
  const control = useControl({ error, hint, id });
  return (
    <FieldShell {...{ label, error, hint, optional, className }} id={control.id}>
      <input {...control} className={cx(CONTROL, "h-11")} {...rest} />
    </FieldShell>
  );
}

export function TextArea({ label, error, hint, optional, className, id, ...rest }: FieldShellProps & TextareaHTMLAttributes<HTMLTextAreaElement>) {
  const control = useControl({ error, hint, id });
  return (
    <FieldShell {...{ label, error, hint, optional, className }} id={control.id}>
      <textarea {...control} rows={4} className={cx(CONTROL, "py-2.5")} {...rest} />
    </FieldShell>
  );
}

export function SelectField({ label, error, hint, optional, className, id, children, ...rest }: FieldShellProps & SelectHTMLAttributes<HTMLSelectElement>) {
  const control = useControl({ error, hint, id });
  return (
    <FieldShell {...{ label, error, hint, optional, className }} id={control.id}>
      <select {...control} className={cx(CONTROL, "h-11")} {...rest}>
        {children}
      </select>
    </FieldShell>
  );
}

export function Checkbox({ children, className, ...rest }: InputHTMLAttributes<HTMLInputElement> & { children: ReactNode }) {
  return (
    <label className={cx("flex cursor-pointer items-start gap-3 text-[0.95rem]", className)}>
      <input type="checkbox" className="mt-1 size-4.5 shrink-0 accent-primary" {...rest} />
      <span>{children}</span>
    </label>
  );
}

/** A pill that toggles on and off, for picking several options. */
export function Chip({ pressed, onClick, children, disabled }: { pressed: boolean; onClick: () => void; children: ReactNode; disabled?: boolean }) {
  return (
    <button
      type="button"
      aria-pressed={pressed}
      disabled={disabled}
      onClick={onClick}
      className={cx(
        "inline-flex min-h-9 items-center gap-2 rounded-full border px-3.5 text-sm font-medium transition-colors disabled:opacity-50",
        pressed ? "border-primary bg-primary text-on-primary" : "border-field hover:border-ink",
      )}
    >
      {children}
    </button>
  );
}

// ---------------------------------------------------------------- states

export function Spinner({ label = "Loading" }: { label?: string }) {
  return (
    <div role="status" className="flex items-center justify-center gap-3 py-20 text-muted">
      <LoaderCircle className="size-5 animate-spin" aria-hidden /> {label}
    </div>
  );
}

export function Skeleton({ className }: { className?: string }) {
  return <div className={cx("skeleton", className)} aria-hidden />;
}

export function EmptyState({ icon: Icon, title, children, action }: { icon: LucideIcon; title: string; children?: ReactNode; action?: ReactNode }) {
  return (
    <div className="flex flex-col items-start gap-3 border-t border-line py-12">
      <Icon className="size-8 text-muted" strokeWidth={1.5} aria-hidden />
      <h2 className="text-xl">{title}</h2>
      {children && <div className="max-w-prose text-muted">{children}</div>}
      {action && <div className="mt-2 flex flex-wrap gap-3">{action}</div>}
    </div>
  );
}

export function ErrorState({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <div role="alert" className="flex flex-col items-start gap-3 border-t border-line py-12">
      <CircleAlert className="size-8 text-danger" strokeWidth={1.5} aria-hidden />
      <h2 className="text-xl">This did not load</h2>
      <p className="max-w-prose text-muted">{message}</p>
      {onRetry && (
        <Button variant="outline" onClick={onRetry}>
          Try again
        </Button>
      )}
    </div>
  );
}

export function Notice({ tone = "info", icon: Icon, children }: { tone?: "info" | "try" | "danger"; icon?: LucideIcon; children: ReactNode }) {
  const tones = { info: "border-field bg-surface", try: "border-try bg-try/15", danger: "border-danger bg-danger/8" };
  return (
    <div role={tone === "danger" ? "alert" : "note"} className={cx("flex gap-3 rounded-md border p-4 text-[0.95rem]", tones[tone])}>
      {Icon && <Icon className="mt-0.5 size-5 shrink-0" aria-hidden />}
      <div className="min-w-0 grow">{children}</div>
    </div>
  );
}

// ---------------------------------------------------------------- dialog and pagination

export function Dialog({ open, onClose, title, children, side }: { open: boolean; onClose: () => void; title: string; children: ReactNode; side?: boolean }) {
  const ref = useRef<HTMLDialogElement>(null);
  const titleId = useId();
  useEffect(() => {
    const dialog = ref.current;
    if (!dialog) return;
    if (open && !dialog.open) dialog.showModal();
    if (!open && dialog.open) dialog.close();
  }, [open]);
  return (
    <dialog
      ref={ref}
      aria-labelledby={titleId}
      onClose={onClose}
      onClick={(event) => event.target === ref.current && onClose()}
      className={cx(
        "bg-paper text-ink backdrop:bg-[#0a0e20]/60",
        side ? "m-0 h-dvh max-h-none w-[min(22rem,90vw)] max-w-none" : "m-auto max-h-[88dvh] w-[min(40rem,calc(100vw-2rem))] rounded-lg",
      )}
    >
      {open && (
        <div className="flex max-h-[inherit] flex-col">
          <header className="sticky top-0 z-10 flex items-center justify-between gap-4 border-b border-line bg-paper px-5 py-3.5">
            <h2 id={titleId} className="text-lg">
              {title}
            </h2>
            <button type="button" onClick={onClose} aria-label="Close" className="-m-2 rounded-md p-2 hover:bg-surface">
              <X className="size-5" />
            </button>
          </header>
          <div className="overflow-y-auto p-5">{children}</div>
        </div>
      )}
    </dialog>
  );
}

export function ConfirmDialog({ open, title, children, confirmLabel, onConfirm, onClose, loading }: { open: boolean; title: string; children: ReactNode; confirmLabel: string; onConfirm: () => void; onClose: () => void; loading?: boolean }) {
  return (
    <Dialog open={open} onClose={onClose} title={title}>
      <div className="text-muted">{children}</div>
      <div className="mt-6 flex flex-wrap justify-end gap-3">
        <Button variant="quiet" onClick={onClose}>
          Keep it
        </Button>
        <Button variant="danger" onClick={onConfirm} loading={loading}>
          {confirmLabel}
        </Button>
      </div>
    </Dialog>
  );
}

export function Pagination({ page, pages, onChange }: { page: number; pages: number; onChange: (page: number) => void }) {
  if (pages <= 1) return null;
  return (
    <nav aria-label="Pages" className="mt-10 flex items-center justify-center gap-4">
      <Button variant="outline" size="sm" icon={ChevronLeft} disabled={page <= 1} onClick={() => onChange(page - 1)}>
        Previous
      </Button>
      <span className="text-sm text-muted" aria-current="page">
        Page {page} of {pages}
      </span>
      <Button variant="outline" size="sm" disabled={page >= pages} onClick={() => onChange(page + 1)}>
        Next <ChevronRight className="size-4" aria-hidden />
      </Button>
    </nav>
  );
}

export function PageHeader({ title, children, action }: { title: string; children?: ReactNode; action?: ReactNode }) {
  return (
    <header className="mb-8 flex flex-wrap items-end justify-between gap-4">
      <div>
        <h1 className="text-3xl sm:text-4xl">{title}</h1>
        {children && <div className="mt-2 max-w-prose text-muted">{children}</div>}
      </div>
      {action}
    </header>
  );
}
