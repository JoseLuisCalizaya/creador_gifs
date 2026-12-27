"""Repositorio de gifs basado en Pillow."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Sequence

from PIL import Image

from ..domain.errors import GifCreatorError
from ..domain.frame import Frame
from ..domain.options import GifOptions


class PillowGifRepository:
    """Escribe los fotogramas en disco como un gif animado."""

    def save(self, frames: Sequence[Frame], output: Path, options: GifOptions) -> Path:
        """Guarda el gif con el bucle, la duracion y el fondo elegidos."""
        if not frames:
            raise GifCreatorError("No hay fotogramas para guardar el GIF.")

        images = [_to_image(frame, options) for frame in frames]
        save_kwargs: dict[str, Any] = {
            "format": "GIF",
            "save_all": True,
            "append_images": images[1:],
            "duration": options.duration_ms,
            "loop": options.loop,
            "optimize": options.optimize,
        }
        if options.background is None:
            save_kwargs["disposal"] = 2  # limpia el lienzo entre fotogramas transparentes

        try:
            output.parent.mkdir(parents=True, exist_ok=True)
            images[0].save(output, **save_kwargs)
        except OSError as exc:
            raise GifCreatorError(
                f"No se pudo guardar el GIF en «{output}»: {exc}"
            ) from exc

        return output


def _to_image(frame: Frame, options: GifOptions) -> Image.Image:
    """Reconstruye la imagen de Pillow a partir de los pixeles del fotograma."""
    image = Image.frombytes("RGBA", (frame.width, frame.height), frame.rgba)
    if options.background is not None:
        return image.convert("RGB")
    return image
