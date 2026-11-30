import json
import os
import stat
import tempfile
import unittest

import helpers
from inspire_lib import guide, pinterest, samples
from inspire_lib.net import Http


class Reading(unittest.TestCase):
    def test_boards_are_listed_and_filtered_by_privacy(self):
        fake = samples.FakePinterest()
        api = helpers.api(fake)
        self.assertEqual([b["name"] for b in api.boards()], ["Warm Studio", "Dark Tech"])
        self.assertEqual([b["name"] for b in api.boards(privacy="SECRET")], ["Dark Tech"])
        self.assertEqual(fake.calls[-1]["query"]["privacy"], "SECRET")

    def test_pins_are_read_page_by_page_until_the_limit(self):
        fake = samples.FakePinterest(pins=[samples.pin(i) for i in range(23)], page=10)
        api = helpers.api(fake)
        self.assertEqual(len(api.pins("111", limit=60)), 23)
        self.assertEqual([c["query"].get("bookmark") for c in fake.calls], [None, "10", "20"])
        fake.calls.clear()
        self.assertEqual([p["id"] for p in api.pins("111", limit=12)][-1], "900011")
        self.assertEqual(len(fake.calls), 2)
        self.assertEqual(fake.calls[1]["query"]["page_size"], "2")

    def test_page_size_never_passes_the_api_maximum(self):
        fake = samples.FakePinterest()
        helpers.api(fake).pins("111", limit=1000)
        self.assertEqual(fake.calls[0]["query"]["page_size"], "250")

    def test_a_bookmark_that_repeats_ends_the_loop(self):
        class Stuck:
            calls = 0

            def __call__(self, method, url, headers, body, timeout, max_bytes):
                self.calls += 1
                return 200, {}, json.dumps({"items": [samples.pin(self.calls)], "bookmark": "same"}).encode()

        stuck = Stuck()
        api = pinterest.Pinterest(Http(allowed=[pinterest.API_HOST], transport=stuck))
        self.assertEqual(len(api.pins("111", limit=None)), 2)

    def test_a_section_reads_its_own_pins(self):
        fake = samples.FakePinterest()
        api = helpers.api(fake)
        section = api.find_section("111", "kitchen")
        api.pins("111", section_id=section["id"], limit=5)
        self.assertEqual(fake.calls[-1]["path"], "/v5/boards/111/sections/777/pins")
        with self.assertRaises(pinterest.PinterestError) as caught:
            api.find_section("111", "garage")
        self.assertIn('"Kitchen"', caught.exception.message)

    def test_a_board_is_found_by_id_name_or_part_of_a_name(self):
        api = helpers.api(samples.FakePinterest())
        self.assertEqual(api.find_board("222")["name"], "Dark Tech")
        self.assertEqual(api.find_board("  WARM studio ")["id"], "111")
        self.assertEqual(api.find_board("tech")["id"], "222")
        with self.assertRaises(pinterest.PinterestError) as none:
            api.find_board("garden")
        self.assertEqual(none.exception.status, 404)
        self.assertIn('"Warm Studio"', none.exception.message)
        with self.assertRaises(pinterest.PinterestError) as many:
            api.find_board("a")
        self.assertIn("More than one board", many.exception.message)

    def test_an_id_that_is_not_digits_never_reaches_the_address(self):
        fake = samples.FakePinterest()
        with self.assertRaises(pinterest.PinterestError):
            helpers.api(fake).pins("111/../../user_account")
        self.assertEqual(fake.calls, [])

    def test_errors_say_what_to_do(self):
        fake = samples.FakePinterest()
        api = helpers.api(fake)
        for status, word in ((401, "token status"), (403, "boards:read"), (404, "inspire.py boards")):
            fake.fail["/v5/boards"] = [(status, {}, {"code": 1, "message": "nope tok_secret_value_1234567890"})]
            with self.assertRaises(pinterest.PinterestError) as caught:
                api.boards()
            self.assertEqual(caught.exception.status, status)
            self.assertIn(word, caught.exception.hint)
            self.assertNotIn("tok_secret", caught.exception.message)

    def test_a_wrong_token_is_a_401_with_a_hint(self):
        fake = samples.FakePinterest()
        api = pinterest.Pinterest(Http(allowed=[pinterest.API_HOST], token="wrong-token-wrong-token", token_hosts=[pinterest.API_HOST], transport=fake))
        with self.assertRaises(pinterest.PinterestError) as caught:
            api.account()
        self.assertEqual(caught.exception.status, 401)


class Pins(unittest.TestCase):
    def test_the_picture_is_picked_for_every_kind_of_pin(self):
        self.assertEqual(pinterest.pin_image_url(samples.pin(1)), "https://i.pinimg.com/600x/aa/bb/cc/pin1.jpg")
        self.assertEqual(pinterest.pin_image_url(samples.pin(2, "video")), "https://i.pinimg.com/videos/thumbnails/originals/pin2.jpg")
        self.assertEqual(pinterest.pin_image_url(samples.pin(3, "carousel")), "https://i.pinimg.com/600x/aa/bb/cc/pin3.jpg")
        small = samples.pin(4)
        del small["media"]["images"]["600x"]
        self.assertIn("/400x300/", pinterest.pin_image_url(small))
        self.assertIsNone(pinterest.pin_image_url({"media": {"media_type": "image", "images": {}}}))
        self.assertIsNone(pinterest.pin_image_url({"id": "1"}))

    def test_only_the_pinterest_picture_host_counts_as_a_pin_picture(self):
        self.assertTrue(pinterest.is_pin_image("https://i.pinimg.com/600x/a.jpg"))
        for bad in ("http://i.pinimg.com/600x/a.jpg", "https://i.pinimg.com.evil.example/a.jpg", "https://example.com/a.jpg", "", None):
            self.assertFalse(pinterest.is_pin_image(bad))

    def test_keywords_are_words_shared_by_two_pins_or_more(self):
        pins = [samples.pin(1, title="Terracotta kitchen"), samples.pin(2, title="Linen bedroom"), {"title": "lonely word", "description": None, "alt_text": None}]
        words = dict(pinterest.keywords(pins))
        self.assertEqual(words["terracotta"], 2)
        self.assertNotIn("lonely", words)
        self.assertNotIn("and", words)

    def test_pins_become_works_measured_from_their_pictures(self):
        fake = samples.FakePinterest(pins=[samples.pin(1), samples.pin(2, "video"), samples.pin(3, "carousel")])
        api = helpers.api(fake)
        works, summary, private = guide.pinterest_works(api, {"id": "111"}, None, 60, "auto", helpers.fake_decode)
        self.assertEqual([w["depth"] for w in works], ["pixels"] * 3)
        self.assertEqual(summary["media"], {"image": 1, "video": 1, "multiple_images": 1})
        self.assertEqual(len([c for c in fake.calls if c["host"] == "i.pinimg.com"]), 3)
        self.assertEqual(private["pin-01"]["link"], "https://www.pinterest.com/pin/900001/")

    def test_without_an_image_library_the_listed_colour_is_used(self):
        fake = samples.FakePinterest(pins=[samples.pin(i) for i in range(6)])
        works, _, _ = guide.pinterest_works(helpers.api(fake), {"id": "111"}, None, 60, "auto", None)
        self.assertEqual({w["depth"] for w in works}, {"dominant"})
        self.assertEqual([c for c in fake.calls if c["host"] == "i.pinimg.com"], [])

    def test_a_picture_that_cannot_be_read_falls_back_and_says_so(self):
        fake = samples.FakePinterest(pins=[samples.pin(1), samples.pin(2, dominant=None)])
        said = []
        works, summary, _ = guide.pinterest_works(helpers.api(fake), {"id": "111"}, None, 60, "pixels", lambda data: None, said.append)
        self.assertEqual([w["depth"] for w in works], ["dominant", "none"])
        self.assertEqual(summary["noColour"], 1)
        self.assertIn("could not be read", said[0])

    def test_a_picture_on_another_host_is_never_fetched(self):
        odd = samples.pin(1)
        odd["media"]["images"] = {"600x": {"url": "https://tracker.example/a.jpg", "width": 600, "height": 900}}
        fake = samples.FakePinterest(pins=[odd])
        works, _, _ = guide.pinterest_works(helpers.api(fake), {"id": "111"}, None, 60, "auto", helpers.fake_decode)
        self.assertEqual(works[0]["depth"], "dominant")
        self.assertEqual([c["host"] for c in fake.calls], ["api.pinterest.com"])


class Tokens(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.dir.name, "nested", "pinterest.json")

    def tearDown(self):
        self.dir.cleanup()

    def test_the_environment_wins_over_the_file(self):
        pinterest.save_token({"access_token": "from-file-token-0123456789"}, self.path)
        self.assertEqual(pinterest.read_token(self.path, {"PINTEREST_ACCESS_TOKEN": " from-env "})[0], "from-env")
        token, where, _ = pinterest.read_token(self.path, {})
        self.assertEqual((token, where), ("from-file-token-0123456789", self.path))
        self.assertEqual(pinterest.read_token(os.path.join(self.dir.name, "none.json"), {})[0], None)

    def test_the_token_file_is_private_and_records_its_expiry(self):
        pinterest.save_token({"access_token": "a" * 30, "refresh_token": "r" * 30, "expires_in": 2592000, "refresh_token_expires_in": 5184000, "scope": "boards:read"}, self.path, now=1000)
        self.assertEqual(stat.S_IMODE(os.stat(self.path).st_mode), 0o600)
        with open(self.path) as handle:
            record = json.load(handle)
        self.assertEqual((record["expires_at"], record["refresh_expires_at"]), (2593000, 5185000))

    def test_the_sign_in_link_asks_for_read_access_only(self):
        link = pinterest.authorize_url("12345", "http://localhost:8085/")
        self.assertTrue(link.startswith("https://www.pinterest.com/oauth/?"))
        self.assertIn("scope=boards%3Aread%2Cpins%3Aread", link)
        self.assertIn("response_type=code", link)
        self.assertNotIn("write", link)

    def test_a_code_is_exchanged_with_the_app_credentials_in_the_header(self):
        fake = samples.FakePinterest()
        http = Http(allowed=[pinterest.API_HOST], transport=fake)
        body = pinterest.exchange_code(http, "12345", "app-secret-value", "the-code", "http://localhost:8085/")
        call = fake.calls[0]
        self.assertEqual((call["method"], call["path"]), ("POST", "/v5/oauth/token"))
        self.assertTrue(call["auth"].startswith("Basic "))
        self.assertIn(b"grant_type=authorization_code", call["body"])
        self.assertNotIn(b"app-secret-value", call["body"])
        self.assertEqual(http.redact("x %s y" % body["access_token"]), "x *** y")

    def test_a_refresh_sends_the_refresh_token(self):
        fake = samples.FakePinterest()
        body = pinterest.refresh(Http(allowed=[pinterest.API_HOST], transport=fake), "12345", "app-secret-value", "old-refresh")
        self.assertIn(b"grant_type=refresh_token", fake.calls[0]["body"])
        self.assertIn(b"refresh_token=old-refresh", fake.calls[0]["body"])
        self.assertEqual(body["expires_in"], 2592000)


if __name__ == "__main__":
    unittest.main()
