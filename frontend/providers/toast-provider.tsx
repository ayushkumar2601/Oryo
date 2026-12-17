"use client";

import * as React from "react";
import { CheckCircle, Info, X, XCircle } from "@phosphor-icons/react";

import { cn } from "@/lib/utils";

type ToastVariant = "info" | "success" | "error";

interface ToastItem {
  id: string;
  title: string;
  description?: string;
  variant: ToastVariant;
}

interface ToastContextValue {
  notify: (toast: Omit<ToastItem, "id">) => void;
}

const ToastContext = React.createContext<ToastContextValue | null>(null);

export function ToastProvider({ children }: { children: React.ReactNode }) {
  const [items, setItems] = React.useState<ToastItem[]>([]);

  const dismiss = React.useCallback((id: string) => {
    setItems((prev) => prev.filter((item) => item.id !== id));
  }, []);

  const notify = React.useCallback(
    (toast: Omit<ToastItem, "id">) => {
      const id = `${Date.now()}-${Math.random().toString(16).slice(2, 7)}`;
      setItems((prev) => [...prev.slice(-3), { ...toast, id }]);
      setTimeout(() => {
        dismiss(id);
      }, 4500);
    },
    [dismiss]
  );

  return (
    <ToastContext.Provider value={{ notify }}>
      {children}
      <div
        aria-live="polite"
        className="pointer-events-none fixed right-4 bottom-4 z-50 flex w-full max-w-sm flex-col gap-2"
      >
        {items.map((item) => (
          <div
            key={item.id}
            role="status"
            className={cn(
              "pointer-events-auto flex items-start gap-2.5 rounded-md border bg-card px-3.5 py-2.5 text-sm shadow-sm",
              item.variant === "error" && "border-destructive/40",
              item.variant === "success" && "border-emerald-500/40"
            )}
          >
            {item.variant === "success" ? (
              <CheckCircle className="mt-0.5 h-4 w-4 shrink-0 text-[#27a644] dark:text-[#4ade80]" weight="duotone" />
            ) : item.variant === "error" ? (
              <XCircle className="mt-0.5 h-4 w-4 shrink-0 text-destructive" weight="duotone" />
            ) : (
              <Info className="mt-0.5 h-4 w-4 shrink-0 text-primary" weight="duotone" />
            )}
            <div className="min-w-0 flex-1">
              <p className="font-medium text-foreground">{item.title}</p>
              {item.description ? (
                <p className="mt-0.5 text-xs text-muted-foreground">{item.description}</p>
              ) : null}
            </div>
            <button
              type="button"
              onClick={() => dismiss(item.id)}
              aria-label="Dismiss notification"
              className="rounded p-0.5 text-muted-foreground hover:bg-muted hover:text-foreground"
            >
              <X className="h-3.5 w-3.5" />
            </button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}

export function useToast(): ToastContextValue {
  const ctx = React.useContext(ToastContext);
  if (!ctx) {
    throw new Error("useToast must be used inside ToastProvider.");
  }
  return ctx;
}
