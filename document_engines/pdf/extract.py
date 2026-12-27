from __future__ import annotations

import csv
import json
from pathlib import Path

from document_engines.pdf.organize import EngineError, _open_reader


def pdf_to_txt(src: Path, output: Path) -> Path:
    reader = _open_reader(src)
    parts: list[str] = []
    for i, page in enumerate(reader.pages, start=1):
        try:
            text = page.extract_text() or ""
        except Exception:  # noqa: BLE001
            text = ""
        parts.append(f"--- Page {i} ---\n{text}".rstrip())
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n\n".join(parts) + "\n", encoding="utf-8")
    if output.stat().st_size <= 0:
        raise EngineError("OUTPUT_INVALID", "Text extraction produced empty output.")
    return output


def pdf_tables_to_csv(src: Path, output: Path) -> Path:
    try:
        import pdfplumber
    except ImportError as exc:  # pragma: no cover
        raise EngineError("ENGINE_MISSING", "pdfplumber is required for table extraction.") from exc

    rows_out: list[list[str]] = []
    try:
        with pdfplumber.open(str(src)) as pdf:
            if not pdf.pages:
                raise EngineError("EMPTY_PDF", "PDF has no pages.")
            for page_index, page in enumerate(pdf.pages, start=1):
                tables = page.extract_tables() or []
                for t_index, table in enumerate(tables, start=1):
                    rows_out.append([f"# page={page_index} table={t_index}"])
                    for row in table:
                        rows_out.append([(cell or "").strip() if cell is not None else "" for cell in row])
                    rows_out.append([])
    except EngineError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise EngineError("EXTRACT_FAILED", f"Table extraction failed: {exc}") from exc

    if len(rows_out) <= 1:
        raise EngineError("NO_TABLES", "No tables detected in this PDF.")

    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        for row in rows_out:
            writer.writerow(row)
    return output


def pdf_tables_to_xlsx(src: Path, output: Path) -> Path:
    try:
        import pdfplumber
        from openpyxl import Workbook
    except ImportError as exc:  # pragma: no cover
        raise EngineError("ENGINE_MISSING", "pdfplumber and openpyxl are required.") from exc

    wb = Workbook()
    default = wb.active
    wb.remove(default)
    wrote = 0
    try:
        with pdfplumber.open(str(src)) as pdf:
            for page_index, page in enumerate(pdf.pages, start=1):
                tables = page.extract_tables() or []
                for t_index, table in enumerate(tables, start=1):
                    ws = wb.create_sheet(title=f"p{page_index}_t{t_index}"[:31])
                    for r_i, row in enumerate(table, start=1):
                        for c_i, cell in enumerate(row, start=1):
                            ws.cell(row=r_i, column=c_i, value=(cell or "").strip() if cell is not None else "")
                    wrote += 1
    except Exception as exc:  # noqa: BLE001
        raise EngineError("EXTRACT_FAILED", f"Excel extraction failed: {exc}") from exc

    if wrote == 0:
        raise EngineError("NO_TABLES", "No tables detected in this PDF.")
    output.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output)
    return output


def pdf_to_json_text(src: Path, output: Path) -> Path:
    reader = _open_reader(src)
    pages = []
    for i, page in enumerate(reader.pages, start=1):
        try:
            text = page.extract_text() or ""
        except Exception:  # noqa: BLE001
            text = ""
        pages.append({"page": i, "text": text})
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps({"pages": pages}, ensure_ascii=False, indent=2), encoding="utf-8")
    return output
