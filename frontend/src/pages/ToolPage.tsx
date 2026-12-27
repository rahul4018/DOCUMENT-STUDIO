import { useMutation, useQuery } from "@tanstack/react-query";
import { useMemo, useState, type FormEvent } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../services/api";
import { useToast } from "../stores/toast";

const RANGE_TOOLS = new Set(["split_pdf", "remove_pages", "extract_pages", "duplicate_pages"]);

export function ToolPage() {
  const { toolId = "" } = useParams();
  const pushToast = useToast((s) => s.push);
  const { data: tools } = useQuery({
    queryKey: ["tools"],
    queryFn: async () => (await api.tools()).tools,
  });
  const tool = tools?.find((t) => t.id === toolId);
  const [files, setFiles] = useState<File[]>([]);
  const [ranges, setRanges] = useState("1-1");
  const [order, setOrder] = useState("1,2");
  const [angle, setAngle] = useState(90);
  const [format, setFormat] = useState("png");
  const [dpi, setDpi] = useState(150);
  const [password, setPassword] = useState("");
  const [ownerPassword, setOwnerPassword] = useState("");
  const [afterPage, setAfterPage] = useState(0);
  const [blankCount, setBlankCount] = useState(1);
  const [allowPrint, setAllowPrint] = useState(true);
  const [allowCopy, setAllowCopy] = useState(true);
  const [allowModify, setAllowModify] = useState(false);
  const [watermarkText, setWatermarkText] = useState("CONFIDENTIAL");
  const [pageStart, setPageStart] = useState(1);
  const [signPage, setSignPage] = useState(1);
  const [ocrLanguage, setOcrLanguage] = useState("eng");
  const [annotationsJson, setAnnotationsJson] = useState(
    '[{"type":"text","page":1,"x":72,"y":720,"text":"Note","size":14}]',
  );
  const [regionsJson, setRegionsJson] = useState(
    '[{"page":1,"x":72,"y":700,"width":200,"height":40}]',
  );
  const [fieldsJson, setFieldsJson] = useState('{"Name":"Ada Lovelace"}');
  const [signCommonName, setSignCommonName] = useState("Document Studio Signer");
  const [signReason, setSignReason] = useState("Document approval");
  const [p12Password, setP12Password] = useState("");
  const [jobId, setJobId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const accept = useMemo(
    () => (tool ? tool.accepted_extensions.join(",") : ".pdf"),
    [tool],
  );

  const mutation = useMutation({
    mutationFn: async () => {
      if (!tool) throw new Error("Unknown tool");
      const uploaded = [];
      for (const file of files) {
        uploaded.push(await api.upload(file));
      }
      const options: Record<string, unknown> = {};
      if (RANGE_TOOLS.has(tool.id) || tool.id === "insert_pages_from_pdf") {
        if (ranges) options.ranges = ranges;
      }
      if (tool.id === "organize_pdf") options.order = order;
      if (tool.id === "rotate_pdf") options.angle = angle;
      if (tool.id === "pdf_to_images") {
        options.format = format;
        options.dpi = dpi;
      }
      if (tool.id === "protect_pdf" || tool.id === "unlock_pdf") options.password = password;
      if (tool.id === "protect_pdf") {
        if (ownerPassword) options.owner_password = ownerPassword;
        options.allow_print = allowPrint;
        options.allow_copy = allowCopy;
        options.allow_modify = allowModify;
      }
      if (tool.id === "insert_blank_pages" || tool.id === "insert_pages_from_pdf") {
        options.after_page = afterPage;
      }
      if (tool.id === "insert_blank_pages") options.count = blankCount;
      if (tool.id === "watermark_pdf") options.text = watermarkText;
      if (tool.id === "page_numbers") options.start = pageStart;
      if (tool.id === "electronic_sign") options.page = signPage;
      if (tool.id === "ocr_pdf") options.language = ocrLanguage;
      if (tool.id === "annotate_pdf") options.annotations = JSON.parse(annotationsJson);
      if (tool.id === "redact_pdf") options.regions = JSON.parse(regionsJson);
      if (tool.id === "fill_pdf_form") options.fields = JSON.parse(fieldsJson);
      if (tool.id === "digital_sign") {
        options.common_name = signCommonName;
        options.reason = signReason;
        if (p12Password) options.p12_password = p12Password;
      }
      const queued = await api.process(
        tool.id,
        uploaded.map((f) => f.id),
        options,
      );
      return api.waitForJob(queued.id);
    },
    onSuccess: (job) => {
      setJobId(job.id);
      setError(null);
      if (job.status === "failed") {
        const msg = job.error_message || job.error_code || "Processing failed";
        setError(msg);
        pushToast({ type: "error", message: msg });
      } else if (job.status === "succeeded") {
        pushToast({ type: "success", message: "Processing completed" });
      } else {
        const msg = `Unexpected job status: ${job.status}`;
        setError(msg);
        pushToast({ type: "error", message: msg });
      }
    },
    onError: (err: Error) => {
      setError(err.message);
      pushToast({ type: "error", message: err.message });
    },
  });

  if (!tool && tools) {
    return (
      <div>
        <p className="text-[var(--color-danger)]">Unknown tool.</p>
        <Link to="/">Back</Link>
      </div>
    );
  }

  return (
    <section>
      <Link to="/" className="text-[var(--color-teal)]">
        ← All tools
      </Link>
      <h1 className="mt-3 font-[family-name:var(--font-display)] text-3xl font-bold">
        {tool?.name || "Loading…"}
      </h1>
      <p className="mt-2 max-w-xl text-[#3f524c] dark:text-[#c5d4cb]">{tool?.description}</p>
      {tool?.status === "blocked" && (
        <p className="mt-2 rounded-lg bg-amber-50 px-3 py-2 text-sm text-amber-900">
          This tool needs host engines (e.g. Tesseract). See scripts/windows/install-ocr-deps.ps1.
        </p>
      )}

      <form
        className="mt-6 grid max-w-lg gap-3 rounded-xl border border-[var(--color-line)] bg-[#f7faf7] p-4 dark:bg-[#1a2c28]"
        onSubmit={(e: FormEvent) => {
          e.preventDefault();
          mutation.mutate();
        }}
      >
        <label className="grid gap-1 text-sm font-semibold">
          Files ({tool?.min_files}–{tool?.max_files})
          <input
            type="file"
            accept={accept}
            multiple={(tool?.max_files || 1) > 1}
            required
            onChange={(e) => setFiles(Array.from(e.target.files || []))}
          />
        </label>

        {(RANGE_TOOLS.has(toolId) || toolId === "insert_pages_from_pdf") && (
          <label className="grid gap-1 text-sm font-semibold">
            Page ranges {toolId === "insert_pages_from_pdf" ? "(donor, optional)" : ""}
            <input
              className="rounded-lg border border-[var(--color-line)] px-3 py-2 font-normal"
              value={ranges}
              onChange={(e) => setRanges(e.target.value)}
              placeholder="1-3,5"
              required={toolId !== "insert_pages_from_pdf"}
            />
          </label>
        )}

        {toolId === "organize_pdf" && (
          <label className="grid gap-1 text-sm font-semibold">
            New page order
            <input
              className="rounded-lg border border-[var(--color-line)] px-3 py-2 font-normal"
              value={order}
              onChange={(e) => setOrder(e.target.value)}
              required
            />
          </label>
        )}

        {toolId === "rotate_pdf" && (
          <label className="grid gap-1 text-sm font-semibold">
            Angle
            <select
              className="rounded-lg border border-[var(--color-line)] px-3 py-2 font-normal"
              value={angle}
              onChange={(e) => setAngle(Number(e.target.value))}
            >
              <option value={90}>90°</option>
              <option value={180}>180°</option>
              <option value={270}>270°</option>
            </select>
          </label>
        )}

        {(toolId === "insert_blank_pages" || toolId === "insert_pages_from_pdf") && (
          <label className="grid gap-1 text-sm font-semibold">
            After page (0 = before first)
            <input
              className="rounded-lg border border-[var(--color-line)] px-3 py-2 font-normal"
              type="number"
              min={0}
              value={afterPage}
              onChange={(e) => setAfterPage(Number(e.target.value))}
              required
            />
          </label>
        )}

        {toolId === "insert_blank_pages" && (
          <label className="grid gap-1 text-sm font-semibold">
            Blank page count
            <input
              className="rounded-lg border border-[var(--color-line)] px-3 py-2 font-normal"
              type="number"
              min={1}
              max={50}
              value={blankCount}
              onChange={(e) => setBlankCount(Number(e.target.value))}
            />
          </label>
        )}

        {toolId === "pdf_to_images" && (
          <>
            <label className="grid gap-1 text-sm font-semibold">
              Format
              <select
                className="rounded-lg border border-[var(--color-line)] px-3 py-2 font-normal"
                value={format}
                onChange={(e) => setFormat(e.target.value)}
              >
                <option value="png">PNG</option>
                <option value="jpeg">JPEG</option>
              </select>
            </label>
            <label className="grid gap-1 text-sm font-semibold">
              DPI
              <input
                className="rounded-lg border border-[var(--color-line)] px-3 py-2 font-normal"
                type="number"
                min={72}
                max={300}
                value={dpi}
                onChange={(e) => setDpi(Number(e.target.value))}
              />
            </label>
          </>
        )}

        {(toolId === "protect_pdf" || toolId === "unlock_pdf") && (
          <label className="grid gap-1 text-sm font-semibold">
            {toolId === "protect_pdf" ? "Opening password" : "Current password"}
            <input
              className="rounded-lg border border-[var(--color-line)] px-3 py-2 font-normal"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              minLength={4}
            />
          </label>
        )}

        {toolId === "watermark_pdf" && (
          <label className="grid gap-1 text-sm font-semibold">
            Watermark text
            <input
              className="rounded-lg border border-[var(--color-line)] px-3 py-2 font-normal"
              value={watermarkText}
              onChange={(e) => setWatermarkText(e.target.value)}
              required
            />
          </label>
        )}

        {toolId === "page_numbers" && (
          <label className="grid gap-1 text-sm font-semibold">
            Start number
            <input
              className="rounded-lg border border-[var(--color-line)] px-3 py-2 font-normal"
              type="number"
              min={1}
              value={pageStart}
              onChange={(e) => setPageStart(Number(e.target.value))}
            />
          </label>
        )}

        {toolId === "electronic_sign" && (
          <label className="grid gap-1 text-sm font-semibold">
            Signature page
            <input
              className="rounded-lg border border-[var(--color-line)] px-3 py-2 font-normal"
              type="number"
              min={1}
              value={signPage}
              onChange={(e) => setSignPage(Number(e.target.value))}
            />
            <span className="text-xs font-normal text-[#5c7169]">
              Visual signature only — not a certificate-backed digital signature.
            </span>
          </label>
        )}

        {toolId === "ocr_pdf" && (
          <label className="grid gap-1 text-sm font-semibold">
            OCR language
            <input
              className="rounded-lg border border-[var(--color-line)] px-3 py-2 font-normal"
              value={ocrLanguage}
              onChange={(e) => setOcrLanguage(e.target.value)}
              placeholder="eng"
            />
          </label>
        )}

        {toolId === "annotate_pdf" && (
          <label className="grid gap-1 text-sm font-semibold">
            Annotations JSON
            <textarea
              className="min-h-28 rounded-lg border border-[var(--color-line)] px-3 py-2 font-mono text-xs font-normal"
              value={annotationsJson}
              onChange={(e) => setAnnotationsJson(e.target.value)}
              required
            />
          </label>
        )}

        {toolId === "redact_pdf" && (
          <label className="grid gap-1 text-sm font-semibold">
            Redaction regions JSON
            <textarea
              className="min-h-28 rounded-lg border border-[var(--color-line)] px-3 py-2 font-mono text-xs font-normal"
              value={regionsJson}
              onChange={(e) => setRegionsJson(e.target.value)}
              required
            />
          </label>
        )}

        {toolId === "fill_pdf_form" && (
          <label className="grid gap-1 text-sm font-semibold">
            Form fields JSON
            <textarea
              className="min-h-24 rounded-lg border border-[var(--color-line)] px-3 py-2 font-mono text-xs font-normal"
              value={fieldsJson}
              onChange={(e) => setFieldsJson(e.target.value)}
              required
            />
          </label>
        )}

        {toolId === "digital_sign" && (
          <>
            <label className="grid gap-1 text-sm font-semibold">
              Signer common name (self-signed if no .p12)
              <input
                className="rounded-lg border border-[var(--color-line)] px-3 py-2 font-normal"
                value={signCommonName}
                onChange={(e) => setSignCommonName(e.target.value)}
              />
            </label>
            <label className="grid gap-1 text-sm font-semibold">
              Reason
              <input
                className="rounded-lg border border-[var(--color-line)] px-3 py-2 font-normal"
                value={signReason}
                onChange={(e) => setSignReason(e.target.value)}
              />
            </label>
            <label className="grid gap-1 text-sm font-semibold">
              PKCS#12 password (if uploading .p12/.pfx)
              <input
                className="rounded-lg border border-[var(--color-line)] px-3 py-2 font-normal"
                type="password"
                value={p12Password}
                onChange={(e) => setP12Password(e.target.value)}
              />
            </label>
            <p className="text-xs text-[#5c7169]">
              Certificate-backed CMS signature. Ephemeral self-signed certs are for local/dev only.
            </p>
          </>
        )}

        {toolId === "protect_pdf" && (
          <>
            <label className="grid gap-1 text-sm font-semibold">
              Owner password (optional)
              <input
                className="rounded-lg border border-[var(--color-line)] px-3 py-2 font-normal"
                type="password"
                value={ownerPassword}
                onChange={(e) => setOwnerPassword(e.target.value)}
              />
            </label>
            <label className="flex items-center gap-2 text-sm font-semibold">
              <input type="checkbox" checked={allowPrint} onChange={(e) => setAllowPrint(e.target.checked)} />
              Allow printing
            </label>
            <label className="flex items-center gap-2 text-sm font-semibold">
              <input type="checkbox" checked={allowCopy} onChange={(e) => setAllowCopy(e.target.checked)} />
              Allow copying
            </label>
            <label className="flex items-center gap-2 text-sm font-semibold">
              <input type="checkbox" checked={allowModify} onChange={(e) => setAllowModify(e.target.checked)} />
              Allow modifications
            </label>
          </>
        )}

        <button
          type="submit"
          disabled={mutation.isPending || files.length === 0}
          className="rounded-full bg-[var(--color-teal)] px-4 py-2 font-bold text-[#f4faf6] disabled:opacity-50"
        >
          {mutation.isPending ? "Processing…" : "Process"}
        </button>
      </form>

      {error && <p className="mt-4 text-[var(--color-danger)]">{error}</p>}
      {jobId && !error && (
        <div className="mt-4 border-l-4 border-[var(--color-mint)] bg-white/60 px-4 py-3 dark:bg-[#1a2c28]/60">
          <p className="font-semibold">Job completed</p>
          <a
            className="mt-2 inline-flex rounded-full bg-[var(--color-teal)] px-4 py-2 font-bold text-[#f4faf6] no-underline"
            href={api.downloadUrl(jobId)}
            download
          >
            Download result
          </a>
        </div>
      )}
    </section>
  );
}
