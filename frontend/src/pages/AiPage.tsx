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
      <Link to="/" className="text-[var(--color-teal)]">
        ← Tools
      </Link>
      <h1 className="mt-3 font-[family-name:var(--font-display)] text-3xl font-bold">AI workspace</h1>
      <p className="mt-2 max-w-xl text-[#3f524c] dark:text-[#c5d4cb]">
        Optional local Ollama chat. Disabled by default until ENABLE_LOCAL_AI=true and Ollama is running.
      </p>

      <div className="mt-4 rounded-xl border border-[var(--color-line)] bg-[#f7faf7] p-4 text-sm dark:bg-[#1a2c28]">
        {status ? (
          <>
            <p>
              <strong>Status:</strong> {status.enabled ? (status.available ? "ready" : "enabled, offline") : "disabled"}
            </p>
            <p className="mt-1 text-[#5c7169]">{status.message}</p>
            <p className="mt-1">Model: {status.model}</p>
          </>
        ) : (
          <p>Checking Ollama…</p>
        )}
      </div>

      <form className="mt-6 grid max-w-xl gap-3" onSubmit={(e) => void onSubmit(e)}>
        <label className="grid gap-1 text-sm font-semibold">
          Prompt
          <textarea
            className="min-h-28 rounded-lg border border-[var(--color-line)] px-3 py-2 font-normal"
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            required
          />
        </label>
        <button
          type="submit"
          disabled={loading || !status?.available}
          className="rounded-full bg-[var(--color-teal)] px-4 py-2 font-bold text-[#f4faf6] disabled:opacity-50"
        >
          {loading ? "Thinking…" : "Ask"}
        </button>
      </form>

      {answer && (
        <div className="mt-6 max-w-xl whitespace-pre-wrap rounded-xl border border-[var(--color-line)] bg-white p-4 dark:bg-[#1a2c28]">
          {answer}
        </div>
      )}
    </section>
  );
}
