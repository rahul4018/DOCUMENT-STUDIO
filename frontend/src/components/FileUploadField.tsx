import { useId, useRef, useState, type DragEvent } from "react";

type Props = {
  accept: string;
  multiple?: boolean;
  label: string;
  required?: boolean;
  files: File[];
  onChange: (files: File[]) => void;
};

function UploadIcon() {
  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 48 48"
      className="h-12 w-12 text-[var(--color-accent)]"
      fill="none"
      stroke="currentColor"
      strokeWidth="2.25"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d="M24 32V12" />
      <path d="M16 18l8-8 8 8" />
      <path d="M10 34v4a4 4 0 0 0 4 4h20a4 4 0 0 0 4-4v-4" />
    </svg>
  );
}

export function FileUploadField({ accept, multiple, label, required, files, onChange }: Props) {
  const inputId = useId();
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);

  function takeFiles(list: FileList | null) {
    onChange(Array.from(list || []));
  }

  function onDrop(e: DragEvent) {
    e.preventDefault();
    setDragging(false);
    takeFiles(e.dataTransfer.files);
  }

  return (
    <div className="grid gap-2">
      <p className="text-sm font-semibold text-[var(--color-ink)]">{label}</p>
      <label
        htmlFor={inputId}
        onDragEnter={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={onDrop}
        className={[
          "flex cursor-pointer flex-col items-center justify-center gap-2 rounded-xl border-2 border-dashed px-4 py-8 text-center transition",
          dragging
            ? "border-[var(--color-accent)] bg-[color-mix(in_srgb,var(--color-accent)_16%,transparent)]"
            : "border-[var(--color-line)] bg-[var(--color-card)] hover:border-[var(--color-mint)] hover:bg-[color-mix(in_srgb,var(--color-mint)_10%,var(--color-card))]",
        ].join(" ")}
      >
        <UploadIcon />
        <span className="text-base font-bold text-[var(--color-ink)]">
          {files.length ? "Replace files" : "Click to upload"}
        </span>
        <span className="text-sm text-[var(--color-muted)]">or drag and drop here</span>
        <span className="mt-1 rounded-full bg-[var(--color-brand)] px-3 py-1 text-xs font-semibold text-white">
          Browse files
        </span>
        <input
          ref={inputRef}
          id={inputId}
          className="sr-only"
          type="file"
          accept={accept}
          multiple={multiple}
          required={required && files.length === 0}
          onChange={(e) => takeFiles(e.target.files)}
        />
      </label>
      {files.length > 0 && (
        <ul className="rounded-lg border border-[var(--color-line)] bg-[var(--color-card)] px-3 py-2 text-sm text-[var(--color-ink)]">
          {files.map((f) => (
            <li key={`${f.name}-${f.size}-${f.lastModified}`} className="flex justify-between gap-2 py-1">
              <span className="truncate font-medium">{f.name}</span>
              <span className="shrink-0 text-[var(--color-muted)]">{(f.size / 1024).toFixed(1)} KB</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
