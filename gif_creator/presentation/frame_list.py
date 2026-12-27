"""Lista de fotogramas con soporte para arrastrar y soltar."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QMimeData, QSize, Qt, Signal
from PySide6.QtGui import QDragEnterEvent, QDragMoveEvent, QDropEvent
from PySide6.QtWidgets import (
    QAbstractItemView,
    QListWidget,
    QListWidgetItem,
    QWidget,
)

from ..domain.formats import is_supported_image
from .image_render import ICON_SIZE, load_icon


def extract_dropped_files(mime: QMimeData) -> list[str]:
    """Recoge las imagenes compatibles soltadas y expande las carpetas."""
    if not mime.hasUrls():
        return []
    files: list[str] = []
    for url in mime.urls():
        if not url.isLocalFile():
            continue
        path = Path(url.toLocalFile())
        if path.is_dir():
            files.extend(
                str(child)
                for child in sorted(path.iterdir(), key=lambda item: item.name.lower())
                if child.is_file() and is_supported_image(child)
            )
        elif path.is_file() and is_supported_image(path):
            files.append(str(path))
    return files


class FrameListWidget(QListWidget):
    """Muestra los fotogramas y acepta archivos arrastrados desde el sistema."""

    filesDropped = Signal(list)

    def __init__(self, parent: QWidget | None = None) -> None:
        """Configura seleccion multiple, iconos y recepcion de archivos."""
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.setIconSize(QSize(ICON_SIZE, ICON_SIZE))
        self.setSpacing(2)
        self.setUniformItemSizes(True)

    def make_item(self, path: Path) -> QListWidgetItem:
        """Crea el elemento de la lista con su miniatura y su ruta guardada."""
        item = QListWidgetItem(load_icon(path, self.style()), path.name)
        item.setData(Qt.ItemDataRole.UserRole, str(path))
        item.setToolTip(str(path))
        return item

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        """Acepta el arrastre solo si trae archivos locales."""
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event: QDragMoveEvent) -> None:
        """Mantiene la accion aceptada mientras se arrastra sobre la lista."""
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event: QDropEvent) -> None:
        """Emite las imagenes soltadas o ignora el evento si no hay ninguna."""
        files = extract_dropped_files(event.mimeData())
        if files:
            event.acceptProposedAction()
            self.filesDropped.emit(files)
        else:
            event.ignore()
