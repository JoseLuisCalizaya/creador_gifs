"""Formatos de imagen que admite la aplicacion."""

from __future__ import annotations

from pathlib import Path

SUPPORTED_EXTENSIONS = (
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
    ".bmp",
    ".gif",
    ".tif",
    ".tiff",
)


def is_supported_image(path: str | Path) -> bool:
    """Indica si la extension del archivo es una imagen admitida."""
    return Path(path).suffix.lower() in SUPPORTED_EXTENSIONS
