"""Creador de gifs: convierte secuencias de imagenes en gifs en bucle."""

from __future__ import annotations

from pathlib import Path
from typing import Sequence

from .application.create_gif import CreateGif
from .application.ports import ProgressCallback
from .domain.errors import GifCreatorError
from .domain.formats import SUPPORTED_EXTENSIONS, is_supported_image
from .domain.options import GifOptions
from .infrastructure.pillow_frame_repository import PillowFrameRepository
from .infrastructure.pillow_gif_repository import PillowGifRepository

__version__ = "1.0.0"


def create_gif(
    frame_paths: Sequence[str | Path],
    output_path: str | Path,
    options: GifOptions | None = None,
    progress: ProgressCallback | None = None,
) -> Path:
    """Crea un gif usando el caso de uso con los repositorios de Pillow."""
    use_case = CreateGif(PillowFrameRepository(), PillowGifRepository())
    return use_case.execute(frame_paths, output_path, options, progress)


__all__ = [
    "SUPPORTED_EXTENSIONS",
    "CreateGif",
    "GifCreatorError",
    "GifOptions",
    "create_gif",
    "is_supported_image",
    "__version__",
]
