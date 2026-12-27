"""Panel de vista previa animada."""

from __future__ import annotations

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QPixmap, QResizeEvent
from PySide6.QtWidgets import (
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QStyle,
    QVBoxLayout,
    QWidget,
)

from ..domain.constants import DEFAULT_DURATION_MS
from .image_render import load_preview_pixmap


class PreviewLabel(QLabel):
    """Etiqueta que escala el fotograma actual al espacio disponible."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """Prepara la etiqueta centrada con un tamano minimo para la vista previa."""
        super().__init__(parent)
        self._source: QPixmap | None = None
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setMinimumSize(320, 220)
        self.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        self.setWordWrap(True)

    def set_source_pixmap(self, pixmap: QPixmap) -> None:
        """Guarda la imagen original y la ajusta al panel."""
        self._source = pixmap
        self._rescale()

    def clear_source(self) -> None:
        """Olvida la imagen actual para poder mostrar un texto."""
        self._source = None
        self.clear()

    def resizeEvent(self, event: QResizeEvent) -> None:
        """Vuelve a escalar la imagen cuando cambia el tamano del panel."""
        super().resizeEvent(event)
        self._rescale()

    def _rescale(self) -> None:
        """Escala la imagen manteniendo la proporcion y con margen interior."""
        if self._source is None or self._source.isNull():
            return
        area = self.contentsRect().size()
        width = area.width() - 12
        height = area.height() - 12
        if width < 16 or height < 16:
            return
        scaled = self._source.scaled(
            width,
            height,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self.setPixmap(scaled)


class PreviewPanel(QGroupBox):
    """Reproduce en bucle los fotogramas dentro de la ventana."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """Arma la etiqueta, el boton de pausa y el temporizador del bucle."""
        super().__init__("Vista previa", parent)
        self._pixmaps: list[QPixmap] = []
        self._index = 0
        self._playing = True
        self._timer = QTimer(self)
        self._timer.setInterval(DEFAULT_DURATION_MS)
        self._timer.timeout.connect(self._advance)

        self.label = PreviewLabel()
        self.label.setObjectName("PreviewLabel")

        self.play_button = QPushButton()
        self.play_button.clicked.connect(self.toggle_playback)

        self.info_label = QLabel()
        self.info_label.setObjectName("PreviewInfoLabel")

        controls = QHBoxLayout()
        controls.addWidget(self.play_button)
        controls.addStretch(1)
        controls.addWidget(self.info_label)

        layout = QVBoxLayout(self)
        layout.setSpacing(8)
        layout.addWidget(self.label, 1)
        layout.addLayout(controls)

        self._show_empty_state()
        self._update_play_button()

    def set_frames(self, paths: list[str]) -> None:
        """Carga los fotogramas y reinicia la reproduccion desde el primero."""
        self._timer.stop()
        self._pixmaps = [load_preview_pixmap(path) for path in paths]
        self._index = 0
        self._playing = True
        if self._pixmaps:
            self._show_frame(0)
            self._timer.start(self._timer.interval())
        else:
            self._show_empty_state()
        self._update_play_button()

    def set_interval(self, duration_ms: int) -> None:
        """Cambia la velocidad del bucle y reinicia el temporizador."""
        self._timer.setInterval(duration_ms)
        if self._playing and self._pixmaps:
            self._timer.start(duration_ms)

    def toggle_playback(self) -> None:
        """Alterna entre pausa y reproduccion del bucle."""
        if not self._pixmaps:
            return
        self._playing = not self._playing
        if self._playing:
            self._timer.start(self._timer.interval())
        else:
            self._timer.stop()
        self._update_play_button()

    def _advance(self) -> None:
        """Pasa al siguiente fotograma y vuelve al inicio al terminar."""
        next_index = (self._index + 1) % len(self._pixmaps)
        self._show_frame(next_index)

    def _show_frame(self, index: int) -> None:
        """Muestra un fotograma y actualiza el contador de avance."""
        self._index = index
        self.label.set_source_pixmap(self._pixmaps[index])
        self.info_label.setText(f"Fotograma {index + 1} de {len(self._pixmaps)}")

    def _show_empty_state(self) -> None:
        """Muestra la ayuda inicial cuando todavia no hay fotogramas."""
        self.label.clear_source()
        self.label.setText(
            "Sin fotogramas\n\nAñade imágenes para ver la vista previa"
        )
        self.info_label.setText("0 fotogramas")

    def _update_play_button(self) -> None:
        """Ajusta el texto y el icono del boton segun el estado actual."""
        if self._playing:
            self.play_button.setText("Pausar")
            icon = self.style().standardIcon(QStyle.StandardPixmap.SP_MediaPause)
        else:
            self.play_button.setText("Reproducir")
            icon = self.style().standardIcon(QStyle.StandardPixmap.SP_MediaPlay)
        self.play_button.setIcon(icon)
        self.play_button.setEnabled(bool(self._pixmaps))
