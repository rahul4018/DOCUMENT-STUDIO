import { create } from "zustand";

export type Toast = {
  id: string;
  type: "success" | "error" | "info" | "warning";
  message: string;
};

type ToastState = {
  items: Toast[];
  push: (t: Omit<Toast, "id">) => void;
  dismiss: (id: string) => void;
};

export const useToast = create<ToastState>((set) => ({
  items: [],
  push: (t) => {
    const id = crypto.randomUUID();
    set((s) => ({ items: [...s.items.slice(-4), { ...t, id }] }));
    if (t.type !== "error") {
      window.setTimeout(() => {
        set((s) => ({ items: s.items.filter((x) => x.id !== id) }));
      }, 4000);
    }
  },
  dismiss: (id) => set((s) => ({ items: s.items.filter((x) => x.id !== id) })),
}));
