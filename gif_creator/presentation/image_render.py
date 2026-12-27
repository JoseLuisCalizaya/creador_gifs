"""Puente entre las imagenes de Pillow y los recursos de Qt."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QIcon, QImage, QPainter, QPixmap
from PySide6.QtWidgets import QStyle

ICON_SIZE = 48
ICON_PIXELS = ICON_SIZE * 2
PREVIEW_SOURCE_WIDTH = 840
PREVIEW_SOURCE_HEIGHT = 640
PLACEHOLDER_SIZE = (480, 360)


def pil_to_pixmap(image: Image.Image) -> QPixmap:
    """Convierte una imagen de Pillow en un QPixmap listo para mostrar."""
    rgba = image.convert("RGBA")
    data = rgba.tobytes("raw", "RGBA")
    qimage = QImage(
        data,
        rgba.width,
        rgba.height,
        rgba.width * 4,
        QImage.Format.Format_RGBA8888,
    )
    return QPixmap.fromImage(qimage.copy())  # copy() suelta el buffer temporal


def open_image(path: str | Path) -> Image.Image:
    """Abre el primer fotograma en RGBA y aplica la orientacion EXIF."""
    with Image.open(path) as image:
        image.seek(0)
        return ImageOps.exif_transpose(image).convert("RGBA")


def load_icon(path: Path, style: QStyle) -> QIcon:
    """Crea la miniatura de la lista o devuelve el icono generico de archivo."""
    try:
        image = open_image(path)
        image.thumbnail((ICON_PIXELS, ICON_PIXELS), Image.Resampling.LANCZOS)
        return QIcon(pil_to_pixmap(image))
    except (UnidentifiedImageError, OSError, ValueError):
        return style.standardIcon(QStyle.StandardPixmap.SP_FileIcon)


def load_preview_pixmap(path: str) -> QPixmap:
    """Prepara la imagen de un fotograma para la vista previa."""
    try:
        image = open_image(path)
        image.thumbnail(
            (PREVIEW_SOURCE_WIDTH, PREVIEW_SOURCE_HEIGHT), Image.Resampling.LANCZOS
        )
        return pil_to_pixmap(image)
    except (UnidentifiedImageError, OSError, ValueError):
        return build_placeholder(Path(path).name)


def build_placeholder(name: str) -> QPixmap:
    """Dibuja un recuadro con aviso cuando la imagen no se puede leer."""
    pixmap = QPixmap(*PLACEHOLDER_SIZE)
    pixmap.fill(QColor("#2b3342"))
    painter = QPainter(pixmap)
    font = painter.font()
    font.setPointSize(15)
    painter.setFont(font)
    painter.setPen(QColor("#e5e7eb"))
    painter.drawText(
        pixmap.rect(),
        Qt.AlignmentFlag.AlignCenter,
        f"No se pudo cargar\n{name}",
    )
    painter.end()
    return pixmap


def solid_color_icon(color: QColor, size: int = 18) -> QIcon:
    """Genera una muestra cuadrada del color para el boton de fondo."""
    swatch = QPixmap(size, size)
    swatch.fill(color)
    return QIcon(swatch)
