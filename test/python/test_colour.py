import unittest

import helpers  # noqa: F401
from inspire_lib import colour, samples


class Colour(unittest.TestCase):
    def test_contrast_matches_the_published_examples(self):
        self.assertAlmostEqual(colour.contrast([0, 0, 0], [255, 255, 255]), 21.0, places=6)
        self.assertAlmostEqual(colour.contrast([119, 119, 119], [255, 255, 255]), 4.478, places=3)
        self.assertAlmostEqual(colour.contrast([255, 255, 255], [119, 119, 119]), 4.478, places=3)

    def test_hex_and_oklab_round_trip(self):
        for value in ("#000000", "#ffffff", "#c4623b", "#0a84ff", "#7f7f7f"):
            self.assertEqual(colour.to_hex(colour.oklab_to_rgb(colour.rgb_to_oklab(colour.from_hex(value)))), value)
        self.assertEqual(colour.from_hex("#abc"), [170, 187, 204])

    def test_rounding_is_the_javascript_kind(self):
        self.assertEqual([colour.js_round(v) for v in (0.5, 1.5, 2.5, -0.5, -1.5, 2.4999)], [1, 2, 3, 0, -1, 2])

    def test_the_same_references_give_the_same_palette(self):
        pins = [{"file": "r%d" % i, "colours": helpers.swatches(samples.WARM, i)} for i in range(8)]
        first, second = colour.board_palette(pins), colour.board_palette(pins)
        self.assertEqual(first, second)
        self.assertEqual(first["verdict"], "COHERENT")
        self.assertEqual(first["mood"]["temperature"], "warm")
        self.assertGreaterEqual(first["roles"]["text"]["contrast"], 7)

    def test_too_few_is_refused_and_worded_for_the_caller(self):
        pins = [{"file": "r%d" % i, "colours": helpers.swatches(samples.WARM, i)} for i in range(3)]
        result = colour.board_palette(pins, noun="references", whole="set")
        self.assertEqual(result["status"], 2)
        self.assertIn("3 references", result["reason"])

    def test_a_readable_accent_is_found_or_refused(self):
        white = [255, 255, 255]
        got = colour.readable_on(colour.rgb_to_oklab([255, 220, 0]), white)
        self.assertGreaterEqual(colour.contrast(got, white), 4.5)

    def test_tokens_are_in_the_shape_the_other_skills_read(self):
        pins = [{"file": "r%d" % i, "colours": helpers.swatches(samples.WARM, i)} for i in range(8)]
        tokens = colour.proposed_tokens(colour.board_palette(pins))
        self.assertEqual(tokens["color"]["accent"]["$type"], "color")
        self.assertRegex(tokens["color"]["accent"]["$value"], r"^#[0-9a-f]{6}$")
        self.assertIn("fe-inspire", tokens["$description"])


if __name__ == "__main__":
    unittest.main()
