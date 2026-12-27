"""Opciones para armar un gif."""

from __future__ import annotations

from dataclasses import dataclass

from .constants import (
    DEFAULT_DURATION_MS,
    MAX_DURATION_MS,
    MAX_HEIGHT,
    MAX_WIDTH,
    MIN_DURATION_MS,
)


@dataclass(frozen=True)
class GifOptions:
    """Reune y valida los ajustes con los que se exporta el gif."""

    duration_ms: int = DEFAULT_DURATION_MS
    loop: int = 0  # 0 es bucle infinito; N son repeticiones extra
    width: int | None = None
    height: int | None = None
    background: tuple[int, int, int] | None = (255, 255, 255)
    optimize: bool = True

    def __post_init__(self) -> None:
        """Revisa que cada ajuste este dentro de los limites permitidos."""
        if not MIN_DURATION_MS <= self.duration_ms <= MAX_DURATION_MS:
            raise ValueError(
                f"La duración debe estar entre {MIN_DURATION_MS} y {MAX_DURATION_MS} ms."
            )
        if self.loop < 0:
            raise ValueError("El número de repeticiones no puede ser negativo.")
        if self.width is not None and not 1 <= self.width <= MAX_WIDTH:
            raise ValueError(f"El ancho debe estar entre 1 y {MAX_WIDTH} px.")
        if self.height is not None and not 1 <= self.height <= MAX_HEIGHT:
            raise ValueError(f"El alto debe estar entre 1 y {MAX_HEIGHT} px.")
        if self.background is not None and not _is_valid_rgb(self.background):
            raise ValueError("El color de fondo debe ser una tupla RGB (0-255).")


def _is_valid_rgb(color: tuple[int, ...]) -> bool:
    """Comprueba que el color tenga tres canales entre 0 y 255."""
    return len(color) == 3 and all(0 <= channel <= 255 for channel in color)
