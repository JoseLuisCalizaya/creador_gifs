"""Caso de uso que arma un gif a partir de imagenes sueltas."""

from __future__ import annotations

from pathlib import Path
from typing import Sequence

from ..domain.errors import GifCreatorError
from ..domain.options import GifOptions
from .ports import FrameRepository, GifRepository, ProgressCallback


class CreateGif:
    """Coordina fotogramas y persistencia para producir el gif final."""

    def __init__(self, frames: FrameRepository, gifs: GifRepository) -> None:
        """Recibe los repositorios con los que trabaja el caso de uso."""
        self._frames = frames
        self._gifs = gifs

    def execute(
        self,
        frame_paths: Sequence[str | Path],
        output_path: str | Path,
        options: GifOptions | None = None,
        progress: ProgressCallback | None = None,
    ) -> Path:
        """Valida la entrada, prepara los fotogramas y guarda el gif."""
        options = options or GifOptions()
        paths = [Path(path) for path in frame_paths]
        if not paths:
            raise GifCreatorError("Añade al menos una imagen para crear el GIF.")

        frames = self._frames.load(paths, options, progress)
        output = _ensure_gif_extension(Path(output_path))
        return self._gifs.save(frames, output, options)


def _ensure_gif_extension(output: Path) -> Path:
    """Agrega la extension .gif cuando la ruta de salida no la trae."""
    if output.suffix.lower() == ".gif":
        return output
    return output.with_name(output.name + ".gif")
