"""Pruebas de las reglas de negocio: opciones, formatos, geometria y fotogramas."""

from __future__ import annotations

import unittest

from gif_creator.domain.formats import is_supported_image
from gif_creator.domain.frame import Frame
from gif_creator.domain.geometry import canvas_size, centered_offset
from gif_creator.domain.options import GifOptions


class OptionsTestCase(unittest.TestCase):
    """Valida los limites de los ajustes del gif."""

    def test_defaults_are_valid(self) -> None:
        """Crea unas opciones por defecto coherentes con el bucle infinito."""
        options = GifOptions()
        self.assertEqual(options.duration_ms, 100)
        self.assertEqual(options.loop, 0)
        self.assertIsNone(options.width)
        self.assertIsNone(options.height)
        self.assertEqual(options.background, (255, 255, 255))
        self.assertTrue(options.optimize)

    def test_invalid_options(self) -> None:
        """Rechaza ajustes fuera de rango al construir las opciones."""
        with self.assertRaises(ValueError):
            GifOptions(duration_ms=5)
        with self.assertRaises(ValueError):
            GifOptions(duration_ms=99_999)
        with self.assertRaises(ValueError):
            GifOptions(loop=-1)
        with self.assertRaises(ValueError):
            GifOptions(width=0)
        with self.assertRaises(ValueError):
            GifOptions(height=0)
        with self.assertRaises(ValueError):
            GifOptions(background=(300, 0, 0))


class GeometryTestCase(unittest.TestCase):
    """Comprueba el calculo del lienzo y del centrado."""

    def test_canvas_size_without_limits_keeps_base(self) -> None:
        """Usa el tamano del primer fotograma si no hay limites."""
        self.assertEqual(canvas_size((40, 30), None, None), (40, 30))

    def test_canvas_size_scales_one_side(self) -> None:
        """Calcula el lado que falta manteniendo la proporcion base."""
        self.assertEqual(canvas_size((40, 30), 80, None), (80, 60))
        self.assertEqual(canvas_size((40, 30), None, 15), (20, 15))

    def test_canvas_size_with_both_sides(self) -> None:
        """Respeta ancho y alto cuando se indican los dos."""
        self.assertEqual(canvas_size((40, 30), 100, 50), (100, 50))

    def test_centered_offset(self) -> None:
        """Calcula el desplazamiento que deja el fotograma en el centro."""
        self.assertEqual(centered_offset((100, 75), (100, 100)), (0, 12))
        self.assertEqual(centered_offset((50, 100), (100, 100)), (25, 0))
        self.assertEqual(centered_offset((40, 30), (40, 30)), (0, 0))


class FrameTestCase(unittest.TestCase):
    """Valida la construccion del fotograma de dominio."""

    def test_valid_frame(self) -> None:
        """Acepta pixeles RGBA cuyo tamano coincide con las medidas."""
        frame = Frame(2, 2, bytes(16))
        self.assertEqual((frame.width, frame.height), (2, 2))
        self.assertEqual(len(frame.rgba), 16)

    def test_invalid_frame(self) -> None:
        """Rechaza medidas vacias o pixeles que no cuadran."""
        with self.assertRaises(ValueError):
            Frame(0, 2, b"")
        with self.assertRaises(ValueError):
            Frame(2, 2, bytes(15))


class FormatsTestCase(unittest.TestCase):
    """Reconoce las extensiones de imagen admitidas."""

    def test_supported_extensions(self) -> None:
        """Acepta las extensiones admitidas sin importar mayusculas."""
        for name in ("a.png", "b.JPG", "c.jpeg", "d.WebP", "e.bmp", "f.gif", "g.tiff"):
            self.assertTrue(is_supported_image(name), name)
        for name in ("a.txt", "b.pdf", "sin_extension", "c.svg"):
            self.assertFalse(is_supported_image(name), name)


if __name__ == "__main__":
    unittest.main()
