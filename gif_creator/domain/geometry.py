"""Reglas de geometria para encajar los fotogramas en el lienzo."""

from __future__ import annotations

Size = tuple[int, int]


def canvas_size(
    base: Size,
    width: int | None,
    height: int | None,
) -> Size:
    """Calcula el lienzo final a partir del primer fotograma y los ajustes."""
    base_width, base_height = base
    if width is None and height is None:
        return base
    if width is not None and height is not None:
        return width, height
    if width is not None:
        return width, max(1, round(width * base_height / base_width))
    assert height is not None
    return max(1, round(height * base_width / base_height)), height


def centered_offset(frame: Size, canvas: Size) -> Size:
    """Calcula el desplazamiento que centra un fotograma dentro del lienzo."""
    return (
        (canvas[0] - frame[0]) // 2,
        (canvas[1] - frame[1]) // 2,
    )
