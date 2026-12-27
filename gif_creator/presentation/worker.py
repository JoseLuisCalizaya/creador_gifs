"""Trabajo en segundo plano que genera el gif."""

from __future__ import annotations

from pathlib import Path
from typing import Callable

from PySide6.QtCore import QObject, Signal, Slot

from ..domain.errors import GifCreatorError
from ..domain.options import GifOptions

GifCreator = Callable[..., Path]


class GifWorker(QObject):
    """Ejecuta la creacion del gif fuera del hilo de la interfaz."""

    progress = Signal(int, int)
    finished = Signal(str)
    failed = Signal(str)

    def __init__(
        self,
        frame_paths: list[str],
        output_path: str,
        options: GifOptions,
        create_gif: GifCreator,
    ) -> None:
        """Guarda las rutas, las opciones y el caso de uso a ejecutar."""
        super().__init__()
        self._frame_paths = frame_paths
        self._output_path = output_path
        self._options = options
        self._create_gif = create_gif

    @Slot()
    def run(self) -> None:
        """Lanza la creacion y avisa del progreso, del exito o del error."""
        try:
            output = self._create_gif(
                self._frame_paths,
                self._output_path,
                self._options,
                progress=lambda done, total: self.progress.emit(done, total),
            )
        except GifCreatorError as exc:
            self.failed.emit(str(exc))
        except Exception as exc:  # red de seguridad para errores no previstos
            self.failed.emit(f"Error inesperado al crear el GIF: {exc}")
        else:
            self.finished.emit(str(output))
