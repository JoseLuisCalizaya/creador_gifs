"""Ventana principal del creador de gifs."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Iterable

from PySide6.QtCore import Qt, QThread, QUrl, Slot
from PySide6.QtGui import (
    QDesktopServices,
    QDragEnterEvent,
    QDragMoveEvent,
    QDropEvent,
    QKeySequence,
    QShortcut,
)
from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..domain.formats import SUPPORTED_EXTENSIONS, is_supported_image
from ..domain.options import GifOptions
from .formatting import format_size
from .frame_list import FrameListWidget, extract_dropped_files
from .preview import PreviewPanel
from .settings_panel import SettingsPanel
from .theme import STYLE_SHEET
from .worker import GifCreator, GifWorker

IMAGE_FILTER = (
    "Imágenes ("
    + " ".join(f"*{ext}" for ext in SUPPORTED_EXTENSIONS)
    + ");;Todos los archivos (*)"
)


class MainWindow(QMainWindow):
    """Coordina la lista de fotogramas, los ajustes y la creacion del gif."""

    def __init__(self, create_gif: GifCreator) -> None:
        """Recibe el caso de uso de creacion y arma la ventana."""
        super().__init__()
        self._create_gif = create_gif
        self.setWindowTitle("Creador de GIFs")
        self.setMinimumSize(960, 660)
        self.resize(1040, 720)
        self.setStyleSheet(STYLE_SHEET)
        self.setAcceptDrops(True)

        self._last_dir = self._initial_directory()
        self._thread: QThread | None = None
        self._worker: GifWorker | None = None
        self._busy = False

        self._build_ui()
        self._connect_signals()
        self._refresh_buttons()
        self.preview.set_interval(self.settings.duration_spin.value())

    # ---------------------------------------------------- Arrastrar y soltar

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        """Acepta archivos arrastrados sobre cualquier parte de la ventana."""
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event: QDragMoveEvent) -> None:
        """Mantiene el arrastre aceptado mientras haya archivos encima."""
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event: QDropEvent) -> None:
        """Agrega las imagenes soltadas o ignora el evento si no hay ninguna."""
        files = extract_dropped_files(event.mimeData())
        if files:
            event.acceptProposedAction()
            self._add_files(files)
        else:
            event.ignore()

    # ------------------------------------------------------------------ UI

    def _build_ui(self) -> None:
        """Reparte titulo, columnas y pie dentro de la ventana."""
        central = QWidget(self)
        self.setCentralWidget(central)

        root = QVBoxLayout(central)
        root.setContentsMargins(20, 16, 20, 16)
        root.setSpacing(12)

        title = QLabel("Creador de GIFs")
        title.setObjectName("TitleLabel")
        subtitle = QLabel(
            "Convierte una secuencia de imágenes en un GIF en bucle. "
            "Añade los fotogramas, ordénalos y pulsa «Crear GIF»."
        )
        subtitle.setObjectName("SubtitleLabel")
        subtitle.setWordWrap(True)
        root.addWidget(title)
        root.addWidget(subtitle)

        content = QHBoxLayout()
        content.setSpacing(16)
        content.addLayout(self._build_frames_column(), 3)
        content.addLayout(self._build_side_column(), 2)
        root.addLayout(content, 1)
        root.addLayout(self._build_footer())

        delete_shortcut = QShortcut(QKeySequence(Qt.Key.Key_Delete), self.frame_list)
        delete_shortcut.setContext(Qt.ShortcutContext.WidgetShortcut)
        delete_shortcut.activated.connect(self._remove_selected)

    def _build_frames_column(self) -> QVBoxLayout:
        """Crea la lista de fotogramas con su cabecera y sus botones."""
        column = QVBoxLayout()
        column.setSpacing(8)

        header = QHBoxLayout()
        header_title = QLabel("Fotogramas")
        header_title.setStyleSheet("font-weight: bold; color: #111827;")
        self.count_label = QLabel("0 imágenes")
        self.count_label.setObjectName("HintLabel")
        header.addWidget(header_title)
        header.addStretch(1)
        header.addWidget(self.count_label)
        column.addLayout(header)

        self.frame_list = FrameListWidget()
        self.frame_list.setToolTip("Arrastra imágenes o carpetas aquí")
        column.addWidget(self.frame_list, 1)

        hint = QLabel(
            "Arrastra y suelta imágenes o carpetas en la lista, o usa «Añadir imágenes». "
            "El GIF seguirá el orden de la lista."
        )
        hint.setObjectName("HintLabel")
        hint.setWordWrap(True)
        column.addWidget(hint)

        buttons = QHBoxLayout()
        buttons.setSpacing(6)
        self.add_btn = QPushButton("Añadir imágenes…")
        self.remove_btn = QPushButton("Quitar")
        self.up_btn = QPushButton("Subir")
        self.down_btn = QPushButton("Bajar")
        self.clear_btn = QPushButton("Limpiar")
        for button in (
            self.add_btn,
            self.remove_btn,
            self.up_btn,
            self.down_btn,
            self.clear_btn,
        ):
            buttons.addWidget(button)
        column.addLayout(buttons)
        return column

    def _build_side_column(self) -> QVBoxLayout:
        """Coloca la vista previa encima del panel de ajustes."""
        column = QVBoxLayout()
        column.setSpacing(12)
        self.preview = PreviewPanel()
        self.settings = SettingsPanel()
        column.addWidget(self.preview, 1)
        column.addWidget(self.settings)
        return column

    def _build_footer(self) -> QHBoxLayout:
        """Crea la barra inferior con estado, progreso y boton de crear."""
        footer = QHBoxLayout()
        footer.setSpacing(10)

        self.status_label = QLabel("Listo. Añade imágenes para empezar.")
        self.status_label.setObjectName("StatusLabel")
        footer.addWidget(self.status_label, 1)

        self.progress_bar = QProgressBar()
        self.progress_bar.setFixedWidth(150)
        self.progress_bar.setFormat("%v / %m")
        self.progress_bar.setVisible(False)
        footer.addWidget(self.progress_bar)

        self.create_btn = QPushButton("Crear GIF…")
        self.create_btn.setObjectName("CreateButton")
        self.create_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.create_btn.setToolTip("Elige dónde guardar el GIF y créalo.")
        footer.addWidget(self.create_btn)
        return footer

    def _connect_signals(self) -> None:
        """Conecta botones, lista de fotogramas y ajustes con sus acciones."""
        self.add_btn.clicked.connect(self._choose_files)
        self.remove_btn.clicked.connect(self._remove_selected)
        self.up_btn.clicked.connect(lambda: self._move_selected(-1))
        self.down_btn.clicked.connect(lambda: self._move_selected(1))
        self.clear_btn.clicked.connect(self._clear_frames)

        self.frame_list.filesDropped.connect(self._add_files)
        self.frame_list.itemSelectionChanged.connect(self._refresh_buttons)
        self.frame_list.itemDoubleClicked.connect(self._remove_item)

        self.settings.duration_changed.connect(self.preview.set_interval)
        self.create_btn.clicked.connect(self._on_create_clicked)

    # ------------------------------------------------------------- Utilidades

    @staticmethod
    def _initial_directory() -> str:
        """Elige la carpeta donde abrir los dialogos de archivo."""
        pictures = Path.home() / "Imágenes"
        if pictures.is_dir():
            return str(pictures)
        return str(Path.home())

    def _frames(self) -> list[str]:
        """Devuelve las rutas de los fotogramas en el orden de la lista."""
        return [
            str(self.frame_list.item(row).data(Qt.ItemDataRole.UserRole))
            for row in range(self.frame_list.count())
        ]

    def _set_status(self, message: str) -> None:
        """Muestra un mensaje breve en la barra inferior."""
        self.status_label.setText(message)

    def _update_count_label(self) -> None:
        """Actualiza el numero de imagenes que se muestra en la cabecera."""
        count = self.frame_list.count()
        self.count_label.setText("1 imagen" if count == 1 else f"{count} imágenes")

    # -------------------------------------------------------------- Fotogramas

    def _choose_files(self) -> None:
        """Abre el dialogo para elegir imagenes y las agrega a la lista."""
        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Elegir imágenes",
            self._last_dir,
            IMAGE_FILTER,
        )
        if files:
            self._last_dir = str(Path(files[0]).parent)
            self._add_files(files)

    def _add_files(self, files: Iterable[str]) -> None:
        """Suma a la lista las imagenes compatibles e informa del resultado."""
        if self._busy:
            return
        added = 0
        skipped = 0
        for raw in files:
            path = Path(raw)
            if not path.is_file() or not is_supported_image(path):
                skipped += 1
                continue
            self.frame_list.addItem(self.frame_list.make_item(path))
            added += 1
        if not added:
            self._set_status("No se añadieron imágenes: el formato no es compatible.")
            return
        self._after_frames_changed()
        message = (
            "Se añadió 1 fotograma."
            if added == 1
            else f"Se añadieron {added} fotogramas."
        )
        if skipped:
            message += f" Se omitieron {skipped} archivos no compatibles."
        self._set_status(message)

    def _remove_selected(self) -> None:
        """Quita de la lista todos los fotogramas seleccionados."""
        if self._busy:
            return
        rows = sorted(
            {index.row() for index in self.frame_list.selectedIndexes()}, reverse=True
        )
        if not rows:
            return
        for row in rows:
            self.frame_list.takeItem(row)
        self._after_frames_changed()
        self._set_status(
            "Se quitó 1 fotograma."
            if len(rows) == 1
            else f"Se quitaron {len(rows)} fotogramas."
        )

    def _remove_item(self, item: object) -> None:
        """Quita un fotograma concreto al hacer doble clic sobre el."""
        if self._busy:
            return
        row = self.frame_list.row(item)
        self.frame_list.takeItem(row)
        self._after_frames_changed()
        self._set_status("Se quitó 1 fotograma.")

    def _clear_frames(self) -> None:
        """Vacia la lista de fotogramas."""
        if self._busy or self.frame_list.count() == 0:
            return
        self.frame_list.clear()
        self._after_frames_changed()
        self._set_status("Lista de fotogramas vaciada.")

    def _move_selected(self, delta: int) -> None:
        """Sube o baja los fotogramas seleccionados una posicion."""
        if self._busy:
            return
        count = self.frame_list.count()
        if count < 2:
            return
        selected = {index.row() for index in self.frame_list.selectedIndexes()}
        if not selected:
            return

        order = list(range(count))  # order[pos] es la fila original que ocupa cada puesto
        moved = False
        if delta < 0:
            for pos in range(1, count):
                if order[pos] in selected and order[pos - 1] not in selected:
                    order[pos - 1], order[pos] = order[pos], order[pos - 1]
                    moved = True
        else:
            for pos in range(count - 2, -1, -1):
                if order[pos] in selected and order[pos + 1] not in selected:
                    order[pos + 1], order[pos] = order[pos], order[pos + 1]
                    moved = True
        if not moved:
            return

        items = [self.frame_list.takeItem(0) for _ in range(count)]
        self.frame_list.blockSignals(True)
        for original_row in order:
            item = items[original_row]
            self.frame_list.addItem(item)
            item.setSelected(original_row in selected)
        self.frame_list.blockSignals(False)

        self._after_frames_changed()
        self._set_status("Orden de los fotogramas actualizado.")

    def _after_frames_changed(self) -> None:
        """Sincroniza contadores, botones y vista previa tras cambiar la lista."""
        self._update_count_label()
        self._refresh_buttons()
        self.preview.set_frames(self._frames())

    def _refresh_buttons(self) -> None:
        """Activa o desactiva los botones segun la seleccion y el estado."""
        rows = sorted({index.row() for index in self.frame_list.selectedIndexes()})
        count = self.frame_list.count()
        selected = set(rows)

        can_move_up = any((row - 1) not in selected for row in rows if row > 0)
        can_move_down = any(
            (row + 1) not in selected for row in rows if row < count - 1
        )

        editable = not self._busy
        self.add_btn.setEnabled(editable)
        self.clear_btn.setEnabled(editable and count > 0)
        self.remove_btn.setEnabled(editable and bool(rows))
        self.up_btn.setEnabled(editable and can_move_up)
        self.down_btn.setEnabled(editable and can_move_down)
        self.create_btn.setEnabled(editable and count > 0)

    # ------------------------------------------------------------- Crear GIF

    def _set_busy(self, busy: bool) -> None:
        """Bloquea los controles de edicion mientras se genera el gif."""
        self._busy = busy
        self.settings.setEnabled(not busy)
        self._refresh_buttons()

    def _on_create_clicked(self) -> None:
        """Pide la ruta de salida y lanza la creacion en segundo plano."""
        paths = self._frames()
        if not paths or self._busy:
            return
        try:
            options = self.settings.to_options()
        except ValueError as exc:
            QMessageBox.warning(self, "Ajustes no válidos", str(exc))
            return

        suggested = Path(self._last_dir) / "mi_gif.gif"
        filename, _ = QFileDialog.getSaveFileName(
            self, "Guardar GIF", str(suggested), "GIF (*.gif)"
        )
        if not filename:
            return
        output = Path(filename)
        if output.suffix.lower() != ".gif":
            output = output.with_name(output.name + ".gif")
        self._last_dir = str(output.parent)

        self._start_worker(paths, str(output), options)

    def _start_worker(self, paths: list[str], output: str, options: GifOptions) -> None:
        """Prepara la barra de progreso y arranca el hilo de creacion."""
        self._set_busy(True)
        self.progress_bar.setRange(0, len(paths))
        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(True)
        self._set_status(f"Generando GIF… 0/{len(paths)} fotogramas")

        self._thread = QThread(self)
        self._worker = GifWorker(paths, output, options, self._create_gif)
        self._worker.moveToThread(self._thread)

        self._thread.started.connect(self._worker.run)
        self._worker.progress.connect(self._on_progress)
        self._worker.finished.connect(self._on_finished)
        self._worker.failed.connect(self._on_failed)
        self._worker.finished.connect(self._thread.quit)
        self._worker.failed.connect(self._thread.quit)
        self._worker.finished.connect(self._worker.deleteLater)
        self._worker.failed.connect(self._worker.deleteLater)
        self._thread.finished.connect(self._thread.deleteLater)
        self._thread.finished.connect(self._on_thread_finished)
        self._thread.start()

    @Slot(int, int)
    def _on_progress(self, done: int, total: int) -> None:
        """Refleja en la barra y en el estado los fotogramas ya procesados."""
        self.progress_bar.setValue(done)
        self._set_status(f"Generando GIF… {done}/{total} fotogramas")

    @Slot(str)
    def _on_finished(self, output: str) -> None:
        """Informa del gif creado y ofrece abrirlo."""
        path = Path(output)
        self.progress_bar.setValue(self.progress_bar.maximum())
        try:
            size_text = format_size(os.path.getsize(path))
        except OSError:
            size_text = "tamaño desconocido"
        frame_count = self.frame_list.count()
        self._set_status(f"GIF creado: {path.name} ({size_text})")

        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Information)
        box.setWindowTitle("GIF creado")
        box.setText("El GIF se ha creado correctamente.")
        box.setInformativeText(
            f"{path}\n{size_text} · {frame_count} "
            f"{'fotograma' if frame_count == 1 else 'fotogramas'}"
        )
        open_button = box.addButton("Abrir GIF", QMessageBox.ButtonRole.AcceptRole)
        box.addButton("Cerrar", QMessageBox.ButtonRole.RejectRole)
        box.exec()
        if box.clickedButton() is open_button:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))

    @Slot(str)
    def _on_failed(self, message: str) -> None:
        """Muestra el error de creacion al usuario."""
        self.progress_bar.setVisible(False)
        self._set_status("No se pudo crear el GIF.")
        QMessageBox.warning(self, "Error al crear el GIF", message)

    @Slot()
    def _on_thread_finished(self) -> None:
        """Limpia las referencias del hilo y reactiva los controles."""
        self._thread = None
        self._worker = None
        self.progress_bar.setVisible(False)
        self._set_busy(False)
