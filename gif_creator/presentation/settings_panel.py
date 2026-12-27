"""Panel con los ajustes de exportacion del gif."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QCheckBox,
    QColorDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSpinBox,
    QWidget,
)

from ..domain.constants import (
    DEFAULT_DURATION_MS,
    MAX_DURATION_MS,
    MAX_HEIGHT,
    MAX_WIDTH,
    MIN_DURATION_MS,
)
from ..domain.options import GifOptions
from .formatting import format_fps
from .image_render import solid_color_icon

UI_MAX_DURATION_MS = min(MAX_DURATION_MS, 10_000)
UI_MAX_REPEATS = 50
DEFAULT_BACKGROUND = (255, 255, 255)


class SettingsPanel(QGroupBox):
    """Reune los controles de duracion, bucle, tamano, fondo y optimizacion."""

    duration_changed = Signal(int)

    def __init__(self, parent: QWidget | None = None) -> None:
        """Crea los controles con sus valores por defecto y los conecta."""
        super().__init__("Ajustes", parent)
        self._background_color = QColor(*DEFAULT_BACKGROUND)

        form = QFormLayout(self)
        form.setContentsMargins(14, 14, 14, 12)
        form.setHorizontalSpacing(12)
        form.setVerticalSpacing(9)
        form.setLabelAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )

        self.duration_spin = QSpinBox()
        self.duration_spin.setRange(MIN_DURATION_MS, UI_MAX_DURATION_MS)
        self.duration_spin.setSingleStep(10)
        self.duration_spin.setValue(DEFAULT_DURATION_MS)
        self.duration_spin.setSuffix(" ms")
        self.duration_spin.setToolTip(
            "Tiempo que se muestra cada fotograma. El formato GIF tiene una "
            "precisión de 10 ms (1/100 s)."
        )
        self.fps_label = QLabel(format_fps(DEFAULT_DURATION_MS))
        self.fps_label.setObjectName("HintLabel")
        duration_row = QHBoxLayout()
        duration_row.addWidget(self.duration_spin)
        duration_row.addWidget(self.fps_label)
        duration_row.addStretch(1)
        form.addRow("Duración por fotograma:", duration_row)

        self.infinite_check = QCheckBox("Reproducir en bucle infinito")
        self.infinite_check.setChecked(True)
        self.infinite_check.setToolTip("El GIF se repetirá sin parar (loop = 0).")
        form.addRow("Bucle:", self.infinite_check)

        self.repeats_spin = QSpinBox()
        self.repeats_spin.setRange(1, UI_MAX_REPEATS)
        self.repeats_spin.setValue(3)
        self.repeats_spin.setSuffix(" veces")
        self.repeats_spin.setEnabled(False)
        self.repeats_spin.setToolTip(
            "Número total de veces que se reproduce el GIF cuando no es infinito."
        )
        form.addRow("Repeticiones:", self.repeats_spin)

        self.width_spin = QSpinBox()
        self.width_spin.setRange(0, MAX_WIDTH)
        self.width_spin.setSingleStep(10)
        self.width_spin.setSpecialValueText("Original")
        self.width_spin.setSuffix(" px")
        self.width_spin.setToolTip(
            "Ancho del GIF en píxeles. «Original» usa el tamaño del primer "
            "fotograma. Si solo indicas un lado, el otro se calcula manteniendo "
            "la proporción."
        )
        self.height_spin = QSpinBox()
        self.height_spin.setRange(0, MAX_HEIGHT)
        self.height_spin.setSingleStep(10)
        self.height_spin.setSpecialValueText("Automático")
        self.height_spin.setSuffix(" px")
        self.height_spin.setToolTip(
            "Alto del GIF en píxeles. «Automático» lo calcula a partir del ancho "
            "o del tamaño original."
        )
        size_row = QHBoxLayout()
        size_row.addWidget(self.width_spin)
        size_row.addWidget(QLabel("×"))
        size_row.addWidget(self.height_spin)
        size_row.addStretch(1)
        form.addRow("Tamaño:", size_row)

        self.transparent_check = QCheckBox("Fondo transparente")
        self.transparent_check.setToolTip(
            "Conserva la transparencia de PNG/WebP. El GIF solo admite "
            "transparencia total (1 bit), sin degradados."
        )
        self.bg_button = QPushButton("Color de fondo…")
        self.bg_button.setIcon(solid_color_icon(self._background_color))
        self.bg_button.setToolTip(
            "Color que rellena las zonas transparentes y el espacio sobrante."
        )
        background_row = QHBoxLayout()
        background_row.addWidget(self.transparent_check)
        background_row.addWidget(self.bg_button)
        background_row.addStretch(1)
        form.addRow("Fondo:", background_row)

        self.optimize_check = QCheckBox("Optimizar el tamaño del archivo")
        self.optimize_check.setChecked(True)
        self.optimize_check.setToolTip(
            "Reduce las paletas de color de cada fotograma para que el GIF pese menos."
        )
        form.addRow("", self.optimize_check)

        self.duration_spin.valueChanged.connect(self._on_duration_changed)
        self.infinite_check.toggled.connect(self._on_infinite_toggled)
        self.transparent_check.toggled.connect(self._on_transparent_toggled)
        self.bg_button.clicked.connect(self._choose_background_color)

    def to_options(self) -> GifOptions:
        """Devuelve las opciones elegidas listas para crear el gif."""
        background: tuple[int, int, int] | None = None
        if not self.transparent_check.isChecked():
            background = (
                self._background_color.red(),
                self._background_color.green(),
                self._background_color.blue(),
            )
        loop = 0 if self.infinite_check.isChecked() else self.repeats_spin.value() - 1
        return GifOptions(
            duration_ms=self.duration_spin.value(),
            loop=loop,
            width=self.width_spin.value() or None,
            height=self.height_spin.value() or None,
            background=background,
            optimize=self.optimize_check.isChecked(),
        )

    def _on_duration_changed(self, value: int) -> None:
        """Actualiza los fps visibles y avisa del nuevo intervalo."""
        self.fps_label.setText(format_fps(value))
        self.duration_changed.emit(value)

    def _on_infinite_toggled(self, checked: bool) -> None:
        """Habilita las repeticiones solo cuando el bucle no es infinito."""
        self.repeats_spin.setEnabled(not checked)

    def _on_transparent_toggled(self, checked: bool) -> None:
        """Desactiva el color de fondo mientras se use transparencia."""
        self.bg_button.setEnabled(not checked)

    def _choose_background_color(self) -> None:
        """Abre el selector de color y guarda el elegido."""
        color = QColorDialog.getColor(
            self._background_color, self, "Elegir color de fondo"
        )
        if color.isValid():
            self._background_color = color
            self.bg_button.setIcon(solid_color_icon(color))
