"""Arranque de la aplicacion de escritorio."""

from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from .application.create_gif import CreateGif
from .infrastructure.pillow_frame_repository import PillowFrameRepository
from .infrastructure.pillow_gif_repository import PillowGifRepository
from .presentation.main_window import MainWindow


def main() -> int:
    """Arma los repositorios, abre la ventana principal y arranca Qt."""
    app = QApplication.instance() or QApplication(sys.argv)
    app.setApplicationName("Creador de GIFs")
    app.setOrganizationName("CreadorGifs")
    app.setStyle("Fusion")

    use_case = CreateGif(PillowFrameRepository(), PillowGifRepository())
    window = MainWindow(create_gif=use_case.execute)
    window.show()
    return app.exec()
