"""Pinterest API v5: the signed-in account's boards, sections and pins. Read only.

Written against Pinterest's published OpenAPI description, version 5.32.0
(https://github.com/pinterest/api-description). What it returns is used in memory and not saved:
Pinterest's developer guidelines forbid storing API data (https://policy.pinterest.com/en/developer-guidelines).
"""
from __future__ import annotations

import json
import os
import re
import stat
import time
import urllib.parse

from .net import Http, NetError

API = "https://api.pinterest.com/v5"
API_HOST = "api.pinterest.com"
IMAGE_HOST = "i.pinimg.com"
AUTHORIZE = "https://www.pinterest.com/oauth/"
SCOPES = "boards:read,pins:read"
TOKEN_FILE = os.path.join("~", ".config", "fe-inspire", "pinterest.json")
PAGE_MAX = 250
IMAGE_ORDER = ("600x", "400x300", "150x150", "1200x")

HINTS = {
    401: "Pinterest refused the token. It is missing, older than 30 days, or belongs to another app. Run `inspire.py token status`.",
    403: "The token lacks a permission. It needs boards:read and pins:read (add boards:read_secret and pins:read_secret for secret boards).",
    404: "Not found for this account. The API reads only your own boards and group boards you joined; `inspire.py boards` lists them.",
    429: "Pinterest's rate limit was reached (a trial app gets 1,000 requests a day). Try again later.",
}


class PinterestError(NetError):
    pass


def _fail(http, status, body):
    detail = http.redact(str((body or {}).get("message", "")))[:200]
    raise PinterestError(status, "Pinterest answered %d%s" % (status, ": %s" % detail if detail else ""), HINTS.get(status, ""))


class Pinterest:
    def __init__(self, http, base=API):
        self.http = http
        self.base = base

    def _get(self, path, params=None):
        status, body = self.http.get_json(self.base + path, params)
        if status != 200:
            _fail(self.http, status, body)
        return body

    def _pages(self, path, limit=None, params=None):
        """Follows `bookmark` until the list ends, `limit` items are read, or the bookmark repeats."""
        seen, count, bookmark = set(), 0, None
        while True:
            size = PAGE_MAX if limit is None else max(1, min(PAGE_MAX, limit - count))
            query = dict(params or {}, page_size=size, bookmark=bookmark)
            body = self._get(path, query)
            for item in body.get("items") or []:
                yield item
                count += 1
                if limit is not None and count >= limit:
                    return
            bookmark = body.get("bookmark")
            if not bookmark or bookmark in seen:
                return
            seen.add(bookmark)

    def account(self):
        return self._get("/user_account")

    def boards(self, privacy=None):
        return list(self._pages("/boards", params={"privacy": privacy} if privacy else None))

    def sections(self, board_id):
        return list(self._pages("/boards/%s/sections" % _digits(board_id)))

    def pins(self, board_id, section_id=None, limit=60):
        path = "/boards/%s/pins" % _digits(board_id)
        if section_id:
            path = "/boards/%s/sections/%s/pins" % (_digits(board_id), _digits(section_id))
        return list(self._pages(path, limit=limit))

    def find_board(self, wanted):
        """A board by id, by exact name, or by a part of the name that fits one board only."""
        boards = self.boards()
        text = str(wanted).strip()
        if text.isdigit():
            hit = [b for b in boards if str(b.get("id")) == text]
            if hit:
                return hit[0]
        low = text.lower()
        exact = [b for b in boards if str(b.get("name", "")).strip().lower() == low]
        part = exact or [b for b in boards if low in str(b.get("name", "")).lower()]
        if len(part) == 1:
            return part[0]
        names = ", ".join('"%s"' % b.get("name") for b in (part or boards)[:12])
        if part:
            raise PinterestError(0, 'More than one board matches "%s": %s. Give the full name or the id.' % (text, names))
        raise PinterestError(404, 'No board named "%s". This token can read: %s.' % (text, names or "no boards"), HINTS[404])

    def find_section(self, board_id, wanted):
        sections = self.sections(board_id)
        low = str(wanted).strip().lower()
        hit = [s for s in sections if str(s.get("id")) == low or str(s.get("name", "")).strip().lower() == low]
        if len(hit) == 1:
            return hit[0]
        raise PinterestError(404, 'No section "%s" on that board. Sections: %s.' % (wanted, ", ".join('"%s"' % s.get("name") for s in sections) or "none"))


def _digits(value):
    text = str(value)
    if not text.isdigit():
        raise PinterestError(0, "An id must be digits only, got %r." % text[:40])
    return text


def pin_image_url(pin):
    """The smallest uncropped picture of a pin, whatever kind of pin it is. None when it has none."""
    media = pin.get("media") or {}

    def from_images(images):
        if not isinstance(images, dict):
            return None
        for key in IMAGE_ORDER:
            url = (images.get(key) or {}).get("url")
            if url:
                return url
        for value in images.values():
            if isinstance(value, dict) and value.get("url"):
                return value["url"]
        return None

    kind = media.get("media_type")
    if kind == "image":
        return from_images(media.get("images"))
    if kind == "video":
        return media.get("cover_image_url") or None
    for item in media.get("items") or []:
        url = from_images(item.get("images")) or item.get("cover_image_url")
        if url:
            return url
    return from_images(media.get("images")) or media.get("cover_image_url") or None


def is_pin_image(url):
    parts = urllib.parse.urlsplit(str(url))
    return parts.scheme == "https" and (parts.hostname or "").lower() == IMAGE_HOST


STOP = set("""the and for with from that this your you are our out all new how what into more best ideas idea inspiration inspo design designs
pinterest pin board image photo picture about have has was will can not but just via one two get use using made make over under very these those
their them his her its it's on in of to a an is by at or as be we my me""".split())


def keywords(pins, top=12):
    """Words that at least two pins use in their title, description or alt text. Counts only; the text is not kept."""
    seen = {}
    for pin in pins:
        text = " ".join(str(pin.get(key) or "") for key in ("title", "description", "alt_text")).lower()
        for word in set(re.findall(r"[a-z][a-z'-]{2,}", text)):
            if word not in STOP:
                seen[word] = seen.get(word, 0) + 1
    ranked = sorted(((w, n) for w, n in seen.items() if n >= 2), key=lambda item: (-item[1], item[0]))
    return [[w, n] for w, n in ranked[:top]]


# ---- the token: found in the environment or in a private file, never printed -------------------------------

def token_path(path=None):
    return os.path.expanduser(path or os.environ.get("FE_INSPIRE_TOKEN_FILE") or TOKEN_FILE)


def read_token(path=None, env=None):
    """Returns (token or None, where it came from, record). The environment wins over the file."""
    env = os.environ if env is None else env
    value = (env.get("PINTEREST_ACCESS_TOKEN") or "").strip()
    if value:
        return value, "the PINTEREST_ACCESS_TOKEN environment variable", {}
    file = token_path(path)
    try:
        with open(file, "r", encoding="utf-8") as handle:
            record = json.load(handle)
    except (OSError, ValueError):
        return None, "nowhere", {}
    return (record.get("access_token") or None), file, record


def save_token(body, path=None, now=None):
    """Writes the token answer to a file only this user can read. Returns its path."""
    now = int(time.time() if now is None else now)
    record = {"access_token": body.get("access_token"), "refresh_token": body.get("refresh_token"), "scope": body.get("scope"), "saved_at": now}
    if body.get("expires_in"):
        record["expires_at"] = now + int(body["expires_in"])
    if body.get("refresh_token_expires_at"):
        record["refresh_expires_at"] = int(body["refresh_token_expires_at"])
    elif body.get("refresh_token_expires_in"):
        record["refresh_expires_at"] = now + int(body["refresh_token_expires_in"])
    file = token_path(path)
    os.makedirs(os.path.dirname(file), exist_ok=True)
    handle = os.open(file, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, stat.S_IRUSR | stat.S_IWUSR)
    with os.fdopen(handle, "w", encoding="utf-8") as out:
        json.dump(record, out)
    os.chmod(file, stat.S_IRUSR | stat.S_IWUSR)
    return file


def authorize_url(app_id, redirect_uri, state="fe-inspire"):
    query = {"client_id": app_id, "redirect_uri": redirect_uri, "response_type": "code", "scope": SCOPES, "state": state}
    return AUTHORIZE + "?" + urllib.parse.urlencode(query)


def _token_call(http, app_id, secret, form, base=API):
    status, body = http.post_form(base + "/oauth/token", form, basic=(app_id, secret))
    if status != 200 or not body.get("access_token"):
        _fail(http, status, body)
    http.secrets.extend(v for v in (body.get("access_token"), body.get("refresh_token")) if v)
    return body


def exchange_code(http, app_id, secret, code, redirect_uri, base=API):
    return _token_call(http, app_id, secret, {"grant_type": "authorization_code", "code": code, "redirect_uri": redirect_uri, "continuous_refresh": "true"}, base)


def refresh(http, app_id, secret, refresh_token, base=API):
    return _token_call(http, app_id, secret, {"grant_type": "refresh_token", "refresh_token": refresh_token}, base)


def client(token, **kwargs):
    http = Http(allowed=[API_HOST, IMAGE_HOST], token=token, token_hosts=[API_HOST], **kwargs)
    return Pinterest(http)
