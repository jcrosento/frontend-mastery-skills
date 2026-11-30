import os
import tempfile
import unittest

import helpers
from inspire_lib import behance, guide, samples


class Parsing(unittest.TestCase):
    def test_the_current_page_shape(self):
        page = behance.parse(samples.behance_page("new"), "/somewhere/Project.html")
        self.assertEqual(page["status"], "ok")
        self.assertEqual((page["id"], page["title"], page["published"]), ("1001", "Clay Studio Identity 1", "2026-01-01"))
        self.assertEqual(page["owners"], [{"name": "Ana Reyes", "url": "https://www.behance.net/anareyes"}])
        self.assertEqual(page["fields"], ["Branding", "Graphic Design"])
        self.assertEqual(page["tags"], ["branding", "packaging", "terracotta"])
        self.assertEqual(page["tools"], ["Adobe Illustrator", "Figma"])
        self.assertEqual(page["stats"], {"views": 4200, "appreciations": 310, "comments": 12})
        self.assertEqual(page["colours"], ["#c4623b", "#eee6d8"])
        self.assertEqual(page["background"], "#fbf7f0")
        self.assertEqual(page["modules"], {"image": 3, "text": 1, "grid": 1, "embed": 1})
        self.assertEqual(page["order"][:3], ["image", "text", "image"])
        self.assertEqual(page["images"][0], {"name": "p1img0.png", "width": 1920, "height": 1280})
        self.assertEqual(page["shapes"], {"landscape": 5})
        self.assertEqual(page["file"], "Project.html")

    def test_the_older_page_shape(self):
        page = behance.parse(samples.behance_page("old"))
        self.assertEqual(page["status"], "ok")
        self.assertEqual(page["owners"][0]["name"], "Ana Reyes")
        self.assertEqual(page["fields"], ["Branding", "Graphic Design"])
        self.assertEqual(page["modules"], {"image": 3, "text": 1, "grid": 1})
        self.assertEqual(page["stats"]["views"], 4200)
        self.assertEqual(page["shapes"], {"landscape": 3, "portrait": 1})
        self.assertEqual(page["published"], "2026-01-01")

    def test_every_fact_says_where_it_came_from(self):
        page = behance.parse(samples.behance_page("new"))
        self.assertEqual(page["provenance"]["tags"], "state")
        self.assertEqual(page["provenance"]["tools"], "state (unverified key)")
        self.assertEqual(page["provenance"]["colours"], "state (unverified key)")
        self.assertEqual(page["unused"], ["premium"])

    def test_data_that_moved_is_found_by_its_shape_and_said_so(self):
        page = behance.parse(samples.behance_page("moved"))
        self.assertEqual((page["status"], page["title"]), ("ok", "Clay Studio Identity 1"))
        self.assertIn("found by its shape", page["notes"][0])

    def test_a_page_without_its_data_block_is_thin_not_wrong(self):
        page = behance.parse(samples.behance_page("meta"))
        self.assertEqual(page["status"], "thin")
        self.assertEqual(page["title"], "Clay Studio Identity 1")
        self.assertEqual(page["url"], "https://www.behance.net/gallery/1001/Clay-Studio-Identity")
        self.assertEqual(page["id"], "1001")
        self.assertEqual(page["owners"], [{"name": "Ana Reyes", "url": ""}])
        self.assertEqual(page["tags"], ["branding", "clay"])
        self.assertEqual(page["provenance"]["tags"], "json-ld")
        self.assertEqual(len(page["images"]), 3)  # the 50px avatar is left out
        self.assertEqual(page["provenance"]["images"], "dom (<img> 600px or wider)")
        self.assertEqual(page["tools"], [])

    def test_tag_links_are_the_last_resort(self):
        html = '<html><head><title>Thing on Behance</title><link rel="canonical" href="https://www.behance.net/gallery/5/Thing"></head><body><a href="/search/projects?tags=ceramics">ceramics</a><a href="/search/projects?search=clay">clay</a><a href="/about">about</a></body></html>'
        page = behance.parse(html)
        self.assertEqual((page["tags"], page["provenance"]["tags"], page["title"]), (["ceramics", "clay"], "dom (tag links)", "Thing"))

    def test_a_sign_in_page_is_named_as_one(self):
        page = behance.parse(samples.behance_page("shell"))
        self.assertEqual(page["status"], "shell")
        self.assertIn("Webpage, Complete", page["notes"][0])

    def test_a_page_from_somewhere_else_is_refused(self):
        page = behance.parse("<html><head><title>My blog</title></head><body><img src='a.jpg' width='900'></body></html>")
        self.assertEqual(page["status"], "not-behance")

    def test_broken_markup_and_broken_data_do_not_crash(self):
        for html in ("", "<html><head><title>Behance", '<script type="application/json" id="beconfig-store_state">{not json</script><title>Behance</title>', '<script type="application/json" id="beconfig-store_state">[1,2]</script><title>Behance</title>',
                     '<script type="application/json" id="beconfig-store_state">{"project":{"project":{"name":"x","modules":"oops","owners":"oops","tags":[null,5],"stats":[1]}}}</script>'):
            self.assertIn(behance.parse(html)["status"], ("ok", "thin", "shell", "not-behance"))

    def test_fonts_sizes_and_colours_are_kept_and_the_words_are_not(self):
        page = behance.parse(samples.behance_page("new"))
        self.assertEqual(sorted(k for k, _ in page["type"]["families"]), ["Inter", "Playfair Display"])
        self.assertEqual(sorted(k for k, _ in page["type"]["sizes"]), ["18px", "48px"])
        self.assertEqual(page["type"]["colours"], [["#2e2018", 2]])
        self.assertEqual(page["type"]["words"], 14)
        text = repr(behance.public(page))
        for prose in ("calm brand", "six weeks", "small studio", "player.example"):
            self.assertNotIn(prose, text)

    def test_a_gated_project_says_to_sign_in(self):
        project = samples.behance_project()
        project["modules"] = []
        project["matureAccess"] = "LOGGED_OUT"
        html = '<title>X :: Behance</title><script type="application/json" id="beconfig-store_state">%s</script>' % __import__("json").dumps({"project": {"project": project}})
        self.assertIn("Sign in", " ".join(behance.parse(html)["notes"]))

    def test_colours_are_read_in_every_form_the_page_may_use(self):
        self.assertEqual(behance.parse_colour({"r": 196, "g": 98, "b": 59}), [196, 98, 59])
        self.assertEqual(behance.parse_colour("FBF7F0"), [251, 247, 240])
        self.assertEqual(behance.parse_colour("#abc"), [170, 187, 204])
        self.assertEqual(behance.parse_colour("rgb(46, 32, 24)"), [46, 32, 24])
        for bad in (None, "", "red-ish", {"r": 999, "g": 0, "b": 0}, {"h": 1}, "rgb(300, 0, 0)", 12):
            self.assertIsNone(behance.parse_colour(bad))


class Files(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.page = os.path.join(self.dir.name, "My Project.html")
        with open(self.page, "w") as handle:
            handle.write(samples.behance_page("new"))

    def tearDown(self):
        self.dir.cleanup()

    def _files(self, names, parts=samples.WARM):
        folder = os.path.join(self.dir.name, "My Project_files")
        os.makedirs(folder, exist_ok=True)
        for name in names:
            with open(os.path.join(folder, name), "wb") as handle:
                handle.write(samples.png(parts))
        return folder

    def test_colour_comes_from_the_pictures_saved_beside_the_page(self):
        self._files(["p1img0.png", "p1img1.png", "p1img8.png"])
        self._files(["avatar.png", "other-project-cover.png"], samples.DARK)
        record = behance.read_file(self.page)
        seen = []

        def decode(path):
            seen.append(os.path.basename(path))
            return helpers.fake_decode_file(path)

        colours, how = behance.project_colours(self.page, record, 4, decode)
        self.assertEqual(sorted(seen), ["p1img0.png", "p1img1.png", "p1img8.png"])
        self.assertEqual(how, "pixels of 3 saved pictures")
        self.assertAlmostEqual(sum(c["w"] for c in colours), 1.0, places=9)
        self.assertLessEqual(len(colours), 5)
        self.assertEqual({c["pin"] for c in colours}, {4})

    def test_without_pictures_the_colours_listed_on_the_page_are_used(self):
        record = behance.read_file(self.page)
        colours, how = behance.project_colours(self.page, record, 0, helpers.fake_decode_file)
        self.assertEqual((len(colours), how), (2, "colours listed on the page"))
        self._files(["p1img0.png"])
        self.assertEqual(behance.project_colours(self.page, record, 0, None)[1], "colours listed on the page")

    def test_no_file_outside_the_saved_folder_is_ever_opened(self):
        secret = os.path.join(self.dir.name, "secret.png")
        with open(secret, "wb") as handle:
            handle.write(samples.png(samples.DARK))
        self._files(["p1img0.png"])
        record = behance.read_file(self.page)
        record["_names"] = ["../secret.png", secret, "p1img0.png"]
        opened = []
        behance.project_colours(self.page, record, 0, lambda path: opened.append(path) or helpers.fake_decode_file(path))
        self.assertEqual([os.path.basename(p) for p in opened], ["p1img0.png"])
        self.assertTrue(all(os.path.dirname(p).endswith("My Project_files") for p in opened))

    def test_when_no_name_matches_small_pictures_are_left_out(self):
        self._files(["renamed-by-browser.png"])
        record = behance.read_file(self.page)
        small = behance.project_colours(self.page, record, 0, lambda path: (helpers.fake_decode_file(path)[0], 120, 120))
        large = behance.project_colours(self.page, record, 0, helpers.fake_decode_file)
        self.assertEqual(small[1], "colours listed on the page")
        self.assertEqual(large[1], "pixels of 1 saved picture")

    def test_single_file_saves_and_huge_files_are_refused_with_a_reason(self):
        mht = os.path.join(self.dir.name, "page.mhtml")
        with open(mht, "wb") as handle:
            handle.write(b"From: <Saved by Blink>\r\nMIME-Version: 1.0\r\nContent-Type: multipart/related;\r\n\r\n")
        with self.assertRaises(ValueError) as caught:
            behance.read_file(mht)
        self.assertIn("single-file save", str(caught.exception))

    def test_pages_become_works_one_vote_each_and_repeats_are_dropped(self):
        self._files(["p1img0.png"])
        copy = os.path.join(self.dir.name, "copy.html")
        shell = os.path.join(self.dir.name, "shell.html")
        with open(copy, "w") as handle:
            handle.write(samples.behance_page("new"))
        with open(shell, "w") as handle:
            handle.write(samples.behance_page("shell"))
        said = []
        works, records = guide.behance_works([self.page, copy, shell, os.path.join(self.dir.name, "missing.html")], helpers.fake_decode_file, said.append)
        self.assertEqual(len(works), 1)
        self.assertEqual((works[0]["label"], works[0]["depth"], works[0]["owner"]), ("Clay Studio Identity 1 by Ana Reyes", "pixels", "Ana Reyes"))
        self.assertEqual(records[0]["colourFrom"], "pixels of 1 saved picture")
        self.assertEqual(len([line for line in said if line.startswith("SKIPPED")]), 3)


if __name__ == "__main__":
    unittest.main()
