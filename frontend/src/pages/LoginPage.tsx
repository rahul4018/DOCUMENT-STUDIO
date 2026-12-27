import { useState, type FormEvent } from "react";
import { Navigate } from "react-router-dom";
import { useAuth } from "../stores/auth";

export function LoginPage() {
  const user = useAuth((s) => s.user);
  const login = useAuth((s) => s.login);
  const register = useAuth((s) => s.register);
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  if (user) return <Navigate to="/" replace />;

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      if (mode === "login") await login(email, password);
      else await register(email, username || email.split("@")[0], password);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="mx-auto max-w-md rounded-xl border border-[var(--color-line)] bg-[#f7faf7] p-6 shadow-[0_18px_40px_rgba(16,34,31,0.08)]">
      <h1 className="font-[family-name:var(--font-display)] text-2xl font-bold">
        {mode === "login" ? "Sign in" : "Create account"}
      </h1>
      <form className="mt-4 grid gap-3" onSubmit={onSubmit}>
        <label className="grid gap-1 text-sm font-semibold">
          Email
          <input
            className="rounded-lg border border-[var(--color-line)] bg-white px-3 py-2 font-normal"
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
        </label>
        {mode === "register" && (
          <label className="grid gap-1 text-sm font-semibold">
            Username
            <input
              className="rounded-lg border border-[var(--color-line)] bg-white px-3 py-2 font-normal"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
            />
          </label>
        )}
        <label className="grid gap-1 text-sm font-semibold">
          Password
          <input
            className="rounded-lg border border-[var(--color-line)] bg-white px-3 py-2 font-normal"
            type="password"
            required
            minLength={8}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
        </label>
        {error && <p className="text-sm text-[var(--color-danger)]">{error}</p>}
        <button
          type="submit"
          disabled={busy}
          className="rounded-full bg-[var(--color-teal)] px-4 py-2 font-bold text-[#f4faf6] disabled:opacity-50"
        >
          {busy ? "Please wait…" : mode === "login" ? "Sign in" : "Register"}
        </button>
      </form>
      <button
        type="button"
        className="mt-4 text-sm text-[var(--color-teal)]"
        onClick={() => setMode(mode === "login" ? "register" : "login")}
      >
        {mode === "login" ? "Need an account? Register" : "Have an account? Sign in"}
      </button>
    </section>
  );
}
