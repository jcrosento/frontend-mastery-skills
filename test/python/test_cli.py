import json
import os
import stat
import tempfile
import unittest

import helpers
from inspire_lib import pixels, samples

TOKEN = "tok_secret_value_1234567890"


class Cli(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cwd = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def saved(self, count=7, owners=("Ana Reyes", "Ben Cruz", "Cy Lim", "Dee Tan"), pictures=True):
        folder = os.path.join(self.cwd, "saved")
        os.makedirs(folder, exist_ok=True)
        for n in range(1, count + 1):
            stem = os.path.join(folder, "Project %d" % n)
            with open(stem + ".html", "w") as handle:
                handle.write(samples.behance_page("new" if n % 2 else "old", n, owner=owners[n % len(owners)]))
            if pictures:
                os.makedirs(stem + "_files")
                for i in (0, 1, 2):
                    with open(os.path.join(stem + "_files", "p%dimg%d.png" % (n, i)), "wb") as handle:
                        handle.write(samples.png(samples.WARM, 640, 480))
        return folder

    def test_the_selftest_passes_and_needs_no_network(self):
        code, out = helpers.run(["--selftest"], cwd=self.cwd)
        self.assertEqual(code, 0, out)
        self.assertNotIn("FAIL", out)
        self.assertRegex(out, r"(\d+)/\1 selftest checks passed")

    def test_no_command_prints_the_usage_and_exits_2(self):
        code, out = helpers.run([], cwd=self.cwd)
        self.assertEqual(code, 2)
        self.assertIn("collect", out)

    def test_without_a_token_pinterest_commands_say_how_to_get_one(self):
        for args in (["boards"], ["collect", "--name", "x", "--board", "Warm Studio"]):
            code, out = helpers.run(args, cwd=self.cwd)
            self.assertEqual(code, 2, out)
            self.assertIn("PINTEREST_ACCESS_TOKEN", out)
            self.assertIn("references/pinterest-api.md", out)
        code, out = helpers.run(["token", "status"], cwd=self.cwd)
        self.assertEqual(code, 1)
        code, out = helpers.run(["doctor"], cwd=self.cwd)
        self.assertEqual(code, 0, out)
        self.assertIn("missing  Pinterest token", out)

    def test_boards_are_listed_through_the_api_and_the_token_is_never_printed(self):
        fake = samples.FakePinterest()
        with helpers.serve(fake) as base:
            env = {"PINTEREST_ACCESS_TOKEN": TOKEN, "FE_INSPIRE_API_BASE": base}
            code, out = helpers.run(["boards"], cwd=self.cwd, env=env)
            self.assertEqual(code, 0, out)
            self.assertIn("Warm Studio", out)
            self.assertIn("secret", out)
            self.assertNotIn(TOKEN, out)
            code, out = helpers.run(["doctor"], cwd=self.cwd, env=env)
            self.assertEqual(code, 0, out)
            self.assertIn('the account "tester"', out)
            self.assertNotIn(TOKEN, out)
            code, out = helpers.run(["boards"], cwd=self.cwd, env={"PINTEREST_ACCESS_TOKEN": "wrong-token-wrong-token", "FE_INSPIRE_API_BASE": base})
            self.assertEqual(code, 2, out)
            self.assertIn("Pinterest answered 401", out)
            self.assertIn("NEXT Pinterest refused the token", out)
            self.assertNotIn("wrong-token", out)

    def test_the_test_address_may_only_be_this_machine(self):
        code, out = helpers.run(["boards"], cwd=self.cwd, env={"PINTEREST_ACCESS_TOKEN": TOKEN, "FE_INSPIRE_API_BASE": "https://evil.example/v5"})
        self.assertEqual(code, 2)
        self.assertIn("127.0.0.1", out)

    def test_a_board_becomes_a_guide_and_no_pin_is_written(self):
        fake = samples.FakePinterest(pins=[samples.pin(i, dominant="#c4%02x3b" % (90 + i)) for i in range(14)])
        with helpers.serve(fake) as base:
            env = {"PINTEREST_ACCESS_TOKEN": TOKEN, "FE_INSPIRE_API_BASE": base}
            code, out = helpers.run(["collect", "--name", "Warm Studio", "--board", "warm studio", "--colour", "dominant"], cwd=self.cwd, env=env)
        self.assertIn('READ 14 pins from the board "Warm Studio" through the API', out)
        self.assertIn("PIN WORDS (shown here only, not saved)", out)
        self.assertIn("VERDICT THIN", out)  # one listed colour per pin is thin evidence, and the tool says so
        self.assertEqual(code, 1, out)
        self.assertNotIn(TOKEN, out)
        folder = os.path.join(self.cwd, "design", "style-guide", "warm-studio")
        self.assertEqual(sorted(os.listdir(folder)), ["inspiration.json", "palette.json", "style-guide.md", "tokens.proposed.json"])
        everything = ""
        for name in os.listdir(folder):
            with open(os.path.join(folder, name)) as handle:
                everything += handle.read()
        for forbidden in ("9000", "pinimg", "Warm studio shelf", "example.com", "clay pots", TOKEN, "tester"):
            self.assertNotIn(forbidden, everything, forbidden)
        self.assertEqual([name for name in os.listdir(self.cwd) if name != "design"], [])

    def test_a_dry_run_writes_nothing(self):
        saved = self.saved(pictures=False)
        code, out = helpers.run(["collect", "--name", "clay", "--behance", saved, "--dry-run"], cwd=self.cwd)
        self.assertIn("DRY RUN nothing was written", out)
        self.assertFalse(os.path.exists(os.path.join(self.cwd, "design")))

    def test_too_few_references_exit_2_and_write_nothing(self):
        saved = self.saved(count=3, pictures=False)
        code, out = helpers.run(["collect", "--name", "clay", "--behance", saved], cwd=self.cwd)
        self.assertEqual(code, 2, out)
        self.assertIn("VERDICT TOO FEW", out)
        self.assertFalse(os.path.exists(os.path.join(self.cwd, "design")))
        code, out = helpers.run(["collect", "--name", "x"], cwd=self.cwd)
        self.assertEqual(code, 2)
        self.assertIn("Nothing to read", out)

    def test_saved_pages_are_described_one_by_one(self):
        saved = self.saved(count=1)
        with open(os.path.join(saved, "shell.html"), "w") as handle:
            handle.write(samples.behance_page("shell"))
        with open(os.path.join(saved, "thin.html"), "w") as handle:
            handle.write(samples.behance_page("meta"))
        code, out = helpers.run(["behance", os.path.join(saved, "Project 1.html")], cwd=self.cwd)
        self.assertEqual(code, 0, out)
        self.assertIn("tags:   branding, packaging, terracotta", out)
        self.assertIn("tools=state (unverified key)", out)
        self.assertEqual(helpers.run(["behance", os.path.join(saved, "thin.html")], cwd=self.cwd)[0], 1)
        code, out = helpers.run(["behance", os.path.join(saved, "shell.html")], cwd=self.cwd)
        self.assertEqual(code, 2)
        self.assertIn("sign-in or check page", out)
        code, out = helpers.run(["behance", os.path.join(saved, "Project 1.html"), "--json"], cwd=self.cwd)
        record = json.loads(out)[0]
        self.assertEqual(record["title"], "Clay Studio Identity 1")
        self.assertFalse(any(key.startswith("_") for key in record))
        self.assertEqual(helpers.run(["behance"], cwd=self.cwd)[0], 2)

    def test_a_token_is_saved_privately_and_never_echoed(self):
        path = os.path.join(self.cwd, "config", "pinterest.json")
        env = {"FE_INSPIRE_TOKEN_FILE": path}
        code, out = helpers.run(["token", "save"], cwd=self.cwd, env=env, stdin=TOKEN + "\n")
        self.assertEqual(code, 0, out)
        self.assertNotIn(TOKEN, out)
        self.assertEqual(stat.S_IMODE(os.stat(path).st_mode), 0o600)
        code, out = helpers.run(["token", "status"], cwd=self.cwd, env=env)
        self.assertEqual(code, 0)
        self.assertNotIn(TOKEN, out)
        code, out = helpers.run(["token", "save"], cwd=self.cwd, env=env, stdin="short\n")
        self.assertEqual(code, 2)

    def test_the_sign_in_link_needs_the_app_id_from_the_environment(self):
        code, out = helpers.run(["token", "url", "--redirect", "http://localhost:8085/"], cwd=self.cwd)
        self.assertEqual(code, 2)
        self.assertIn("PINTEREST_APP_ID", out)
        code, out = helpers.run(["token", "url", "--redirect", "http://localhost:8085/"], cwd=self.cwd, env={"PINTEREST_APP_ID": "12345"})
        self.assertEqual(code, 0)
        self.assertIn("https://www.pinterest.com/oauth/?client_id=12345", out)
        code, out = helpers.run(["token", "exchange", "--code", "abc", "--redirect", "http://localhost:8085/"], cwd=self.cwd, env={"PINTEREST_APP_ID": "12345"})
        self.assertEqual(code, 2)
        self.assertIn("PINTEREST_APP_SECRET", out)

    def test_judge_and_plan_follow_a_collect(self):
        works = [helpers.work("a%d.png" % i) for i in range(12)]
        from inspire_lib import guide
        out = os.path.join(self.cwd, "design", "style-guide", "warm")
        guide.write(guide.build("warm", works), out)
        code, text = helpers.run(["judge", os.path.join("design", "style-guide", "warm")], cwd=self.cwd)
        self.assertEqual(code, 0, text)
        self.assertIn("VERDICT READY", text)
        code, text = helpers.run(["plan", os.path.join("design", "style-guide", "warm"), "--mode", "new"], cwd=self.cwd)
        self.assertEqual(code, 0, text)
        with open(os.path.join(out, "plan.md")) as handle:
            self.assertIn("PLAN new  guide warm", handle.read())
        code, text = helpers.run(["judge", "nowhere"], cwd=self.cwd)
        self.assertEqual(code, 2)

    @unittest.skipUnless(pixels.available(), "Pillow is not installed")
    def test_saved_pages_with_their_pictures_become_a_ready_guide(self):
        saved = self.saved()
        code, out = helpers.run(["collect", "--name", "Clay Look", "--behance", saved], cwd=self.cwd)
        self.assertEqual(code, 0, out)
        self.assertIn("READ 7 Behance projects from 7 saved pages.", out)
        self.assertIn("VERDICT READY", out)
        with open(os.path.join(self.cwd, "design", "style-guide", "clay-look", "inspiration.json")) as handle:
            evidence = json.load(handle)
        self.assertEqual(evidence["colourDepth"], {"pixels": 7, "dominant": 0, "none": 0})
        self.assertEqual(evidence["behance"]["owners"], 4)
        self.assertEqual(evidence["behance"]["read"][0]["colourFrom"], "pixels of 3 saved pictures")

    @unittest.skipUnless(pixels.available(), "Pillow is not installed")
    def test_a_folder_of_saved_images_works_like_fe_pinterest(self):
        folder = os.path.join(self.cwd, "pins")
        os.makedirs(folder)
        for i in range(8):
            with open(os.path.join(folder, "pin-%d.png" % i), "wb") as handle:
                handle.write(samples.png(samples.WARM))
        with open(os.path.join(folder, "broken.png"), "wb") as handle:
            handle.write(b"not a picture")
        code, out = helpers.run(["collect", "--name", "warm", "--folder", folder], cwd=self.cwd)
        self.assertEqual(code, 0, out)
        self.assertIn("READ 8 images", out)
        self.assertIn("could not read broken.png", out)


if __name__ == "__main__":
    unittest.main()
