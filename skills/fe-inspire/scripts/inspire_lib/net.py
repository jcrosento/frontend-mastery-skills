"""A small HTTPS client with a host allow-list. Standard library only.

It can reach the hosts it is given and nothing else, follows no redirect, sends the token only to the
host it belongs to, waits when the API says to, and never prints a secret.
"""
from __future__ import annotations

import base64
import json
import time
import urllib.error
import urllib.parse
import urllib.request

RETRY_STATUS = (429, 500, 502, 503, 504)
MAX_TRIES = 3


class NetError(Exception):
    """A request that could not be completed. `status` is the HTTP status, or 0 when nothing answered."""

    def __init__(self, status, message, hint=""):
        Exception.__init__(self, message)
        self.status = status
        self.message = message
        self.hint = hint


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def urllib_transport(method, url, headers, body, timeout, max_bytes):
    """Returns (status, lower-cased headers, body bytes). HTTP errors are returned, not raised."""
    opener = urllib.request.build_opener(_NoRedirect)
    request = urllib.request.Request(url, data=body, method=method, headers=headers)
    try:
        with opener.open(request, timeout=timeout) as response:
            data = response.read(max_bytes + 1)
            return response.status, {k.lower(): v for k, v in response.headers.items()}, data
    except urllib.error.HTTPError as error:
        try:
            data = error.read(max_bytes + 1) if error.fp else b""
            return error.code, {k.lower(): v for k, v in (error.headers.items() if error.headers else [])}, data
        finally:
            error.close()


class Http:
    def __init__(self, allowed, token=None, token_hosts=(), transport=None, sleep=time.sleep, timeout=20, budget=150, max_wait=30, loopback=False):
        self.allowed = set(allowed)
        self.token = token
        self.token_hosts = set(token_hosts)
        self.transport = transport or urllib_transport
        self.sleep = sleep
        self.timeout = timeout
        self.budget = budget
        self.max_wait = max_wait
        self.loopback = loopback
        self.calls = 0
        self.secrets = [s for s in [token] if s]

    def redact(self, text):
        out = str(text)
        for secret in self.secrets:
            out = out.replace(secret, "***")
        return out

    def _check(self, url):
        parts = urllib.parse.urlsplit(url)
        host = (parts.hostname or "").lower()
        local = self.loopback and host == "127.0.0.1" and parts.scheme == "http"
        if parts.scheme != "https" and not local:
            raise NetError(0, "Refused %s: only https addresses are opened." % self.redact(url))
        if parts.username or parts.password:
            raise NetError(0, "Refused an address with a user name in it.")
        if host not in self.allowed and not local:
            raise NetError(0, "Refused host %s: this tool opens only %s." % (host or "(none)", ", ".join(sorted(self.allowed))))
        return host

    def request(self, method, url, params=None, form=None, basic=None, max_bytes=2_000_000):
        if params:
            clean = [(k, v) for k, v in params.items() if v is not None]
            url = url + ("&" if "?" in url else "?") + urllib.parse.urlencode(clean)
        host = self._check(url)
        headers = {"Accept": "application/json", "User-Agent": "fe-inspire/0.1 (frontend-mastery-skills)"}
        if self.token and (host in self.token_hosts or (self.loopback and host == "127.0.0.1")):
            headers["Authorization"] = "Bearer %s" % self.token
        if basic:
            headers["Authorization"] = "Basic %s" % base64.b64encode(("%s:%s" % basic).encode()).decode()
            self.secrets.append(basic[1])
        body = None
        if form is not None:
            body = urllib.parse.urlencode(form).encode()
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        tries = MAX_TRIES if method == "GET" else 1
        last = None
        for attempt in range(tries):
            if self.calls >= self.budget:
                raise NetError(0, "Stopped after %d requests in one run, to stay inside Pinterest's daily limit. Read fewer boards at once." % self.calls)
            self.calls += 1
            try:
                status, got, data = self.transport(method, url, headers, body, self.timeout, max_bytes)
            except NetError:
                raise
            except Exception as error:  # no answer: DNS, TLS, timeout
                last = NetError(0, "No answer from %s (%s)." % (host, self.redact(str(error))[:160]))
                if attempt + 1 < tries:
                    self.sleep(1 + attempt)
                    continue
                raise last
            if len(data) > max_bytes:
                raise NetError(status, "The answer from %s is larger than %d bytes and was not read." % (host, max_bytes))
            if status in RETRY_STATUS and attempt + 1 < tries:
                wait = self._wait(got, attempt)
                if wait > self.max_wait:
                    raise NetError(status, "%s asked for a %d second wait (rate limit). Try again later." % (host, wait))
                self.sleep(wait)
                continue
            return status, got, data
        raise last or NetError(0, "No answer from %s." % host)

    @staticmethod
    def _wait(headers, attempt):
        for name in ("retry-after", "x-ratelimit-reset"):
            value = str(headers.get(name, "")).strip()
            if value.isdigit():
                return max(1, int(value))
        return 2 ** attempt

    def get_json(self, url, params=None):
        status, _, data = self.request("GET", url, params=params)
        return status, _parse(data)

    def post_form(self, url, form, basic=None):
        status, _, data = self.request("POST", url, form=form, basic=basic)
        return status, _parse(data)

    def get_bytes(self, url, max_bytes=12 * 1024 * 1024):
        status, _, data = self.request("GET", url, max_bytes=max_bytes)
        if status != 200:
            raise NetError(status, "Image not available (%d)." % status)
        return data


def _parse(data):
    try:
        return json.loads(data.decode("utf-8", "replace")) if data else {}
    except ValueError:
        return {"message": data[:200].decode("utf-8", "replace")}
