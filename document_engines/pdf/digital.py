from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

from document_engines.pdf.organize import EngineError

_FIELD_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,63}$")


def _require_pyhanko():
    try:
        from pyhanko.sign import signers
        from pyhanko.sign.signers.pdf_signer import PdfSignatureMetadata, PdfSigner
        from pyhanko.pdf_utils.incremental_writer import IncrementalPdfFileWriter
    except ImportError as exc:  # pragma: no cover
        raise EngineError(
            "ENGINE_MISSING",
            "pyhanko is required for certificate digital signatures. pip install pyhanko",
        ) from exc
    return signers, PdfSignatureMetadata, PdfSigner, IncrementalPdfFileWriter


def _make_self_signed_p12(*, common_name: str, passphrase: bytes) -> bytes:
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.hazmat.primitives.serialization import pkcs12
    from cryptography.x509.oid import NameOID

    cn = (common_name or "Document Studio Signer").strip()[:64] or "Document Studio Signer"
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, cn)])
    now = datetime.now(timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=1))
        .not_valid_after(now + timedelta(days=365))
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .sign(key, hashes.SHA256())
    )
    return pkcs12.serialize_key_and_certificates(
        name=b"document-studio-signer",
        key=key,
        cert=cert,
        cas=None,
        encryption_algorithm=serialization.BestAvailableEncryption(passphrase),
    )


def digital_sign_pdf(
    src: Path,
    output: Path,
    *,
    pkcs12_path: Path | None = None,
    pkcs12_password: str = "",
    common_name: str = "Document Studio Signer",
    field_name: str = "Signature1",
    reason: str = "Document approval",
    location: str = "",
) -> Path:
    """
    Apply a PKCS#7 / CMS digital signature using pyHanko.

    If no PKCS#12 credential is provided, an ephemeral self-signed certificate
    is generated (suitable for local/dev; not a trusted CA signature).
    """
    signers, PdfSignatureMetadata, PdfSigner, IncrementalPdfFileWriter = _require_pyhanko()

    if not src.exists() or src.stat().st_size <= 0:
        raise EngineError("INVALID_INPUT", "Input PDF is missing or empty.")
    if not src.read_bytes().startswith(b"%PDF"):
        raise EngineError("INVALID_PDF", "Input is not a PDF.")

    field = (field_name or "Signature1").strip()
    if not _FIELD_RE.match(field):
        raise EngineError("INVALID_FIELD", "field_name must be alphanumeric (start with a letter).")

    passphrase = (pkcs12_password or "").encode("utf-8")
    try:
        if pkcs12_path is not None:
            if not pkcs12_path.exists() or pkcs12_path.stat().st_size <= 0:
                raise EngineError("INVALID_CREDENTIAL", "PKCS#12 file is missing or empty.")
            p12_bytes = pkcs12_path.read_bytes()
            if not passphrase:
                # Try empty password first for unencrypted P12s.
                passphrase = b""
        else:
            if not passphrase:
                passphrase = b"document-studio-ephemeral"
            p12_bytes = _make_self_signed_p12(common_name=common_name, passphrase=passphrase)

        try:
            signer = signers.SimpleSigner.load_pkcs12_data(
                p12_bytes,
                other_certs=[],
                passphrase=passphrase if passphrase else None,
            )
        except Exception as exc:  # noqa: BLE001
            raise EngineError(
                "INVALID_CREDENTIAL",
                f"Could not load PKCS#12 credential (check password): {exc}",
            ) from exc
        if signer is None:
            raise EngineError("INVALID_CREDENTIAL", "Could not load PKCS#12 credential.")
    except EngineError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise EngineError("SIGN_SETUP_FAILED", f"Could not prepare signer: {exc}") from exc

    meta = PdfSignatureMetadata(
        field_name=field,
        reason=(reason or "Document approval")[:200],
        location=(location or "")[:200] or None,
    )

    output.parent.mkdir(parents=True, exist_ok=True)
    try:
        with src.open("rb") as inf:
            writer = IncrementalPdfFileWriter(inf)
            with output.open("wb") as outf:
                PdfSigner(meta, signer=signer).sign_pdf(writer, output=outf)
    except EngineError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise EngineError("SIGN_FAILED", f"Digital signature failed: {exc}") from exc

    if not output.exists() or output.stat().st_size <= 0:
        raise EngineError("OUTPUT_INVALID", "Digital signature produced empty output.")
    if not output.read_bytes().startswith(b"%PDF"):
        raise EngineError("OUTPUT_INVALID", "Digital signature output is not a PDF.")
    return output


def has_signature_fields(src: Path) -> bool:
    """Best-effort check that a signed PDF contains a signature dictionary."""
    data = src.read_bytes()
    return b"/Type /Sig" in data or b"/Type/Sig" in data or b"ByteRange" in data
