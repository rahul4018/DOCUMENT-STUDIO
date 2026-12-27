import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../services/api";
import { useToast } from "../stores/toast";

type ToolMode = "pan" | "text" | "highlight" | "redact";

type Annotation = {
  type: "text" | "highlight" | "rect";
  page: number;
  x: number;
  y: number;
  width?: number;
  height?: number;
  text?: string;
  size?: number;
  color?: string;
  opacity?: number;
};

type DraftRect = { x0: number; y0: number; x1: number; y1: number } | null;

export function ViewerPage() {
  const { fileId = "" } = useParams();
  const pushToast = useToast((s) => s.push);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const overlayRef = useRef<HTMLCanvasElement | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [ready, setReady] = useState(false);
  const [pageCount, setPageCount] = useState(1);
  const [page, setPage] = useState(1);
  const [scale] = useState(1.25);
  const [mode, setMode] = useState<ToolMode>("highlight");
  const [textValue, setTextValue] = useState("Note");
  const [annotations, setAnnotations] = useState<Annotation[]>([]);
  const [past, setPast] = useState<Annotation[][]>([]);
  const [future, setFuture] = useState<Annotation[][]>([]);
  const [draft, setDraft] = useState<DraftRect>(null);
  const [viewport, setViewport] = useState<{ width: number; height: number; pdfWidth: number; pdfHeight: number } | null>(
    null,
  );
  const [saving, setSaving] = useState(false);
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const pdfDocRef = useRef<any>(null);

  const pageAnnotations = useMemo(
    () => annotations.filter((a) => a.page === page),
    [annotations, page],
  );

  const pushHistory = useCallback((next: Annotation[]) => {
    setPast((p) => [...p, annotations]);
    setFuture([]);
    setAnnotations(next);
  }, [annotations]);

  const undo = () => {
    if (!past.length) return;
    const prev = past[past.length - 1];
    setPast((p) => p.slice(0, -1));
    setFuture((f) => [annotations, ...f]);
    setAnnotations(prev);
  };

  const redo = () => {
    if (!future.length) return;
    const [next, ...rest] = future;
    setFuture(rest);
    setPast((p) => [...p, annotations]);
    setAnnotations(next);
  };

  const drawOverlay = useCallback(() => {
    const overlay = overlayRef.current;
    if (!overlay || !viewport) return;
    const ctx = overlay.getContext("2d");
    if (!ctx) return;
    overlay.width = viewport.width;
    overlay.height = viewport.height;
    ctx.clearRect(0, 0, overlay.width, overlay.height);

    const sx = viewport.width / viewport.pdfWidth;
    const sy = viewport.height / viewport.pdfHeight;

    for (const ann of pageAnnotations) {
      if (ann.type === "text" && ann.text) {
        ctx.fillStyle = ann.color || "#111111";
        ctx.font = `${(ann.size || 12) * sy}px Helvetica, Arial, sans-serif`;
        const canvasY = viewport.height - ann.y * sy;
        ctx.fillText(ann.text, ann.x * sx, canvasY);
      } else if (ann.type === "highlight" || ann.type === "rect") {
        const w = (ann.width || 0) * sx;
        const h = (ann.height || 0) * sy;
        const x = ann.x * sx;
        const y = viewport.height - (ann.y + (ann.height || 0)) * sy;
        if (ann.type === "highlight") {
          ctx.fillStyle = "rgba(255, 229, 102, 0.4)";
          ctx.fillRect(x, y, w, h);
        } else {
          ctx.strokeStyle = "#222";
          ctx.lineWidth = 2;
          ctx.strokeRect(x, y, w, h);
        }
      }
    }

    if (draft) {
      const x = Math.min(draft.x0, draft.x1);
      const y = Math.min(draft.y0, draft.y1);
      const w = Math.abs(draft.x1 - draft.x0);
      const h = Math.abs(draft.y1 - draft.y0);
      ctx.fillStyle = mode === "redact" ? "rgba(0,0,0,0.55)" : "rgba(255, 229, 102, 0.35)";
      ctx.fillRect(x, y, w, h);
    }
  }, [draft, mode, pageAnnotations, viewport]);

  useEffect(() => {
    drawOverlay();
  }, [drawOverlay]);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      setReady(false);
      setError(null);
      try {
        const pdfjs = await import("pdfjs-dist");
        pdfjs.GlobalWorkerOptions.workerSrc = new URL(
          "pdfjs-dist/build/pdf.worker.min.mjs",
          import.meta.url,
        ).toString();
        if (!pdfDocRef.current) {
          const url = api.fileDownloadUrl(fileId);
          const res = await fetch(url, { credentials: "include" });
          if (!res.ok) throw new Error("Could not load PDF");
          const data = await res.arrayBuffer();
          pdfDocRef.current = await pdfjs.getDocument({ data }).promise;
        }
        const doc = pdfDocRef.current;
        if (!doc || cancelled) return;
        setPageCount(doc.numPages);
        const pdfPage = await doc.getPage(page);
        const vp = pdfPage.getViewport({ scale });
        const canvas = canvasRef.current;
        if (!canvas || cancelled) return;
        const ctx = canvas.getContext("2d");
        if (!ctx) return;
        canvas.height = vp.height;
        canvas.width = vp.width;
        await pdfPage.render({ canvasContext: ctx, viewport: vp, canvas }).promise;
        const base = pdfPage.getViewport({ scale: 1 });
        if (!cancelled) {
          setViewport({
            width: vp.width,
            height: vp.height,
            pdfWidth: base.width,
            pdfHeight: base.height,
          });
          setReady(true);
        }
      } catch (e) {
        if (!cancelled) setError(e instanceof Error ? e.message : "Viewer failed");
      }
    }
    void load();
    return () => {
      cancelled = true;
    };
  }, [fileId, page, scale]);

  const toPdfCoords = (clientX: number, clientY: number) => {
    const overlay = overlayRef.current;
    if (!overlay || !viewport) return null;
    const rect = overlay.getBoundingClientRect();
    const x = ((clientX - rect.left) / rect.width) * viewport.width;
    const y = ((clientY - rect.top) / rect.height) * viewport.height;
    const pdfX = (x / viewport.width) * viewport.pdfWidth;
    const pdfY = ((viewport.height - y) / viewport.height) * viewport.pdfHeight;
    return { canvasX: x, canvasY: y, pdfX, pdfY };
  };

  const onPointerDown = (e: React.PointerEvent) => {
    if (mode === "pan" || !viewport) return;
    const coords = toPdfCoords(e.clientX, e.clientY);
    if (!coords) return;
    if (mode === "text") {
      pushHistory([
        ...annotations,
        {
          type: "text",
          page,
          x: coords.pdfX,
          y: coords.pdfY,
          text: textValue.trim() || "Note",
          size: 14,
          color: "#111111",
        },
      ]);
      return;
    }
    setDraft({ x0: coords.canvasX, y0: coords.canvasY, x1: coords.canvasX, y1: coords.canvasY });
    (e.target as HTMLElement).setPointerCapture(e.pointerId);
  };

  const onPointerMove = (e: React.PointerEvent) => {
    if (!draft) return;
    const coords = toPdfCoords(e.clientX, e.clientY);
    if (!coords) return;
    setDraft({ ...draft, x1: coords.canvasX, y1: coords.canvasY });
  };

  const onPointerUp = () => {
    if (!draft || !viewport) return;
    const x = Math.min(draft.x0, draft.x1);
    const y = Math.min(draft.y0, draft.y1);
    const w = Math.abs(draft.x1 - draft.x0);
    const h = Math.abs(draft.y1 - draft.y0);
    setDraft(null);
    if (w < 4 || h < 4) return;
    const pdfX = (x / viewport.width) * viewport.pdfWidth;
    const pdfW = (w / viewport.width) * viewport.pdfWidth;
    const pdfH = (h / viewport.height) * viewport.pdfHeight;
    const pdfY = ((viewport.height - (y + h)) / viewport.height) * viewport.pdfHeight;
    if (mode === "highlight") {
      pushHistory([
        ...annotations,
        {
          type: "highlight",
          page,
          x: pdfX,
          y: pdfY,
          width: pdfW,
          height: pdfH,
          color: "#ffe566",
          opacity: 0.35,
        },
      ]);
    } else if (mode === "redact") {
      pushHistory([
        ...annotations,
        {
          type: "rect",
          page,
          x: pdfX,
          y: pdfY,
          width: pdfW,
          height: pdfH,
          color: "#000000",
        },
      ]);
    }
  };

  const saveAnnotated = async () => {
    setSaving(true);
    try {
      const highlightAndText = annotations.filter((a) => a.type === "text" || a.type === "highlight");
      const blackRects = annotations.filter((a) => a.type === "rect" && a.color === "#000000");
      const otherRects = annotations.filter((a) => a.type === "rect" && a.color !== "#000000");

      let currentFileId = fileId;
      const annotatePayload = [...highlightAndText, ...otherRects];
      if (annotatePayload.length) {
        const queued = await api.process("annotate_pdf", [currentFileId], {
          annotations: annotatePayload,
        });
        const job = await api.waitForJob(queued.id);
        if (job.status !== "succeeded" || !job.output_file?.id) {
          throw new Error(job.error_message || "Annotate failed");
        }
        currentFileId = job.output_file.id;
        window.open(api.downloadUrl(job.id), "_blank");
      }
      if (blackRects.length) {
        const queued = await api.process("redact_pdf", [currentFileId], {
          regions: blackRects.map((r) => ({
            page: r.page,
            x: r.x,
            y: r.y,
            width: r.width,
            height: r.height,
          })),
        });
        const job = await api.waitForJob(queued.id);
        if (job.status !== "succeeded") {
          throw new Error(job.error_message || "Redact failed");
        }
        window.open(api.downloadUrl(job.id), "_blank");
      }
      if (!annotatePayload.length && !blackRects.length) {
        throw new Error("Add at least one annotation first");
      }
      pushToast({ type: "success", message: "Saved — download opened" });
    } catch (err) {
      pushToast({ type: "error", message: err instanceof Error ? err.message : "Save failed" });
    } finally {
      setSaving(false);
    }
  };

  return (
    <section>
      <Link to="/dashboard" className="text-[var(--color-accent)]">
        ← Dashboard
      </Link>
      <h1 className="mt-3 font-[family-name:var(--font-display)] text-2xl font-bold">PDF editor</h1>
      <p className="text-sm text-[#5c7169]">
        Add notes and highlights, undo/redo, then save. Redact mode burns content-removing black boxes.
      </p>

      <div className="mt-4 flex flex-wrap items-center gap-2 text-sm">
        {(["highlight", "text", "redact", "pan"] as ToolMode[]).map((m) => (
          <button
            key={m}
            type="button"
            onClick={() => setMode(m)}
            className={`rounded-full border px-3 py-1.5 capitalize ${
              mode === m
                ? "border-[var(--color-brand)] bg-[var(--color-brand)] text-[#f4faf6]"
                : "border-[var(--color-line)]"
            }`}
          >
            {m}
          </button>
        ))}
        <button type="button" className="rounded-full border border-[var(--color-line)] px-3 py-1.5" onClick={undo} disabled={!past.length}>
          Undo
        </button>
        <button type="button" className="rounded-full border border-[var(--color-line)] px-3 py-1.5" onClick={redo} disabled={!future.length}>
          Redo
        </button>
        <button
          type="button"
          className="rounded-full bg-[var(--color-brand)] px-3 py-1.5 font-semibold text-[#f4faf6] disabled:opacity-50"
          onClick={() => void saveAnnotated()}
          disabled={saving || !annotations.length}
        >
          {saving ? "Saving…" : "Save PDF"}
        </button>
      </div>

      {mode === "text" && (
        <label className="mt-3 grid max-w-sm gap-1 text-sm font-semibold">
          Note text
          <input
            className="rounded-lg border border-[var(--color-line)] px-3 py-2"
            value={textValue}
            onChange={(e) => setTextValue(e.target.value)}
          />
        </label>
      )}

      <div className="mt-3 flex items-center gap-3 text-sm">
        <button
          type="button"
          className="rounded-full border border-[var(--color-line)] px-3 py-1"
          disabled={page <= 1}
          onClick={() => setPage((p) => Math.max(1, p - 1))}
        >
          Prev
        </button>
        <span>
          Page {page} / {pageCount}
        </span>
        <button
          type="button"
          className="rounded-full border border-[var(--color-line)] px-3 py-1"
          disabled={page >= pageCount}
          onClick={() => setPage((p) => Math.min(pageCount, p + 1))}
        >
          Next
        </button>
        <span className="text-[#5c7169]">{annotations.length} mark(s)</span>
      </div>

      {error && <p className="mt-3 text-[var(--color-danger)]">{error}</p>}
      {!ready && !error && <p className="mt-3 text-sm text-[#5c7169]">Rendering…</p>}

      <div className="relative mt-4 inline-block max-w-full overflow-auto rounded-xl border border-[var(--color-line)] bg-white p-2">
        <canvas ref={canvasRef} className="block max-w-full" />
        <canvas
          ref={overlayRef}
          className="absolute left-2 top-2 max-w-full"
          style={{ cursor: mode === "pan" ? "default" : "crosshair" }}
          onPointerDown={onPointerDown}
          onPointerMove={onPointerMove}
          onPointerUp={onPointerUp}
        />
      </div>
    </section>
  );
}
