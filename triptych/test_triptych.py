import unittest
from PIL import Image, ImageDraw
from triptych import crops, suggest


class TriptychTests(unittest.TestCase):
    def sheet(self):
        image = Image.new("RGB", (300, 100), "white")
        for left, color in [(15, "blue"), (120, "red"), (223, "green")]:
            ImageDraw.Draw(image).rectangle((left, 20, left + 50, 78), fill=color)
        return image

    def test_clear_layout_and_explicit_label_order(self):
        image = self.sheet()
        boxes = suggest(image)
        self.assertEqual(len(boxes), 3)
        result = crops(image, boxes, ["back", "front", "side"])
        self.assertEqual(list(result), ["back", "front", "side"])
        self.assertTrue(result["front"].startswith(b"\x89PNG"))

    def test_connected_bands_decline(self):
        image = self.sheet()
        ImageDraw.Draw(image).line((15, 49, 273, 49), fill="black")
        self.assertIsNone(suggest(image))

    def test_overlap_blank_and_duplicate_rejected(self):
        image = self.sheet()
        boxes = suggest(image)
        for proposed, labels in [
            ([boxes[0]] * 3, ["front", "side", "back"]),
            (boxes, ["front", "front", "back"]),
            ([(0, 0, 2, 2), *boxes[1:]], ["front", "side", "back"]),
        ]:
            with self.subTest(proposed=proposed, labels=labels):
                with self.assertRaises(ValueError):
                    crops(image, proposed, labels)


if __name__ == "__main__":
    unittest.main()
