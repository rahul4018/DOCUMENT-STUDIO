const API_BASE = import.meta.env.VITE_API_BASE ?? "";

export type ToolSpec = {
  id: string;
  module: string;
  name: string;
  description: string;
  min_files: number;
  max_files: number;
  accepted_extensions: string[];
  options_schema: Record<string, unknown>;
  status: string;
};

export type User = {
  id: string;
  email: string;
  username: string;
  display_name: string;
};

export type StoredFile = {
  id: string;
  original_name: string;
  size_bytes: number;
  page_count: number | null;
  kind?: string;
  created_at?: string;
};

export type Job = {
  id: string;
  tool_id: string;
  status: string;
  error_code?: string;
  error_message?: string;
  output_file?: StoredFile | null;
  created_at?: string;
};

export type Paginated<T> = {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
};

function getCookie(name: string): string | null {
  const match = document.cookie.match(new RegExp(`(?:^|; )${name}=([^;]*)`));
  return match ? decodeURIComponent(match[1]) : null;
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers || {});
  if (!(init.body instanceof FormData) && !headers.has("Content-Type") && init.body) {
    headers.set("Content-Type", "application/json");
  }
  const csrf = getCookie("csrftoken");
  if (csrf && init.method && init.method !== "GET") {
    headers.set("X-CSRFToken", csrf);
  }
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers,
    credentials: "include",
  });
  if (!res.ok) {
    let message = res.statusText;
    try {
      const data = await res.json();
      message = data?.error?.message || JSON.stringify(data?.error || data);
    } catch {
      /* ignore */
    }
    throw new Error(typeof message === "string" ? message : "Request failed");
  }
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

export const api = {
  ensureCsrf: () => request<{ csrfToken: string }>("/api/v1/auth/csrf/"),
  register: (body: { email: string; username: string; password: string }) =>
    request<User>("/api/v1/auth/register/", { method: "POST", body: JSON.stringify(body) }),
  login: (body: { email: string; password: string }) =>
    request<User>("/api/v1/auth/login/", { method: "POST", body: JSON.stringify(body) }),
  logout: () => request<{ status: string }>("/api/v1/auth/logout/", { method: "POST", body: "{}" }),
  me: () => request<User>("/api/v1/auth/me/"),
  tools: () => request<{ tools: ToolSpec[] }>("/api/v1/tools/"),
  upload: async (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return request<StoredFile>("/api/v1/files/upload/", { method: "POST", body: form });
  },
  listFiles: () => request<Paginated<StoredFile>>("/api/v1/files/"),
  deleteFile: (id: string) => request<void>(`/api/v1/files/${id}/`, { method: "DELETE" }),
  fileDownloadUrl: (id: string) => `${API_BASE}/api/v1/files/${id}/download/`,
  listJobs: () => request<Paginated<Job>>("/api/v1/jobs/"),
  getJob: (jobId: string) => request<Job>(`/api/v1/jobs/${jobId}/`),
  process: (toolId: string, fileIds: string[], options: Record<string, unknown>) =>
    request<Job>(`/api/v1/organize/${toolId}/process/`, {
      method: "POST",
      body: JSON.stringify({ file_ids: fileIds, options }),
    }),
  /** Poll until the Celery worker finishes (non-eager) or the eager path already completed. */
  waitForJob: async (jobId: string, timeoutMs = 120_000, intervalMs = 400): Promise<Job> => {
    const deadline = Date.now() + timeoutMs;
    let job = await api.getJob(jobId);
    while (job.status === "queued" || job.status === "running") {
      if (Date.now() > deadline) {
        throw new Error("Timed out waiting for job to finish.");
      }
      await new Promise((r) => setTimeout(r, intervalMs));
      job = await api.getJob(jobId);
    }
    return job;
  },
  downloadUrl: (jobId: string) => `${API_BASE}/api/v1/jobs/${jobId}/download/`,
  listApiKeys: () =>
    request<{ results: { id: string; name: string; prefix: string; created_at: string }[] }>(
      "/api/v1/developer/api-keys/",
    ),
  createApiKey: (name: string) =>
    request<{ id: string; api_key: string; warning: string }>("/api/v1/developer/api-keys/", {
      method: "POST",
      body: JSON.stringify({ name }),
    }),
  revokeApiKey: (id: string) =>
    request<void>(`/api/v1/developer/api-keys/${id}/`, { method: "DELETE" }),
  aiStatus: () =>
    request<{
      enabled: boolean;
      available: boolean;
      model: string;
      message: string;
      models?: string[];
    }>("/api/v1/ai/status/"),
  aiChat: (prompt: string, opts?: { system?: string; file_id?: string }) =>
    request<{ answer: string; model: string }>("/api/v1/ai/chat/", {
      method: "POST",
      body: JSON.stringify({ prompt, ...opts }),
    }),
};
