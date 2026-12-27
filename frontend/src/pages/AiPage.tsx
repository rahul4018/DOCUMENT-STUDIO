import { useEffect, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { api } from "../services/api";
import { useToast } from "../stores/toast";

type AiStatus = {
  enabled: boolean;
  available: boolean;
  model: string;
  message: string;
  models?: string[];
};

export function AiPage() {
  const pushToast = useToast((s) => s.push);
  const [status, setStatus] = useState<AiStatus | null>(null);
  const [prompt, setPrompt] = useState("Summarize the purpose of DOCUMENT STUDIO in two sentences.");
  const [answer, setAnswer] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    void api
      .aiStatus()
      .then(setStatus)
      .catch((err: Error) => pushToast({ type: "error", message: err.message }));
  }, [pushToast]);

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setAnswer("");
    try {
      const res = await api.aiChat(prompt);
      setAnswer(res.answer);
    } catch (err) {
      pushToast({ type: "error", message: err instanceof Error ? err.message : "AI request failed" });
    } finally {
      setLoading(false);
    }
  };

  return (
    <section>
      <Link to="/" className="font-semibold text-[var(--color-accent)]">
        ← Tools
      </Link>
      <h1 className="mt-3 font-[family-name:var(--font-display)] text-3xl font-bold text-[var(--color-ink)]">
        AI workspace
      </h1>
      <p className="mt-2 max-w-xl text-[var(--color-muted)]">
        Optional local Ollama chat. Disabled by default until ENABLE_LOCAL_AI=true and Ollama is running.
      </p>

      <div className="ds-panel mt-4 p-4 text-sm text-[var(--color-ink)]">
        {status ? (
          <>
            <p>
              <strong>Status:</strong> {status.enabled ? (status.available ? "ready" : "enabled, offline") : "disabled"}
            </p>
            <p className="mt-1 text-[var(--color-muted)]">{status.message}</p>
            <p className="mt-1">Model: {status.model}</p>
          </>
        ) : (
          <p className="text-[var(--color-muted)]">Checking Ollama…</p>
        )}
      </div>

      <form className="mt-6 grid max-w-xl gap-3" onSubmit={(e) => void onSubmit(e)}>
        <label className="ds-label">
          Prompt
          <textarea
            className="ds-input min-h-28"
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            required
          />
        </label>
        <button type="submit" disabled={loading || !status?.available} className="ds-btn">
          {loading ? "Thinking…" : "Ask"}
        </button>
      </form>

      {answer && (
        <div className="ds-panel mt-6 max-w-xl whitespace-pre-wrap p-4 text-[var(--color-ink)]">{answer}</div>
      )}
    </section>
  );
}
