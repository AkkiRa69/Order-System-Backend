import mimetypes
import os
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException, status


def get_public_base_url() -> str:
    return os.getenv("PUBLIC_BASE_URL", "http://127.0.0.1:8000").rstrip("/")


def get_upload_root() -> Path:
    root = Path(os.getenv("UPLOAD_DIR", "uploads"))
    root.mkdir(parents=True, exist_ok=True)
    return root


def build_display_image_url(image_value: str | None) -> str | None:
    if image_value is None:
        return None

    value = image_value.strip()
    if not value:
        return None
    if value.startswith("http://") or value.startswith("https://"):
        return value

    base_url = get_public_base_url()
    if value.startswith("/"):
        return f"{base_url}{value}"
    return f"{base_url}/{value}"


def save_image_bytes(data: bytes, filename: str, subdir: str, content_type: str | None) -> str:
    if not data:
        raise HTTPException(status_code=400, detail="Image file is empty")

    normalized_content_type = (content_type or "").split(";")[0].strip().lower()
    allow_generic_types = {"", "application/octet-stream", "binary/octet-stream"}
    if (
        normalized_content_type
        and not normalized_content_type.startswith("image/")
        and normalized_content_type not in allow_generic_types
    ):
        raise HTTPException(status_code=400, detail="Only image content types are allowed")

    suffix = Path(filename).suffix.lower()
    if not suffix:
        guessed = mimetypes.guess_extension(normalized_content_type or "")
        suffix = guessed if guessed else ".bin"

    if suffix == ".jpe":
        suffix = ".jpg"

    allowed_exts = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp"}
    if suffix not in allowed_exts:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported image file type",
        )

    upload_root = get_upload_root()
    target_dir = upload_root / subdir
    target_dir.mkdir(parents=True, exist_ok=True)

    generated_name = f"{uuid4().hex}{suffix}"
    destination = target_dir / generated_name
    destination.write_bytes(data)

    return f"/uploads/{subdir}/{generated_name}"
