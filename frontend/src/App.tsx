import { useEffect } from "react";
import { BrowserRouter, Link, Navigate, Route, Routes } from "react-router-dom";
import { ToastStack } from "./components/ToastStack";
import { AiPage } from "./pages/AiPage";
import { DashboardPage } from "./pages/DashboardPage";
import { HomePage } from "./pages/HomePage";
import { LoginPage } from "./pages/LoginPage";
import { ToolPage } from "./pages/ToolPage";
import { ViewerPage } from "./pages/ViewerPage";
import { useAuth } from "./stores/auth";
import { useTheme } from "./stores/theme";

function Shell({ children }: { children: React.ReactNode }) {
  const user = useAuth((s) => s.user);
  const logout = useAuth((s) => s.logout);
  const theme = useTheme((s) => s.theme);
  const toggleTheme = useTheme((s) => s.toggle);

  return (
    <div className="mx-auto max-w-5xl px-4 py-6">
      <header className="mb-8 flex flex-wrap items-center justify-between gap-3 border-b border-[var(--color-line)] pb-4">
        <Link
          to="/"
          className="flex items-center gap-2 no-underline text-[var(--color-ink)]"
        >
          <span className="h-3 w-3 rounded-sm bg-[linear-gradient(135deg,var(--color-brand),var(--color-mint))]" />
          <span className="font-[family-name:var(--font-display)] text-lg font-bold tracking-wide">
            DOCUMENT STUDIO
          </span>
        </Link>
        <nav className="flex flex-wrap items-center gap-3 text-sm font-medium text-[var(--color-muted)]">
          <Link className="text-[var(--color-ink)] hover:text-[var(--color-accent)]" to="/">Tools</Link>
          {user && <Link className="text-[var(--color-ink)] hover:text-[var(--color-accent)]" to="/dashboard">Dashboard</Link>}
          {user && <Link className="text-[var(--color-ink)] hover:text-[var(--color-accent)]" to="/ai">AI</Link>}
          <button
            type="button"
            onClick={toggleTheme}
            className="rounded-full border border-[var(--color-line)] bg-[var(--color-card)] px-3 py-1.5 text-[var(--color-ink)]"
            aria-label="Toggle theme"
          >
            {theme === "light" ? "Dark" : "Light"}
          </button>
          {user ? (
            <>
              <span className="text-[var(--color-muted)]">{user.email}</span>
              <button
                type="button"
                onClick={() => void logout()}
                className="rounded-full bg-[var(--color-brand)] px-3 py-1.5 font-semibold text-white"
              >
                Log out
              </button>
            </>
          ) : (
            <Link to="/login" className="font-semibold text-[var(--color-accent)]">
              Sign in
            </Link>
          )}
        </nav>
      </header>
      {children}
      <ToastStack />
    </div>
  );
}

function Protected({ children }: { children: React.ReactNode }) {
  const user = useAuth((s) => s.user);
  const loading = useAuth((s) => s.loading);
  if (loading) return <p className="text-[#5c7169]">Loading…</p>;
  if (!user) return <Navigate to="/login" replace />;
  return children;
}

export default function App() {
  const refresh = useAuth((s) => s.refresh);
  const hydrateTheme = useTheme((s) => s.hydrate);
  useEffect(() => {
    hydrateTheme();
    void refresh();
  }, [refresh, hydrateTheme]);

  return (
    <BrowserRouter>
      <Shell>
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route
            path="/dashboard"
            element={
              <Protected>
                <DashboardPage />
              </Protected>
            }
          />
          <Route
            path="/viewer/:fileId"
            element={
              <Protected>
                <ViewerPage />
              </Protected>
            }
          />
          <Route
            path="/tools/:toolId"
            element={
              <Protected>
                <ToolPage />
              </Protected>
            }
          />
          <Route
            path="/ai"
            element={
              <Protected>
                <AiPage />
              </Protected>
            }
          />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </Shell>
    </BrowserRouter>
  );
}
