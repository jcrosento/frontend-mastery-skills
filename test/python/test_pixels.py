import os
import tempfile
import unittest

import helpers  # noqa: F401
from inspire_lib import colour, pixels, samples


@unittest.skipUnless(pixels.available(), "Pillow is not installed")
class Pixels(unittest.TestCase):
    def test_a_picture_is_shrunk_and_its_main_colours_come_out_right(self):
        rgba, width, height = pixels.decode(samples.png(samples.WARM, 640, 480))
        self.assertEqual((width, height), (640, 480))
        self.assertEqual(len(rgba), 48 * 36 * 4)
        got = colour.pin_colours(rgba, 0)
        top = colour.to_hex(colour.oklab_to_rgb(got[0]["lab"]))
        self.assertLess(colour.distance(got[0]["lab"], colour.rgb_to_oklab([238, 230, 216])), 0.02, top)
        self.assertAlmostEqual(got[0]["w"], 0.6, delta=0.05)

    def test_a_small_picture_is_not_enlarged(self):
        rgba, width, height = pixels.decode(samples.png(samples.DARK, 20, 10))
        self.assertEqual((width, height, len(rgba)), (20, 10, 20 * 10 * 4))

    def test_what_is_not_a_picture_gives_none(self):
        for data in (b"", b"not a picture", b"\x89PNG\r\n\x1a\n" + b"\x00" * 40, None):
            self.assertIsNone(pixels.decode(data))

    def test_a_file_over_the_size_cap_is_not_opened(self):
        self.assertIsNone(pixels.decode(b"\x00" * (pixels.MAX_BYTES + 1)))

    def test_files_are_listed_in_order_and_only_pictures(self):
        with tempfile.TemporaryDirectory() as folder:
            for name in ("b.PNG", "a.jpg", "notes.txt", "c.webp"):
                with open(os.path.join(folder, name), "wb") as handle:
                    handle.write(samples.png(samples.WARM))
            os.makedirs(os.path.join(folder, "sub.png"))
            self.assertEqual(pixels.list_images(folder), ["a.jpg", "b.PNG", "c.webp"])
            self.assertIsNotNone(pixels.decode_file(os.path.join(folder, "a.jpg")))
            self.assertIsNone(pixels.decode_file(os.path.join(folder, "missing.jpg")))


class WithoutPillow(unittest.TestCase):
    def test_the_hand_made_test_picture_is_a_valid_png(self):
        data = samples.png(samples.WARM, 8, 8)
        self.assertTrue(data.startswith(b"\x89PNG\r\n\x1a\n"))
        self.assertIn(b"IEND", data)


if __name__ == "__main__":
    unittest.main()
