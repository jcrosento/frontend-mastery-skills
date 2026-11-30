import json
import os
import tempfile
import unittest

import helpers  # noqa: F401
from inspire_lib import colour, cssread


def found(line, named=True):
    return [(colour.to_hex(rgb), round(alpha, 2)) for rgb, alpha, _ in cssread.line_colours(line, named)]


class Lines(unittest.TestCase):
    def test_every_common_way_to_write_a_colour(self):
        self.assertEqual(found("a { color: #abc }"), [("#aabbcc", 1.0)])
        self.assertEqual(found("a { color: #AABBCC80 }"), [("#aabbcc", 0.5)])
        self.assertEqual(found("a { color: #abc8 }"), [("#aabbcc", 0.53)])
        self.assertEqual(found("a { color: rgb(255, 0, 0) }"), [("#ff0000", 1.0)])
        self.assertEqual(found("a { color: rgba(255,0,0,.25) }"), [("#ff0000", 0.25)])
        self.assertEqual(found("a { color: rgb(255 0 0 / 80%) }"), [("#ff0000", 0.8)])
        self.assertEqual(found("a { color: rgb(100% 0% 0%) }"), [("#ff0000", 1.0)])
        self.assertEqual(found("a { color: hsl(120, 100%, 25%) }"), [("#008000", 1.0)])
        self.assertEqual(found("a { color: hsl(120deg 100% 25% / 0.4) }"), [("#008000", 0.4)])
        self.assertEqual(found("a { color: white; background: black }"), [("#ffffff", 1.0), ("#000000", 1.0)])
        self.assertEqual(found("  --accent: #c4623b;"), [("#c4623b", 1.0)])
        self.assertEqual(found("background: linear-gradient(#fff, #000)"), [("#ffffff", 1.0), ("#000000", 1.0)])
        self.assertEqual(found('<div class="bg-[#1a2b3c] text-[#fff]">', False), [("#1a2b3c", 1.0), ("#ffffff", 1.0)])
        self.assertEqual(found("const theme = { accent: '#c4623b' }", False), [("#c4623b", 1.0)])
        self.assertEqual(found('<path fill="#c4623b" />', False), [("#c4623b", 1.0)])

    def test_things_that_only_look_like_colours_are_left_out(self):
        for line in ("#add { margin: 0 }", "#fff {", '<a href="#bad">x</a>', '<a style="margin:0" href="#fed">x</a>', '<div id="#abc">', "url(#fade)", "a { color: var(--accent) }", "a { color: currentColor }", "see issue #123456", "a { color: rgb(var(--x)) }",
                     "a { transition: color 1s }", ".white-box { margin: 0 }", "a { color: #abcde }", "content: '&#169;'"):
            self.assertEqual(found(line), [], line)
        self.assertEqual(found("<p>A white wall: black tiles</p>", False), [])


class Scan(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def put(self, path, text):
        full = os.path.join(self.root, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w") as handle:
            handle.write(text)

    def test_project_files_are_read_and_dependencies_are_not(self):
        self.put("src/a.css", "a { color: #111111; font-family: 'Playfair Display', serif }\nb { color: #111111; font-family: var(--body) }\nc { color: rgba(0,0,0,.2); font-family: sans-serif }\n")
        self.put("src/B.astro", '<div class="text-[#222222]" style="font-family: Inter">x</div>\n')
        self.put("src/notes.md", "color: #333333\n")
        self.put("node_modules/x/x.css", "a { color: #444444 }\n")
        self.put("dist/x.css", "a { color: #555555 }\n")
        self.put(".cache/x.css", "a { color: #666666 }\n")
        self.put("src/min.css", "a{color:#777777}" * 400 + "\n")
        got = cssread.scan([os.path.join(self.root)])
        self.assertEqual(sorted(got["colours"]), ["#111111", "#222222"])
        self.assertEqual(got["colours"]["#111111"]["uses"], 2)
        self.assertTrue(got["colours"]["#111111"]["where"][0].endswith("a.css:1"))
        self.assertEqual(got["fonts"], {"Playfair Display": 1, "Inter": 1})
        self.assertEqual(got["files"], 3)

    def test_a_single_file_can_be_given(self):
        self.put("one.css", "a { color: #abcdef }\n")
        self.assertEqual(list(cssread.scan([os.path.join(self.root, "one.css")])["colours"]), ["#abcdef"])

    def test_token_files_are_read_however_they_nest(self):
        self.put("tokens.json", json.dumps({"color": {"text": {"$value": "#1F1A10", "$type": "color"}, "brand": {"accent": {"$value": "rgb(196, 98, 59)"}, "ghost": {"$value": "rgba(0,0,0,0.1)"}}, "ref": {"$value": "{color.text}"}}, "space": {"1": {"$value": "4px"}}}))
        self.assertEqual(cssread.token_colours(os.path.join(self.root, "tokens.json")), {"text": "#1f1a10", "brand.accent": "#c4623b"})


if __name__ == "__main__":
    unittest.main()
