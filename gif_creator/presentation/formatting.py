"""Convierte numeros en texto legible para la interfaz."""

from __future__ import annotations


def format_size(num_bytes: int) -> str:
    """Pasa un tamano en bytes a B, KB, MB o GB con un decimal."""
    size = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024 or unit == "GB":
            if unit == "B":
                return f"{int(size)} {unit}"
            return f"{size:.1f} {unit}".replace(".", ",")
        size /= 1024
    return f"{size:.1f} GB"


def format_fps(duration_ms: int) -> str:
    """Calcula los fotogramas por segundo equivalentes a una duracion."""
    fps = 1000 / duration_ms
    return f"≈ {fps:.1f} fps".replace(".", ",")
