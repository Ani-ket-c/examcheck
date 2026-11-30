"""File storage service.

Pattern adapted from GradeMate app/core/storage.py:
  - Relative paths in DB, resolved against STORAGE_ROOT
  - Stage/publish/discard for atomic writes
"""

from __future__ import annotations
import os
import tempfile
from pathlib import Path
from app.config import get_settings


def get_storage_root() -> Path:
    root = get_settings().storage_root.resolve()
    root.mkdir(parents=True, exist_ok=True)
    return root


def resolve(relative_path: str) -> Path:
    root = get_storage_root()
    absolute = (root / relative_path).resolve()
    if not str(absolute).startswith(str(root)):
        raise ValueError(f"Path {relative_path!r} escapes the storage root")
    return absolute


def ensure_parent(relative_path: str) -> Path:
    absolute = resolve(relative_path)
    absolute.parent.mkdir(parents=True, exist_ok=True)
    return absolute


def stage(relative_path: str, content: bytes) -> Path:
    """Write to temp file. Call publish() after DB commit."""
    target = ensure_parent(relative_path)
    handle, scratch = tempfile.mkstemp(dir=target.parent, suffix=".part")
    try:
        with os.fdopen(handle, "wb") as f:
            f.write(content)
    except BaseException:
        Path(scratch).unlink(missing_ok=True)
        raise
    return Path(scratch)


def publish(staged_path: Path, relative_path: str) -> Path:
    """Atomically move staged file to final location."""
    target = resolve(relative_path)
    os.replace(staged_path, target)
    return target


def discard(staged_path: Path) -> None:
    Path(staged_path).unlink(missing_ok=True)


def write_file(relative_path: str, content: bytes) -> Path:
    """One-shot write (stage + publish)."""
    return publish(stage(relative_path, content), relative_path)


def delete_file(relative_path: str) -> None:
    resolve(relative_path).unlink(missing_ok=True)


def booklet_image_path(booklet_id: str, page_number: int) -> str:
    """Canonical relative path for a booklet page image."""
    return f"booklets/{booklet_id}/page_{page_number}.png"
