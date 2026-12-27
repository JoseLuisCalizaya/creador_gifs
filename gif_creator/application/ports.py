"""Contratos que deben cumplir los repositorios de fotogramas y gifs."""

from __future__ import annotations

from pathlib import Path
from typing import Callable, Protocol, Sequence

from ..domain.frame import Frame
from ..domain.options import GifOptions

ProgressCallback = Callable[[int, int], None]


class FrameRepository(Protocol):
    """Define como se obtienen los fotogramas listos para el gif."""

    def load(
        self,
        paths: Sequence[Path],
        options: GifOptions,
        progress: ProgressCallback | None = None,
    ) -> list[Frame]:
        """Carga y prepara los fotogramas en el orden recibido."""
        ...


class GifRepository(Protocol):
    """Define como se persiste el gif terminado."""

    def save(
        self,
        frames: Sequence[Frame],
        output: Path,
        options: GifOptions,
    ) -> Path:
        """Escribe los fotogramas en la ruta indicada."""
        ...
