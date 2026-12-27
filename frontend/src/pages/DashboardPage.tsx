import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { api } from "../services/api";
import { useToast } from "../stores/toast";

export function DashboardPage() {
  const qc = useQueryClient();
  const push = useToast((s) => s.push);
  const files = useQuery({ queryKey: ["files"], queryFn: () => api.listFiles() });
  const jobs = useQuery({ queryKey: ["jobs"], queryFn: () => api.listJobs() });
  const keys = useQuery({ queryKey: ["api-keys"], queryFn: () => api.listApiKeys() });

  const del = useMutation({
    mutationFn: (id: string) => api.deleteFile(id),
    onSuccess: async () => {
      push({ type: "success", message: "File deleted" });
      await qc.invalidateQueries({ queryKey: ["files"] });
    },
    onError: (e: Error) => push({ type: "error", message: e.message }),
  });

  const createKey = useMutation({
    mutationFn: () => api.createApiKey("default"),
    onSuccess: async (data) => {
      push({ type: "info", message: `API key created: ${data.api_key}` });
      await qc.invalidateQueries({ queryKey: ["api-keys"] });
    },
    onError: (e: Error) => push({ type: "error", message: e.message }),
  });

  return (
    <section className="grid gap-8">
      <div>
        <h1 className="font-[family-name:var(--font-display)] text-3xl font-bold">Dashboard</h1>
        <p className="mt-1 text-[#4a5f58] dark:text-[#c5d4cb]">
          Recent files, jobs, and developer API keys.{" "}
          <Link to="/">Browse tools</Link>
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-[var(--color-line)] bg-[#f7faf7] p-4 dark:bg-[#1a2c28]">
          <h2 className="font-[family-name:var(--font-display)] text-xl font-semibold">Files</h2>
          {files.isLoading && <p className="mt-3 text-sm text-[#5c7169]">Loading…</p>}
          {!files.isLoading && (files.data?.results.length || 0) === 0 && (
            <p className="mt-3 text-sm text-[#5c7169]">No files yet. Process a tool to create uploads.</p>
          )}
          <ul className="mt-3 divide-y divide-[var(--color-line)]">
            {files.data?.results.map((f) => (
              <li key={f.id} className="flex items-center justify-between gap-2 py-2 text-sm">
                <div>
                  <p className="font-semibold">{f.original_name}</p>
                  <p className="text-xs text-[#5c7169]">
                    {(f.size_bytes / 1024).toFixed(1)} KB
                    {f.page_count != null ? ` · ${f.page_count} pages` : ""}
                  </p>
                </div>
                <div className="flex gap-2">
                  <a className="text-[var(--color-teal)]" href={api.fileDownloadUrl(f.id)}>
                    Download
                  </a>
                  <Link className="text-[var(--color-teal)]" to={`/viewer/${f.id}`}>
                    View
                  </Link>
                  <button
                    type="button"
                    className="text-[var(--color-danger)]"
                    onClick={() => del.mutate(f.id)}
                  >
                    Delete
                  </button>
                </div>
              </li>
            ))}
          </ul>
        </div>

        <div className="rounded-xl border border-[var(--color-line)] bg-[#f7faf7] p-4 dark:bg-[#1a2c28]">
          <h2 className="font-[family-name:var(--font-display)] text-xl font-semibold">Jobs</h2>
          {jobs.isLoading && <p className="mt-3 text-sm text-[#5c7169]">Loading…</p>}
          {!jobs.isLoading && (jobs.data?.results.length || 0) === 0 && (
            <p className="mt-3 text-sm text-[#5c7169]">No jobs yet.</p>
          )}
          <ul className="mt-3 divide-y divide-[var(--color-line)]">
            {jobs.data?.results.map((j) => (
              <li key={j.id} className="flex items-center justify-between gap-2 py-2 text-sm">
                <div>
                  <p className="font-semibold">{j.tool_id}</p>
                  <p className="text-xs text-[#5c7169]">{j.status}</p>
                </div>
                {j.status === "succeeded" && (
                  <a className="text-[var(--color-teal)]" href={api.downloadUrl(j.id)}>
                    Download
                  </a>
                )}
              </li>
            ))}
          </ul>
        </div>
      </div>

      <div className="rounded-xl border border-[var(--color-line)] bg-[#f7faf7] p-4 dark:bg-[#1a2c28]">
        <div className="flex items-center justify-between gap-3">
          <h2 className="font-[family-name:var(--font-display)] text-xl font-semibold">API keys</h2>
          <button
            type="button"
            className="rounded-full bg-[var(--color-teal)] px-3 py-1.5 text-sm font-semibold text-white"
            onClick={() => createKey.mutate()}
          >
            Create key
          </button>
        </div>
        <p className="mt-1 text-xs text-[#5c7169]">
          Use header <code>Authorization: Api-Key ds_…</code>. Keys are hashed at rest.
        </p>
        <ul className="mt-3 divide-y divide-[var(--color-line)]">
          {keys.data?.results.map((k) => (
            <li key={k.id} className="flex justify-between py-2 text-sm">
              <span>
                {k.name} · {k.prefix}…
              </span>
              <button
                type="button"
                className="text-[var(--color-danger)]"
                onClick={() =>
                  api.revokeApiKey(k.id).then(() => qc.invalidateQueries({ queryKey: ["api-keys"] }))
                }
              >
                Revoke
              </button>
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}
