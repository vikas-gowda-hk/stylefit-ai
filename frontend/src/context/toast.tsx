import { CircleAlert, CircleCheck, X } from "lucide-react";
import { createContext, use, useCallback, useMemo, useRef, useState, type ReactNode } from "react";
import { Link } from "react-router-dom";

interface ToastAction {
  label: string;
  to: string;
}
interface Toast {
  id: number;
  kind: "success" | "error";
  text: string;
  action?: ToastAction;
}
interface ToastValue {
  success: (text: string, action?: ToastAction) => void;
  error: (text: string) => void;
}

const ToastContext = createContext<ToastValue | null>(null);

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<Toast[]>([]);
  const nextId = useRef(1);
  const dismiss = useCallback((id: number) => setToasts((all) => all.filter((toast) => toast.id !== id)), []);

  const value = useMemo<ToastValue>(() => {
    const show = (toast: Omit<Toast, "id">) => {
      const id = nextId.current++;
      setToasts((all) => [...all.slice(-2), { ...toast, id }]);
      setTimeout(() => dismiss(id), toast.kind === "error" ? 8000 : 4500);
    };
    return { success: (text, action) => show({ kind: "success", text, action }), error: (text) => show({ kind: "error", text }) };
  }, [dismiss]);

  return (
    <ToastContext value={value}>
      {children}
      <div className="pointer-events-none fixed inset-x-4 bottom-4 z-50 flex flex-col items-center gap-2 sm:left-auto sm:right-6 sm:w-96" aria-live="polite">
        {toasts.map((toast) => (
          <div
            key={toast.id}
            role={toast.kind === "error" ? "alert" : "status"}
            className="pointer-events-auto flex w-full animate-[toast-in_.2s_ease-out] items-start gap-3 rounded-md bg-ink p-4 text-sm text-paper shadow-xl"
          >
            {toast.kind === "error" ? <CircleAlert className="size-5 shrink-0" /> : <CircleCheck className="size-5 shrink-0" />}
            <p className="grow">
              {toast.text}{" "}
              {toast.action && (
                <Link to={toast.action.to} onClick={() => dismiss(toast.id)} className="font-semibold underline underline-offset-4">
                  {toast.action.label}
                </Link>
              )}
            </p>
            <button type="button" onClick={() => dismiss(toast.id)} aria-label="Dismiss" className="-m-1 p-1">
              <X className="size-4" />
            </button>
          </div>
        ))}
      </div>
    </ToastContext>
  );
}

export function useToast(): ToastValue {
  const value = use(ToastContext);
  if (!value) throw new Error("useToast must be used inside ToastProvider");
  return value;
}
