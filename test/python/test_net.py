import unittest

import helpers
from inspire_lib import samples
from inspire_lib.net import Http, NetError


class Recorder:
    def __init__(self, answers):
        self.answers = list(answers)
        self.calls = []

    def __call__(self, method, url, headers, body, timeout, max_bytes):
        self.calls.append((method, url, dict(headers), body))
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer


def http(answers, **kwargs):
    recorder = Recorder(answers)
    waits = []
    kwargs.setdefault("allowed", ["api.pinterest.com", "i.pinimg.com"])
    kwargs.setdefault("token", "tok_secret_value_1234567890")
    kwargs.setdefault("token_hosts", ["api.pinterest.com"])
    return Http(transport=recorder, sleep=waits.append, **kwargs), recorder, waits


OK = (200, {}, b'{"ok": true}')


class Net(unittest.TestCase):
    def test_only_listed_https_hosts_are_opened(self):
        client, recorder, _ = http([OK])
        for bad in ("http://api.pinterest.com/v5/boards", "https://www.pinterest.com/pin/1/", "https://api.pinterest.com.evil.example/v5", "https://user:pw@api.pinterest.com/v5", "file:///etc/passwd", "https://169.254.169.254/latest", "https://127.0.0.1/v5"):
            with self.assertRaises(NetError, msg=bad):
                client.request("GET", bad)
        self.assertEqual(recorder.calls, [])

    def test_the_token_goes_to_the_api_host_only(self):
        client, recorder, _ = http([OK, OK])
        client.request("GET", "https://api.pinterest.com/v5/boards")
        client.request("GET", "https://i.pinimg.com/600x/a.jpg")
        self.assertEqual(recorder.calls[0][2]["Authorization"], "Bearer tok_secret_value_1234567890")
        self.assertNotIn("Authorization", recorder.calls[1][2])

    def test_loopback_is_for_tests_only(self):
        client, _, _ = http([OK])
        with self.assertRaises(NetError):
            client.request("GET", "http://127.0.0.1:9/v5/boards")
        local, recorder, _ = http([OK], loopback=True)
        local.request("GET", "http://127.0.0.1:9/v5/boards")
        self.assertEqual(len(recorder.calls), 1)

    def test_a_rate_limit_is_waited_out_then_retried(self):
        client, recorder, waits = http([(429, {"retry-after": "3"}, b"{}"), (503, {}, b"{}"), OK])
        status, _, _ = client.request("GET", "https://api.pinterest.com/v5/boards")
        self.assertEqual((status, waits, len(recorder.calls)), (200, [3, 2], 3))

    def test_the_reset_header_is_used_when_there_is_no_retry_after(self):
        client, _, waits = http([(429, {"x-ratelimit-reset": "7"}, b"{}"), OK])
        client.request("GET", "https://api.pinterest.com/v5/boards")
        self.assertEqual(waits, [7])

    def test_a_long_wait_is_refused_not_slept(self):
        client, _, waits = http([(429, {"retry-after": "3600"}, b"{}")])
        with self.assertRaises(NetError) as caught:
            client.request("GET", "https://api.pinterest.com/v5/boards")
        self.assertIn("3600 second wait", caught.exception.message)
        self.assertEqual(waits, [])

    def test_it_gives_up_after_three_tries_and_returns_the_answer(self):
        client, recorder, _ = http([(500, {}, b"{}")] * 3)
        status, _, _ = client.request("GET", "https://api.pinterest.com/v5/boards")
        self.assertEqual((status, len(recorder.calls)), (500, 3))

    def test_a_post_is_sent_once(self):
        client, recorder, _ = http([(500, {}, b"{}")])
        status, _ = client.post_form("https://api.pinterest.com/v5/oauth/token", {"a": "b"}, basic=("id", "app-secret-value"))
        self.assertEqual((status, len(recorder.calls)), (500, 1))
        self.assertTrue(recorder.calls[0][2]["Authorization"].startswith("Basic "))
        self.assertEqual(recorder.calls[0][3], b"a=b")

    def test_a_run_stops_at_its_request_budget(self):
        client, recorder, _ = http([OK] * 5, budget=3)
        for _ in range(3):
            client.request("GET", "https://api.pinterest.com/v5/boards")
        with self.assertRaises(NetError) as caught:
            client.request("GET", "https://api.pinterest.com/v5/boards")
        self.assertIn("3 requests in one run", caught.exception.message)
        self.assertEqual(len(recorder.calls), 3)

    def test_no_answer_is_retried_then_reported_without_the_token(self):
        client, recorder, _ = http([OSError("timed out tok_secret_value_1234567890")] * 3)
        with self.assertRaises(NetError) as caught:
            client.request("GET", "https://api.pinterest.com/v5/boards")
        self.assertEqual(len(recorder.calls), 3)
        self.assertNotIn("tok_secret", caught.exception.message)
        self.assertIn("***", caught.exception.message)

    def test_an_answer_larger_than_the_cap_is_not_used(self):
        client, _, _ = http([(200, {}, b"x" * 50)])
        with self.assertRaises(NetError):
            client.request("GET", "https://i.pinimg.com/600x/a.jpg", max_bytes=10)

    def test_secrets_are_redacted(self):
        client, _, _ = http([(200, {}, b"{}")])
        client.post_form("https://api.pinterest.com/v5/oauth/token", {}, basic=("id", "app-secret-value"))
        self.assertEqual(client.redact("a tok_secret_value_1234567890 b app-secret-value"), "a *** b ***")

    def test_a_redirect_is_returned_not_followed(self):
        fake = samples.FakePinterest()
        with helpers.serve(fake) as base:
            client = Http(allowed=[], token=fake.token, loopback=True, sleep=lambda s: None)
            status, heads, _ = client.request("GET", base.replace("/v5", "/redirect"))
            self.assertEqual(status, 302)
            self.assertIn("location", heads)
            status, body = client.get_json(base + "/user_account")
            self.assertEqual((status, body["username"]), (200, "tester"))


if __name__ == "__main__":
    unittest.main()
