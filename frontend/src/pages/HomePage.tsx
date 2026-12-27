import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { api } from "../services/api";
import { useAuth } from "../stores/auth";

function ToolSkeleton() {
  return <div className="h-36 animate-pulse rounded-xl border border-[var(--color-line)] bg-white/60" />;
}

export function HomePage() {
  const user = useAuth((s) => s.user);
  const [q, setQ] = useState("");
  const [module, setModule] = useState("all");
  const { data, isLoading, error } = useQuery({
    queryKey: ["tools"],
    queryFn: async () => (await api.tools()).tools,
  });

  const modules = useMemo(() => {
    const set = new Set((data || []).map((t) => t.module));
    return ["all", ...Array.from(set).sort()];
  }, [data]);

  const filtered = useMemo(() => {
    const query = q.trim().toLowerCase();
    return (data || []).filter((t) => {
      if (module !== "all" && t.module !== module) return false;
      if (!query) return true;
      return (
        t.name.toLowerCase().includes(query) ||
        t.description.toLowerCase().includes(query) ||
        t.id.includes(query)
      );
    });
  }, [data, q, module]);

  return (
    <section>
      <h1 className="font-[family-name:var(--font-display)] text-3xl font-bold tracking-tight">
        Document tools that actually process files
      </h1>
      <p className="mt-2 max-w-2xl text-[#3f524c] dark:text-[#c5d4cb]">
        Upload PDFs, run organize/optimize/convert/security jobs on the server, download verified outputs.
        {!user && " Sign in to process files."}
      </p>

      <div className="mt-6 flex flex-wrap gap-3">
        <input
          className="min-w-[220px] flex-1 rounded-lg border border-[var(--color-line)] bg-white px-3 py-2 dark:bg-[#1a2c28]"
          placeholder="Search tools…"
          value={q}
          onChange={(e) => setQ(e.target.value)}
          aria-label="Search tools"
        />
        <select
          className="rounded-lg border border-[var(--color-line)] bg-white px-3 py-2 dark:bg-[#1a2c28]"
          value={module}
          onChange={(e) => setModule(e.target.value)}
          aria-label="Filter by module"
        >
          {modules.map((m) => (
            <option key={m} value={m}>
              {m}
            </option>
          ))}
        </select>
      </div>

      {error && (
        <p className="mt-4 rounded-lg bg-[#f8eaea] px-3 py-2 text-[var(--color-danger)]">
          {(error as Error).message}. Is the API running on :8000?
        </p>
      )}

      <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {isLoading && Array.from({ length: 6 }).map((_, i) => <ToolSkeleton key={i} />)}
        {filtered.map((tool) => (
          <Link
            key={tool.id}
            to={`/tools/${tool.id}`}
            className="rounded-xl border border-[var(--color-line)] bg-[#f7faf7] p-4 shadow-[0_18px_40px_rgba(16,34,31,0.08)] no-underline text-inherit transition hover:-translate-y-0.5 hover:border-[var(--color-mint)] dark:bg-[#1a2c28]"
          >
            <p className="text-xs uppercase tracking-wide text-[var(--color-teal)]">{tool.module}</p>
            <h2 className="font-[family-name:var(--font-display)] text-lg font-semibold">{tool.name}</h2>
            <p className="mt-2 text-sm text-[#4a5f58] dark:text-[#c5d4cb]">{tool.description}</p>
            <p className="mt-3 text-xs tracking-wide text-[var(--color-teal)]">
              {tool.accepted_extensions.join(" ")} · {tool.status}
            </p>
          </Link>
        ))}
      </div>

      {!isLoading && filtered.length === 0 && (
        <div className="mt-8 rounded-xl border border-dashed border-[var(--color-line)] p-8 text-center text-[#5c7169]">
          <p>No tools match this search.</p>
          <button type="button" className="mt-2 text-[var(--color-teal)]" onClick={() => { setQ(""); setModule("all"); }}>
            Clear filters
          </button>
        </div>
      )}
    </section>
  );
}
