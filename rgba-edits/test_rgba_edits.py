from io import BytesIO
import unittest
from PIL import Image
from rgba_edits import choose_binding_source, same_view_pixels, split_rgba


def png(image, level):
    stream = BytesIO()
    image.save(stream, format="PNG", compress_level=level)
    return stream.getvalue()


class EditTests(unittest.TestCase):
    def test_alpha_and_origin(self):
        source = Image.new("RGBA", (5, 4), (20, 15, 8, 100))
        base, accessory, origin = split_rgba(source, {(1, 1), (3, 2)})
        self.assertEqual(origin, (1, 1))
        self.assertEqual(accessory.size, (3, 2))
        self.assertEqual(accessory.getpixel((1, 0))[3], 0)
        self.assertEqual(Image.alpha_composite(base, self.layer_on_canvas(accessory, origin)).tobytes(),
                         source.tobytes())

    def layer_on_canvas(self, accessory, origin):
        canvas = Image.new("RGBA", (5, 4))
        canvas.paste(accessory, origin)
        return canvas

    def test_equivalent_encoding_retains_original_bytes(self):
        image = Image.new("RGBA", (5, 4), (20, 15, 8, 100))
        original, reviewed = png(image, 0), png(image, 9)
        self.assertNotEqual(original, reviewed)
        self.assertIs(choose_binding_source(original, reviewed), original)
        image.putpixel((0, 0), (20, 15, 8, 99))
        self.assertFalse(same_view_pixels(original, png(image, 9)))

    def test_empty_or_all_masks_refused(self):
        image = Image.new("RGBA", (1, 1), "red")
        for mask in [set(), {(0, 0)}, {(1, 0)}]:
            with self.assertRaises(ValueError):
                split_rgba(image, mask)
