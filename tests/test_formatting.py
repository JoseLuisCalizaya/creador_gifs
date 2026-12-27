"""Pruebas del formato legible de tamanos y velocidades."""

from __future__ import annotations

import unittest

from gif_creator.presentation.formatting import format_fps, format_size


class FormattingTestCase(unittest.TestCase):
    """Comprueba las etiquetas que se muestran en la interfaz."""

    def test_format_size_uses_binary_units(self) -> None:
        """Convierte bytes a B, KB y MB con coma decimal."""
        self.assertEqual(format_size(512), "512 B")
        self.assertEqual(format_size(2048), "2,0 KB")
        self.assertEqual(format_size(1024 * 1024 * 3), "3,0 MB")

    def test_format_fps_from_duration(self) -> None:
        """Calcula los fps equivalentes a una duracion en milisegundos."""
        self.assertEqual(format_fps(100), "≈ 10,0 fps")
        self.assertEqual(format_fps(250), "≈ 4,0 fps")
        self.assertEqual(format_fps(80), "≈ 12,5 fps")


if __name__ == "__main__":
    unittest.main()
