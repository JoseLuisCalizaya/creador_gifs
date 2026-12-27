"""Pruebas de integracion con los repositorios de Pillow y archivos reales."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from PIL import Image

from gif_creator import GifCreatorError, GifOptions, create_gif
from gif_creator.infrastructure.pillow_gif_repository import PillowGifRepository


class InfrastructureTestCase(unittest.TestCase):
    """Crea gifs reales en una carpeta temporal y revisa el resultado."""

    def setUp(self) -> None:
        """Crea una carpeta temporal limpia para cada prueba."""
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmp.name)

    def tearDown(self) -> None:
        """Borra la carpeta temporal al terminar la prueba."""
        self._tmp.cleanup()

    def _make_frame(
        self,
        name: str,
        color: tuple[int, ...],
        size: tuple[int, int] = (40, 30),
        mode: str = "RGB",
    ) -> Path:
        """Crea una imagen de color plano y devuelve su ruta."""
        path = self.tmp_path / name
        Image.new(mode, size, color).save(path)
        return path

    def _open_gif(self, path: Path) -> Image.Image:
        """Abre el gif resultante y comprueba que Pillow lo reconoce."""
        gif = Image.open(path)
        self.assertEqual(gif.format, "GIF")
        self.addCleanup(gif.close)
        return gif

    def _frame_rgb(self, gif: Image.Image, index: int) -> bytes:
        """Devuelve los pixeles RGB en bruto del fotograma indicado."""
        gif.seek(index)
        return gif.convert("RGB").tobytes()

    def test_creates_looping_gif_with_original_size(self) -> None:
        """Crea un gif en bucle infinito con el tamano del primer fotograma."""
        colors = [(220, 40, 40), (40, 180, 60), (40, 80, 220)]
        frames = [
            self._make_frame(f"frame{i}.png", color)
            for i, color in enumerate(colors)
        ]
        output = self.tmp_path / "salida.gif"

        result = create_gif(frames, output)

        self.assertEqual(result, output)
        self.assertTrue(output.is_file())
        self.assertGreater(output.stat().st_size, 0)

        gif = self._open_gif(output)
        self.assertTrue(gif.is_animated)
        self.assertEqual(gif.n_frames, 3)
        self.assertEqual(gif.size, (40, 30))
        self.assertEqual(gif.info.get("loop"), 0)
        self.assertEqual(gif.info.get("duration"), 100)
        for index, color in enumerate(colors):
            self.assertEqual(
                self._frame_rgb(gif, index),
                bytes(color) * (40 * 30),
                f"fotograma {index}",
            )

    def test_single_frame_gif(self) -> None:
        """Acepta un unico fotograma y lo guarda como gif."""
        frame = self._make_frame("unico.png", (200, 100, 50))
        output = self.tmp_path / "uno.gif"

        create_gif([frame], output)

        gif = self._open_gif(output)
        self.assertEqual(gif.n_frames, 1)
        self.assertEqual(gif.size, (40, 30))
        self.assertIn(gif.info.get("loop"), (None, 0))

    def test_custom_duration_and_finite_repetitions(self) -> None:
        """Respeta la duracion indicada y las repeticiones finitas."""
        frames = [
            self._make_frame("a.png", (255, 0, 0)),
            self._make_frame("b.png", (0, 0, 255)),
        ]
        output = self.tmp_path / "personalizado.gif"

        create_gif(frames, output, GifOptions(duration_ms=250, loop=2))

        gif = self._open_gif(output)
        self.assertEqual(gif.n_frames, 2)
        self.assertEqual(gif.info.get("duration"), 250)
        self.assertEqual(gif.info.get("loop"), 2)

    def test_width_only_scales_proportionally_from_first_frame(self) -> None:
        """Calcula el alto a partir del ancho usando el primer fotograma."""
        frames = [
            self._make_frame("a.png", (255, 0, 0), size=(40, 30)),
            self._make_frame("b.png", (0, 255, 0), size=(40, 30)),
        ]
        output = self.tmp_path / "ancho.gif"

        create_gif(frames, output, GifOptions(width=80))

        gif = self._open_gif(output)
        self.assertEqual(gif.size, (80, 60))
        self.assertEqual(gif.n_frames, 2)

    def test_height_only_scales_proportionally_from_first_frame(self) -> None:
        """Calcula el ancho a partir del alto usando el primer fotograma."""
        frame = self._make_frame("a.png", (255, 0, 0), size=(40, 30))
        output = self.tmp_path / "alto.gif"

        create_gif([frame], output, GifOptions(height=15))

        gif = self._open_gif(output)
        self.assertEqual(gif.size, (20, 15))

    def test_explicit_canvas_fits_and_centers_frames_over_background(self) -> None:
        """Encaja cada fotograma en el lienzo y lo centra sobre el fondo."""
        bg = (10, 20, 30)
        frames = [
            self._make_frame("a.png", (250, 0, 0), size=(40, 30)),
            self._make_frame("b.png", (0, 250, 0), size=(20, 40)),
        ]
        output = self.tmp_path / "lienzo.gif"

        create_gif(frames, output, GifOptions(width=100, height=100, background=bg))

        gif = self._open_gif(output)
        self.assertEqual(gif.size, (100, 100))

        # El primer fotograma mide 100x75 y se centra en vertical
        gif.seek(0)
        first = gif.convert("RGB")
        self.assertEqual(first.getpixel((0, 0)), bg)
        self.assertEqual(first.getpixel((50, 5)), bg)
        self.assertEqual(first.getpixel((50, 50)), (250, 0, 0))

        # El segundo mide 50x100 y se centra en horizontal
        gif.seek(1)
        second = gif.convert("RGB")
        self.assertEqual(second.getpixel((0, 0)), bg)
        self.assertEqual(second.getpixel((10, 50)), bg)
        self.assertEqual(second.getpixel((50, 50)), (0, 250, 0))
        self.assertEqual(second.getpixel((99, 99)), bg)

    def test_transparent_background_is_preserved(self) -> None:
        """Mantiene la transparencia en cada fotograma del gif."""
        frame_a = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
        frame_a.paste((255, 0, 0, 255), (8, 8, 24, 24))
        frame_b = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
        frame_b.paste((0, 0, 255, 255), (8, 8, 24, 24))
        path_a = self.tmp_path / "a.png"
        path_b = self.tmp_path / "b.png"
        frame_a.save(path_a)
        frame_b.save(path_b)
        output = self.tmp_path / "transparente.gif"

        create_gif([path_a, path_b], output, GifOptions(background=None))

        gif = self._open_gif(output)
        self.assertEqual(gif.n_frames, 2)
        for index, expected_center in enumerate([(255, 0, 0), (0, 0, 255)]):
            gif.seek(index)
            rgba = gif.convert("RGBA")
            self.assertEqual(rgba.getpixel((0, 0))[3], 0, f"fotograma {index}")
            self.assertEqual(rgba.getpixel((31, 31))[3], 0, f"fotograma {index}")
            center = rgba.getpixel((16, 16))
            self.assertEqual(center[3], 255)
            self.assertEqual(center[:3], expected_center)

    def test_default_background_flattens_transparency(self) -> None:
        """Rellena con blanco las zonas transparentes si no se pide transparencia."""
        frame = Image.new("RGBA", (20, 20), (0, 0, 0, 0))
        frame.paste((0, 200, 0, 255), (5, 5, 15, 15))
        path = self.tmp_path / "alpha.png"
        frame.save(path)
        output = self.tmp_path / "aplanado.gif"

        create_gif([path], output)

        gif = self._open_gif(output)
        rgb = gif.convert("RGB")
        self.assertEqual(rgb.getpixel((0, 0)), (255, 255, 255))
        self.assertEqual(rgb.getpixel((10, 10)), (0, 200, 0))

    def test_output_extension_is_added_when_missing(self) -> None:
        """Agrega la extension .gif cuando la ruta de salida no la trae."""
        frame = self._make_frame("a.png", (255, 0, 0))
        requested = self.tmp_path / "sin_extension"

        result = create_gif([frame], requested)

        self.assertEqual(result, self.tmp_path / "sin_extension.gif")
        self.assertTrue(result.is_file())
        self.assertFalse(requested.exists())

    def test_progress_callback_is_called_for_each_frame(self) -> None:
        """Avisa del avance una vez por fotograma con el total correcto."""
        frames = [self._make_frame(f"f{i}.png", (i * 40, 0, 0)) for i in range(3)]
        calls: list[tuple[int, int]] = []

        create_gif(
            frames,
            self.tmp_path / "progreso.gif",
            progress=lambda done, total: calls.append((done, total)),
        )

        self.assertEqual(calls, [(1, 3), (2, 3), (3, 3)])

    def test_exif_orientation_is_applied(self) -> None:
        """Rota la imagen segun su etiqueta EXIF antes de guardarla."""
        image = Image.new("RGB", (40, 20), (0, 128, 255))
        exif = image.getexif()
        exif[0x0112] = 6
        path = self.tmp_path / "rotada.jpg"
        image.save(path, format="JPEG", exif=exif)
        output = self.tmp_path / "orientada.gif"

        create_gif([path], output)

        gif = self._open_gif(output)
        self.assertEqual(gif.size, (20, 40))

    def test_animated_gif_input_uses_first_frame(self) -> None:
        """Toma solo el primer fotograma cuando la entrada es un gif animado."""
        frames = [
            self._make_frame("a.png", (255, 0, 0)),
            self._make_frame("b.png", (0, 255, 0)),
        ]
        animated = self.tmp_path / "animado.gif"
        create_gif(frames, animated, GifOptions(loop=0))
        output = self.tmp_path / "resultado.gif"

        create_gif([animated], output)

        gif = self._open_gif(output)
        self.assertEqual(gif.n_frames, 1)
        self.assertEqual(gif.convert("RGB").getpixel((20, 15)), (255, 0, 0))

    def test_gif_repository_rejects_empty_frames(self) -> None:
        """El repositorio de gifs no intenta escribir si no recibe fotogramas."""
        repository = PillowGifRepository()
        with self.assertRaises(GifCreatorError):
            repository.save([], self.tmp_path / "vacio.gif", GifOptions())

    def test_errors(self) -> None:
        """Lanza errores claros con listas vacias o archivos ilegibles."""
        with self.assertRaisesRegex(GifCreatorError, "al menos una imagen"):
            create_gif([], self.tmp_path / "vacio.gif")

        with self.assertRaisesRegex(GifCreatorError, "No se encontró"):
            create_gif([self.tmp_path / "no_existe.png"], self.tmp_path / "x.gif")

        corrupt = self.tmp_path / "corrupta.png"
        corrupt.write_text("esto no es una imagen", encoding="utf-8")
        with self.assertRaisesRegex(GifCreatorError, "corrupta.png"):
            create_gif([corrupt], self.tmp_path / "x.gif")


if __name__ == "__main__":
    unittest.main()
