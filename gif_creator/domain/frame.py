"""Fotograma ya preparado para formar parte del gif."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Frame:
    """Guarda el tamano y los pixeles RGBA de una imagen lista."""

    width: int
    height: int
    rgba: bytes

    def __post_init__(self) -> None:
        """Comprueba que las medidas y la cantidad de pixeles coincidan."""
        if self.width < 1 or self.height < 1:
            raise ValueError("El fotograma debe medir al menos un pixel por lado.")
        if len(self.rgba) != self.width * self.height * 4:
            raise ValueError("Los pixeles RGBA no coinciden con el tamano del fotograma.")
