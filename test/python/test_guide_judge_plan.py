import json
import os
import random
import tempfile
import unittest

import helpers
from inspire_lib import behance, colour, guide, judge, plan, samples


def records(owners):
    out = []
    for n, owner in enumerate(owners, 1):
        record = behance.parse(samples.behance_page("new", n, owner=owner), "p%d.html" % n)
        record["colourFrom"] = "pixels of 5 saved pictures"
        out.append(record)
    return out


def project_works(owners, depth="pixels"):
    return [helpers.work("Clay Studio Identity %d by %s" % (n, owner), source="behance", depth=depth, owner=owner) for n, owner in enumerate(owners, 1)]


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old = os.getcwd()
        os.chdir(self.tmp.name)

    def tearDown(self):
        os.chdir(self.old)
        self.tmp.cleanup()

    def written(self, name, works, recs=(), pins=None):
        built = guide.build(name, works, recs, pins, date="2026-01-02")
        out = os.path.join("design", "style-guide", name)
        guide.write(built, out)
        return out, built

    def edit(self, out, role, value):
        path = os.path.join(out, "tokens.proposed.json")
        with open(path) as handle:
            tokens = json.load(handle)
        tokens["color"][role]["$value"] = value
        with open(path, "w") as handle:
            json.dump(tokens, handle)


class Guide(Base):
    def test_nothing_that_names_a_pin_is_written(self):
        fake = samples.FakePinterest(pins=[samples.pin(i) for i in range(10)] + [samples.pin(77, dominant="#000000", title="Odd dark one")])
        fake.images["https://i.pinimg.com/600x/aa/bb/cc/pin77.jpg"] = samples.png(samples.DARK)
        works, summary, private = guide.pinterest_works(helpers.api(fake), {"id": "111"}, None, 60, "auto", helpers.fake_decode)
        out, built = self.written("warm", works, [], summary)
        self.assertEqual(built["odd"]["pins"], ["pin-11"])
        self.assertEqual(private["pin-11"]["title"], "Odd dark one")
        everything = ""
        for name in os.listdir(out):
            with open(os.path.join(out, name)) as handle:
                everything += handle.read()
        for forbidden in ("9000", "pinimg", "Warm studio shelf", "Odd dark one", "example.com", "pinterest.com/pin", "terracotta and linen", "clay pots", "pin-11", "tester"):
            self.assertNotIn(forbidden, everything, forbidden)
        self.assertIn("1 Pinterest pin (named in the terminal when collected)", everything)
        with open(os.path.join(out, "inspiration.json")) as handle:
            evidence = json.load(handle)
        self.assertEqual(evidence["pinterest"]["pins"], 11)
        self.assertNotIn("keywords", evidence["pinterest"])

    def test_the_files_have_the_shapes_the_other_skills_read(self):
        out, _ = self.written("warm", [helpers.work("a%d.png" % i) for i in range(8)])
        with open(os.path.join(out, "palette.json")) as handle:
            palette = json.load(handle)
        with open(os.path.join(out, "tokens.proposed.json")) as handle:
            tokens = json.load(handle)
        for key in ("board", "date", "status", "verdict", "pins", "mode", "agreement", "mood", "swatches", "roles", "problems", "notes", "outliers", "files", "unread"):
            self.assertIn(key, palette)
        self.assertEqual((palette["board"], palette["date"], palette["pins"]), ("warm", "2026-01-02", 8))
        self.assertEqual(sorted(tokens["color"]), sorted(palette["roles"]))
        for token in tokens["color"].values():
            self.assertEqual(token["$type"], "color")
            self.assertRegex(token["$value"], r"^#[0-9a-f]{6}$")

    def test_one_project_is_one_vote_however_many_pictures_it_has(self):
        works = [helpers.work("pin-%02d" % i, source="pinterest") for i in range(9)] + [helpers.work("Big dark project", samples.DARK, source="behance", owner="X")]
        built = guide.build("set", works)
        self.assertEqual(built["result"]["pins"], 10)
        self.assertEqual(built["result"]["mode"], "light")

    def test_too_few_references_writes_nothing(self):
        built = guide.build("few", [helpers.work("a%d.png" % i) for i in range(4)])
        self.assertEqual(built["result"]["status"], 2)
        self.assertNotIn("palette", built)

    def test_references_without_colour_are_counted_but_do_not_vote(self):
        works = [helpers.work("a%d.png" % i) for i in range(7)] + [{"source": "behance", "label": "No colour", "colours": [], "depth": "none"}]
        built = guide.build("set", works)
        self.assertEqual((built["evidence"]["works"]["total"], built["evidence"]["works"]["withColour"], built["result"]["pins"]), (8, 7, 7))
        self.assertEqual(built["palette"]["unread"], ["No colour"])

    def test_behance_evidence_is_counted_per_project_and_credited(self):
        owners = ["Ana Reyes", "Ben Cruz", "Cy Lim", "Ana Reyes", "Dee Tan", "Eli Go"]
        out, built = self.written("clay", project_works(owners), records(owners))
        be = built["evidence"]["behance"]
        self.assertEqual((be["projects"], be["owners"]), (6, 5))
        self.assertEqual(be["tags"][0], ["branding", 6])
        self.assertEqual(be["tools"], [["Adobe Illustrator", 6], ["Figma", 6]])
        self.assertEqual(be["modules"]["image"], 18)
        self.assertEqual(be["type"]["families"], [["Inter", 6], ["Playfair Display", 6]])
        with open(os.path.join(out, "style-guide.md")) as handle:
            text = handle.read()
        self.assertIn("6 projects by 5 designers.", text)
        self.assertIn("Clay Studio Identity 1, Ana Reyes, https://www.behance.net/gallery/1001/Clay-Studio-Identity", text)
        self.assertNotIn("calm brand", text)

    def test_running_again_replaces_the_measured_block_only(self):
        out, built = self.written("warm", [helpers.work("a%d.png" % i) for i in range(8)])
        path = os.path.join(out, "style-guide.md")
        with open(path) as handle:
            text = handle.read()
        text = text.replace("<Three mood words>. Not <three words it is not>.", "Calm, earthy, handmade. Not glossy, loud, corporate.")
        with open(path, "w") as handle:
            handle.write(text)
        self.written("warm", [helpers.work("b%d.png" % i) for i in range(12)])
        with open(path) as handle:
            again = handle.read()
        self.assertIn("Calm, earthy, handmade.", again)
        self.assertIn("12 saved images", again)
        self.assertNotIn("8 saved images", again)
        self.assertEqual((again.count(guide.START), again.count(guide.END)), (1, 1))

    def test_a_guide_without_the_block_is_left_alone(self):
        out = os.path.join("design", "style-guide", "warm")
        os.makedirs(out)
        with open(os.path.join(out, "style-guide.md"), "w") as handle:
            handle.write("# Written by fe-pinterest\n")
        said = guide.write(guide.build("warm", [helpers.work("a%d.png" % i) for i in range(8)]), out)
        with open(os.path.join(out, "style-guide.md")) as handle:
            self.assertEqual(handle.read(), "# Written by fe-pinterest\n")
        self.assertTrue(any(line.startswith("KEPT") for line in said))

    def test_names_become_safe_folder_names(self):
        self.assertEqual(guide.slug("Warm Studio / 2026!"), "warm-studio-2026")
        self.assertEqual(guide.slug("../../etc"), "etc")
        self.assertEqual(guide.slug("///"), "guide")


class Judge(Base):
    def verdict(self, out, css=None):
        status, lines, verdict = judge.judge(out, css)
        self.assertTrue(lines[-2].startswith("VERDICT %s" % verdict), lines)
        self.assertTrue(lines[-1].startswith("NEXT "), lines)
        self.assertEqual(status, {"READY": 0, "COULD NOT RUN": 2}.get(verdict, 1))
        return verdict, lines

    def test_a_coherent_readable_guide_is_ready_and_waits_for_approval(self):
        out, _ = self.written("warm", [helpers.work("a%d.png" % i) for i in range(12)])
        verdict, lines = self.verdict(out)
        self.assertEqual(verdict, "READY")
        self.assertIn("fill the by-eye parts", lines[-1])
        path = os.path.join(out, "style-guide.md")
        with open(path) as handle:
            text = handle.read().replace("<Three mood words>", "Calm, earthy, handmade")
        with open(path, "w") as handle:
            handle.write(text)
        self.assertIn('wait for "approve"', self.verdict(out)[1][-1])
        with open(path, "w") as handle:
            handle.write(text.replace("Approved by: not yet approved", "Approved by: Jo, 2026-01-03"))
        self.assertIn("inspire.py plan", self.verdict(out)[1][-1])

    def test_two_looks_are_mixed(self):
        works = [helpers.work("a%d.png" % i) for i in range(7)] + [helpers.work("d%d.png" % i, samples.DARK) for i in range(7)]
        verdict, lines = self.verdict(self.written("mixed", works)[0])
        self.assertEqual(verdict, "MIXED")
        self.assertIn("Do not average two looks", lines[-1])

    def test_one_designer_is_thin(self):
        owners = ["Ana Reyes"] * 4 + ["Ben Cruz"] * 4
        verdict, lines = self.verdict(self.written("clay", project_works(owners), records(owners))[0])
        self.assertEqual(verdict, "THIN")
        self.assertTrue(any("8 Behance projects by 2 designers" in line for line in lines))

    def test_three_designers_or_a_pin_majority_is_broad_enough(self):
        owners = ["Ana Reyes", "Ben Cruz", "Cy Lim"] * 3
        self.assertEqual(self.verdict(self.written("clay", project_works(owners), records(owners))[0])[0], "READY")
        works = project_works(["Ana Reyes"] * 3) + [helpers.work("pin-%02d" % i, source="pinterest") for i in range(9)]
        self.assertEqual(self.verdict(self.written("both", works, records(["Ana Reyes"] * 3), {"pins": 9, "media": {"image": 9}, "noColour": 0, "keywords": []})[0])[0], "READY")

    def test_one_listed_colour_per_reference_is_thin(self):
        works = [helpers.work("pin-%02d" % i, [([196, 98 + i, 59], 1.0)], source="pinterest", depth="dominant") for i in range(10)]
        verdict, lines = self.verdict(self.written("flat", works, [], {"pins": 10, "media": {"image": 10}, "noColour": 0, "keywords": []})[0])
        self.assertEqual(verdict, "THIN")
        self.assertTrue(any("install Pillow" in line for line in lines))

    def test_a_hand_edit_that_does_not_read_is_off(self):
        out, _ = self.written("warm", [helpers.work("a%d.png" % i) for i in range(12)])
        self.edit(out, "text-muted", "#c9c2b6")
        verdict, lines = self.verdict(out)
        self.assertEqual(verdict, "OFF")
        self.assertTrue(any(line.startswith("CHECK fail  text-muted reads on canvas") for line in lines))
        self.assertTrue(any("text-muted was changed by hand" in line for line in lines))

    def test_an_accent_the_references_do_not_show_is_off(self):
        out, _ = self.written("warm", [helpers.work("a%d.png" % i) for i in range(12)])
        self.edit(out, "accent", "#1d4ed8")
        verdict, lines = self.verdict(out)
        self.assertEqual(verdict, "OFF")
        self.assertTrue(any(line.startswith("CHECK fail  accent is a colour the references show") for line in lines))

    def test_a_hand_edit_inside_the_same_hue_that_still_reads_is_allowed(self):
        out, built = self.written("warm", [helpers.work("a%d.png" % i) for i in range(12)])
        lab = colour.rgb_to_oklab(colour.from_hex(built["tokens"]["color"]["accent"]["$value"]))
        darker = colour.to_hex(colour.oklab_to_rgb([lab[0] - 0.06, lab[1], lab[2]]))
        self.edit(out, "accent", darker)
        verdict, lines = self.verdict(out)
        self.assertEqual(verdict, "READY")
        self.assertTrue(any("accent was changed by hand" in line for line in lines))

    def test_code_off_the_palette_is_off_with_file_and_line(self):
        out, built = self.written("warm", [helpers.work("a%d.png" % i) for i in range(12)])
        os.makedirs("src")
        colors = built["tokens"]["color"]
        with open(os.path.join("src", "site.css"), "w") as handle:
            handle.write("body { color: %s; background: %s }\n.btn { background: #2563eb; box-shadow: 0 1px 2px rgba(0, 0, 0, 0.12) }\n" % (colors["text"]["$value"], colors["canvas"]["$value"].upper()))
        verdict, lines = self.verdict(out, ["src"])
        self.assertEqual(verdict, "OFF")
        off = [line for line in lines if line.startswith("OFF PALETTE")]
        self.assertEqual(len(off), 1)
        self.assertIn("#2563eb", off[0])
        self.assertIn("site.css:2", off[0])
        with open(os.path.join("src", "site.css"), "w") as handle:
            handle.write("body { color: %s }\n" % colors["text"]["$value"])
        verdict, lines = self.verdict(out, ["src"])
        self.assertEqual(verdict, "READY")
        self.assertIn("fe-second-eye", lines[-1])

    def test_no_style_files_is_not_a_pass(self):
        out, _ = self.written("warm", [helpers.work("a%d.png" % i) for i in range(12)])
        os.makedirs("empty")
        self.assertEqual(self.verdict(out, ["empty"])[0], "OFF")

    def test_a_missing_or_broken_guide_could_not_run(self):
        self.assertEqual(self.verdict("nowhere")[0], "COULD NOT RUN")
        out, _ = self.written("warm", [helpers.work("a%d.png" % i) for i in range(12)])
        self.edit(out, "accent", "terracotta")
        self.assertEqual(self.verdict(out)[0], "COULD NOT RUN")

    def test_a_guide_written_by_fe_pinterest_can_be_judged_too(self):
        out, _ = self.written("warm", [helpers.work("a%d.png" % i) for i in range(12)])
        os.remove(os.path.join(out, "inspiration.json"))
        verdict, lines = self.verdict(out)
        self.assertEqual(verdict, "READY")
        self.assertTrue(any("breadth of evidence was not checked" in line for line in lines))

    def test_what_the_script_proposes_it_never_calls_off(self):
        rng = random.Random(7)
        seen = {}
        for n in range(150):
            base = [[rng.randint(0, 255) for _ in range(3)] for _ in range(rng.randint(1, 4))]
            works = []
            for i in range(rng.randint(6, 24)):
                parts = [([max(0, min(255, v + rng.randint(-15, 15))) for v in rng.choice(base)], 1.0) for _ in range(rng.randint(1, 5))]
                works.append(helpers.work("r%d.png" % i, [(rgb, 1.0 / len(parts)) for rgb, _ in parts]))
            out, _ = self.written("fuzz-%d" % n, works)
            verdict, lines = self.verdict(out)
            seen[verdict] = seen.get(verdict, 0) + 1
            self.assertIn(verdict, ("READY", "MIXED"), "\n".join(lines))
        self.assertGreater(seen.get("READY", 0), 10)
        self.assertGreater(seen.get("MIXED", 0), 10)


class Plan(Base):
    def ready(self, recs=False):
        owners = ["Ana Reyes", "Ben Cruz", "Cy Lim"] * 4
        if recs:
            return self.written("warm", project_works(owners), records(owners))
        return self.written("warm", [helpers.work("a%d.png" % i) for i in range(12)])

    def test_a_new_site_gets_ordered_steps_that_start_with_approval(self):
        out, _ = self.ready(recs=True)
        status, lines = plan.plan(out, "auto")
        self.assertEqual(status, 0)
        self.assertEqual(lines[0], "PLAN new  guide warm  verdict READY")
        steps = [line for line in lines if line.startswith("STEP")]
        self.assertIn('"approve"', steps[0])
        self.assertEqual([word for word in ("fe-concept", "fe-system", "fe-build", "judge", "fe-second-eye") if any(word in s for s in steps)], ["fe-concept", "fe-system", "fe-build", "judge", "fe-second-eye"])
        self.assertTrue(any(line.startswith("EVIDENCE type") and "do not take their font files" in line for line in lines))
        self.assertEqual(lines[-1], "NEXT Do STEP 1 now.")

    def test_a_redesign_maps_every_role_and_lists_what_is_left_over(self):
        out, built = self.ready()
        colors = built["tokens"]["color"]
        os.makedirs("src")
        with open(os.path.join("src", "site.css"), "w") as handle:
            handle.write("body { color: %s; background: #ffffff; font-family: Inter, sans-serif }\n.btn { background: #2563eb; color: #ffffff }\n.ok { color: #16a34a }\n" % colors["text"]["$value"])
        status, lines = plan.plan(out, "auto")
        self.assertEqual(status, 0)
        self.assertEqual(lines[0], "PLAN redesign  guide warm  verdict READY")
        roles = {line.split()[1]: line.split()[3] for line in lines if line.startswith("ROLE")}
        self.assertEqual(sorted(roles), sorted(colors))
        self.assertEqual((roles["text"], roles["canvas"], roles["accent"]), ("keep", "move", "replace"))
        left = [line.split()[2] for line in lines if line.startswith("LEFT OVER")]
        self.assertEqual(sorted(left), ["#16a34a", "#2563eb"])
        self.assertTrue(any("#ffffff does" in line and "Do not find-and-replace" in line for line in lines))
        self.assertTrue(any(line.startswith("FONTS now: Inter (1)") for line in lines))
        self.assertIn("SCOPE Colour, type and corner shape change. Layout and behaviour do not.", lines)
        self.assertIn("ROUTE fe-system", lines)

    def test_existing_tokens_are_matched_by_role_name(self):
        out, built = self.ready()
        os.makedirs("design", exist_ok=True)
        with open(os.path.join("design", "tokens.json"), "w") as handle:
            json.dump({"color": {"brand": {"accent": {"$value": "#2563eb", "$type": "color"}}, "text": {"$value": built["tokens"]["color"]["text"]["$value"]}}}, handle)
        status, lines = plan.plan(out, "auto")
        self.assertEqual(lines[0].split()[1], "redesign")
        accent = next(line for line in lines if line.startswith("ROLE accent"))
        self.assertIn("#2563eb today under the same name", accent)

    def test_a_layers_spec_routes_the_colour_through_fe_layers(self):
        out, _ = self.ready()
        os.makedirs(os.path.join("design", "layers", "site"))
        with open(os.path.join("design", "layers", "site", "spec.json"), "w") as handle:
            handle.write("{}")
        os.makedirs("src")
        with open(os.path.join("src", "a.css"), "w") as handle:
            handle.write("a { color: #123456 }\n")
        status, lines = plan.plan(out, "redesign")
        self.assertTrue(any(line.startswith("ROUTE fe-layers") for line in lines))
        self.assertTrue(any("layers.mjs colour design/layers/site/spec.json" in line.replace(os.sep, "/") for line in lines))

    def test_a_guide_that_is_not_ready_gets_no_plan(self):
        works = [helpers.work("a%d.png" % i) for i in range(7)] + [helpers.work("d%d.png" % i, samples.DARK) for i in range(7)]
        out, _ = self.written("mixed", works)
        status, lines = plan.plan(out)
        self.assertEqual(status, 1)
        self.assertTrue(lines[0].startswith("PLAN refused: the guide is MIXED"))
        self.assertTrue(lines[-1].startswith("NEXT "))
        self.assertEqual(plan.plan("nowhere")[0], 2)

    def test_a_redesign_with_nothing_to_read_says_so(self):
        out, _ = self.ready()
        status, lines = plan.plan(out, "redesign")
        self.assertEqual(status, 2)
        self.assertIn("--css", lines[-1])


if __name__ == "__main__":
    unittest.main()
