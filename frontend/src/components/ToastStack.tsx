import { useToast } from "../stores/toast";

export function ToastStack() {
  const items = useToast((s) => s.items);
  const dismiss = useToast((s) => s.dismiss);
  return (
    <div className="pointer-events-none fixed right-4 bottom-4 z-50 flex w-80 flex-col gap-2" aria-live="polite">
      {items.map((t) => (
        <div
          key={t.id}
          className={`pointer-events-auto rounded-lg border px-3 py-2 text-sm shadow-lg ${
            t.type === "error"
              ? "border-red-300 bg-red-50 text-red-900"
              : t.type === "success"
                ? "border-emerald-300 bg-emerald-50 text-emerald-900"
                : "border-[var(--color-line)] bg-white text-[var(--color-ink)]"
          }`}
        >
          <div className="flex items-start justify-between gap-2">
            <span>{t.message}</span>
            <button type="button" className="text-xs opacity-70" onClick={() => dismiss(t.id)}>
              Dismiss
            </button>
          </div>
        </div>
      ))}
    </div>
  );
}
