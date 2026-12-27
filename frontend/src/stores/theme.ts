import { create } from "zustand";

type Theme = "light" | "dark";

type ThemeState = {
  theme: Theme;
  toggle: () => void;
  hydrate: () => void;
};

function apply(theme: Theme) {
  const root = document.documentElement;
  root.classList.add("theme-wiping");
  root.dataset.theme = theme;
  root.classList.toggle("dark", theme === "dark");
  localStorage.setItem("ds-theme", theme);
  window.setTimeout(() => root.classList.remove("theme-wiping"), 450);
}

export const useTheme = create<ThemeState>((set, get) => ({
  theme: "light",
  hydrate: () => {
    const saved = (localStorage.getItem("ds-theme") as Theme | null) || "light";
    apply(saved);
    set({ theme: saved });
  },
  toggle: () => {
    const next = get().theme === "light" ? "dark" : "light";
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduced) {
      apply(next);
    } else {
      apply(next);
    }
    set({ theme: next });
  },
}));
