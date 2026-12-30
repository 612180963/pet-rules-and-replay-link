from unittest import TestCase
from rgba_edits import stroke_points, same_view_pixels


class InputTests(TestCase):
    def test_fractional_endpoints_and_invalid_images(self):
        with self.assertRaises(ValueError):
            stroke_points((0, 0), (3.5, 4))
        with self.assertRaises(OSError):
            same_view_pixels(b"invalid", b"invalid")
        self.assertEqual(stroke_points((0, 0), (1, 1)), [(0, 0), (1, 1)])
