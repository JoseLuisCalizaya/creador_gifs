"""Pruebas del caso de uso con repositorios falsos en memoria."""

from __future__ import annotations

import unittest
from pathlib import Path

from gif_creator.application.create_gif import CreateGif
from gif_creator.domain.errors import GifCreatorError
from gif_creator.domain.frame import Frame
from gif_creator.domain.options import GifOptions


class FakeFrameRepository:
    """Simula la carga de fotogramas y anota cada llamada."""

    def __init__(self, calls: list[str], frames: list[Frame]) -> None:
        """Guarda el registro de llamadas y los fotogramas que devolvera."""
        self.calls = calls
        self.frames = frames
        self.received: dict[str, object] = {}

    def load(self, paths, options, progress=None):
        """Devuelve los fotogramas fijos y guarda los argumentos recibidos."""
        self.calls.append("load")
        self.received = {
            "paths": list(paths),
            "options": options,
            "progress": progress,
        }
        if progress is not None:
            total = len(paths)
            for index in range(1, total + 1):
                progress(index, total)
        return list(self.frames)


class FakeGifRepository:
    """Simula el guardado del gif y anota cada llamada."""

    def __init__(self, calls: list[str]) -> None:
        """Guarda el registro de llamadas compartido con el otro repositorio."""
        self.calls = calls
        self.received: dict[str, object] = {}

    def save(self, frames, output, options):
        """Guarda lo recibido en memoria y devuelve la ruta de salida."""
        self.calls.append("save")
        self.received = {
            "frames": list(frames),
            "output": output,
            "options": options,
        }
        return output


def _frame() -> Frame:
    """Crea un fotograma minimo de dos por dos pixeles."""
    return Frame(2, 2, bytes(16))


class CreateGifTestCase(unittest.TestCase):
    """Comprueba la coordinacion entre fotogramas y persistencia."""

    def setUp(self) -> None:
        """Arma el caso de uso con repositorios falsos compartiendo registro."""
        self.calls: list[str] = []
        self.frames = [_frame(), _frame()]
        self.frame_repo = FakeFrameRepository(self.calls, self.frames)
        self.gif_repo = FakeGifRepository(self.calls)
        self.use_case = CreateGif(self.frame_repo, self.gif_repo)

    def test_execute_loads_then_saves(self) -> None:
        """Carga los fotogramas, guarda el gif y devuelve la ruta final."""
        result = self.use_case.execute(["a.png", "b.png"], "salida.gif")

        self.assertEqual(self.calls, ["load", "save"])
        self.assertEqual(result, Path("salida.gif"))
        self.assertEqual(self.frame_repo.received["paths"], [Path("a.png"), Path("b.png")])
        self.assertEqual(self.gif_repo.received["frames"], self.frames)
        self.assertEqual(self.gif_repo.received["output"], Path("salida.gif"))

    def test_execute_adds_gif_extension(self) -> None:
        """Agrega la extension .gif cuando la ruta de salida no la trae."""
        self.use_case.execute(["a.png"], "carpeta/foto")
        self.assertEqual(self.gif_repo.received["output"], Path("carpeta/foto.gif"))

        self.use_case.execute(["a.png"], "carpeta/foto.GIF")
        self.assertEqual(self.gif_repo.received["output"], Path("carpeta/foto.GIF"))

    def test_execute_forwards_progress(self) -> None:
        """Pasa el callback de avance al repositorio de fotogramas."""
        events: list[tuple[int, int]] = []

        self.use_case.execute(["a.png", "b.png"], "salida.gif", progress=lambda d, t: events.append((d, t)))

        self.assertEqual(events, [(1, 2), (2, 2)])
        self.assertIsNotNone(self.frame_repo.received["progress"])

    def test_execute_uses_default_options(self) -> None:
        """Usa las opciones por defecto cuando no se pasan ajustes."""
        self.use_case.execute(["a.png"], "salida.gif")
        options = self.frame_repo.received["options"]
        self.assertIsInstance(options, GifOptions)
        self.assertEqual(options, GifOptions())
        self.assertIs(self.gif_repo.received["options"], options)

    def test_execute_keeps_custom_options(self) -> None:
        """Respeta los ajustes recibidos y los comparte con ambos repositorios."""
        options = GifOptions(duration_ms=250, loop=2, width=80)
        self.use_case.execute(["a.png"], "salida.gif", options)
        self.assertIs(self.frame_repo.received["options"], options)
        self.assertIs(self.gif_repo.received["options"], options)

    def test_execute_without_paths_raises(self) -> None:
        """Exige al menos una imagen y no toca los repositorios si falta."""
        with self.assertRaisesRegex(GifCreatorError, "al menos una imagen"):
            self.use_case.execute([], "salida.gif")
        self.assertEqual(self.calls, [])


if __name__ == "__main__":
    unittest.main()
