"""Repositorio de fotogramas basado en Pillow."""

from __future__ import annotations

from pathlib import Path
from typing import Sequence

from PIL import Image, ImageOps, UnidentifiedImageError

from ..application.ports import ProgressCallback
from ..domain.errors import GifCreatorError
from ..domain.frame import Frame
from ..domain.geometry import canvas_size, centered_offset
from ..domain.options import GifOptions


class PillowFrameRepository:
    """Lee imagenes de disco y las deja listas como fotogramas del gif."""

    def load(
        self,
        paths: Sequence[Path],
        options: GifOptions,
        progress: ProgressCallback | None = None,
    ) -> list[Frame]:
        """Recorre las imagenes, las ajusta al lienzo y devuelve los fotogramas."""
        frames: list[Frame] = []
        canvas: tuple[int, int] | None = None
        total = len(paths)

        for index, path in enumerate(paths, start=1):
            image = _open_image(path)
            if canvas is None:
                canvas = canvas_size(image.size, options.width, options.height)
            prepared = _fit_image(image, canvas, options.background)
            frames.append(Frame(prepared.width, prepared.height, prepared.tobytes()))
            if progress is not None:
                progress(index, total)

        return frames


def _open_image(path: Path) -> Image.Image:
    """Abre el primer fotograma en RGBA y le aplica la orientacion EXIF."""
    try:
        with Image.open(path) as image:
            image.seek(0)
            image = ImageOps.exif_transpose(image)
            return image.convert("RGBA")
    except FileNotFoundError as exc:
        raise GifCreatorError(f"No se encontró el archivo: {path}") from exc
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise GifCreatorError(
            f"No se pudo leer la imagen «{path.name}»: {exc}"
        ) from exc


def _fit_image(
    image: Image.Image,
    canvas: tuple[int, int],
    background: tuple[int, int, int] | None,
) -> Image.Image:
    """Escala la imagen, la centra en el lienzo y la deja en RGBA."""
    if image.size != canvas:
        image = ImageOps.contain(image, canvas, Image.Resampling.LANCZOS)

    offset = centered_offset(image.size, canvas)
    result = Image.new("RGBA", canvas, (0, 0, 0, 0))
    if background is None:
        result.alpha_composite(image, dest=offset)
    else:
        backing = Image.new("RGBA", canvas, (*background, 255))
        backing.alpha_composite(image, dest=offset)
        result = backing
    return result
