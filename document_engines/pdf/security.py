from __future__ import annotations

from pathlib import Path

from pypdf import PdfReader, PdfWriter
from pypdf.constants import UserAccessPermissions

from document_engines.pdf.organize import EngineError


def _build_permissions(
    *,
    allow_print: bool = True,
    allow_copy: bool = True,
    allow_modify: bool = False,
    allow_annotate: bool = False,
    allow_forms: bool = False,
    allow_assemble: bool = False,
) -> UserAccessPermissions | None:
    # Start from no permissions then OR flags that are allowed.
    # If all True defaults for print/copy, still return an explicit set.
    perms = UserAccessPermissions(0)
    if allow_print:
        perms |= UserAccessPermissions.PRINT
        perms |= UserAccessPermissions.PRINT_TO_REPRESENTATION
    if allow_copy:
        perms |= UserAccessPermissions.EXTRACT
        perms |= UserAccessPermissions.EXTRACT_TEXT_AND_GRAPHICS
    if allow_modify:
        perms |= UserAccessPermissions.MODIFY
    if allow_annotate:
        perms |= UserAccessPermissions.ADD_OR_MODIFY
    if allow_forms:
        perms |= UserAccessPermissions.FILL_FORM_FIELDS
    if allow_assemble:
        perms |= UserAccessPermissions.ASSEMBLE_DOC
    return perms


def protect_pdf(
    src: Path,
    output: Path,
    *,
    user_password: str,
    owner_password: str | None = None,
    allow_print: bool = True,
    allow_copy: bool = True,
    allow_modify: bool = False,
    allow_annotate: bool = False,
    allow_forms: bool = False,
    allow_assemble: bool = False,
) -> Path:
    if not user_password:
        raise EngineError("MISSING_PASSWORD", "Opening password is required.")
    if len(user_password) < 4:
        raise EngineError("WEAK_PASSWORD", "Opening password must be at least 4 characters.")
    try:
        reader = PdfReader(str(src))
    except Exception as exc:  # noqa: BLE001
        raise EngineError("INVALID_PDF", f"Could not read PDF: {exc}") from exc
    if getattr(reader, "is_encrypted", False):
        raise EngineError("ALREADY_ENCRYPTED", "PDF is already encrypted. Unlock it first.")
    if len(reader.pages) == 0:
        raise EngineError("EMPTY_PDF", "PDF has no pages.")

    writer = PdfWriter()
    for page in reader.pages:
        writer.add_page(page)
    owner = owner_password or user_password
    permissions = _build_permissions(
        allow_print=allow_print,
        allow_copy=allow_copy,
        allow_modify=allow_modify,
        allow_annotate=allow_annotate,
        allow_forms=allow_forms,
        allow_assemble=allow_assemble,
    )
    try:
        writer.encrypt(
            user_password=user_password,
            owner_password=owner,
            algorithm="AES-256",
            permissions_flag=permissions,
        )
    except Exception as exc:  # noqa: BLE001
        raise EngineError(
            "ENCRYPT_FAILED",
            f"Could not encrypt PDF (install cryptography for AES-256): {exc}",
        ) from exc
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("wb") as fh:
        writer.write(fh)
    if output.stat().st_size <= 0:
        raise EngineError("OUTPUT_INVALID", "Protect produced empty output.")
    return output


def unlock_pdf(src: Path, output: Path, *, password: str) -> Path:
    """Authorized unlock only — requires the correct password. No cracking."""
    if not password:
        raise EngineError("MISSING_PASSWORD", "Current opening password is required.")
    try:
        reader = PdfReader(str(src))
    except Exception as exc:  # noqa: BLE001
        raise EngineError("INVALID_PDF", f"Could not read PDF: {exc}") from exc

    if not getattr(reader, "is_encrypted", False):
        raise EngineError("NOT_ENCRYPTED", "PDF is not password-protected.")

    result = reader.decrypt(password)
    if result == 0:
        raise EngineError("BAD_PASSWORD", "Incorrect password. Authorized unlock failed.")

    writer = PdfWriter()
    for page in reader.pages:
        writer.add_page(page)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("wb") as fh:
        writer.write(fh)
    if output.stat().st_size <= 0:
        raise EngineError("OUTPUT_INVALID", "Unlock produced empty output.")
    return output
