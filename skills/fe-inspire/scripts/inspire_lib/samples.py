"""Made-up Pinterest answers and Behance pages, for the selftest and the unit tests. No real account or project.

The Pinterest shapes follow the published OpenAPI description 5.32.0. The Behance shapes follow what three
public parsers read; they are a stand-in until a real saved page has been checked against this reader.
"""
from __future__ import annotations

import json
import struct
import urllib.parse
import zlib

API = "https://api.pinterest.com/v5"


def png(bands, width=40, height=40):
    """A PNG of horizontal colour bands: [([r, g, b], share)]. Built by hand so tests need no image library to make one."""
    rows, at = [], 0
    for rgb, share in bands:
        count = int(round(share * height))
        rows += [bytes([0]) + bytes(rgb) * width] * count
        at += count
    rows += [rows[-1]] * (height - len(rows))
    raw = b"".join(rows[:height])

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")


def pin(n, kind="image", dominant="#c4623b", title=None):
    images = {key: {"url": "https://i.pinimg.com/%s/aa/bb/cc/pin%d.jpg" % (key, n), "width": w, "height": h} for key, w, h in (("150x150", 150, 150), ("400x300", 400, 300), ("600x", 600, 900), ("1200x", 1200, 1800))}
    if kind == "image":
        media = {"media_type": "image", "images": images}
    elif kind == "video":
        media = {"media_type": "video", "cover_image_url": "https://i.pinimg.com/videos/thumbnails/originals/pin%d.jpg" % n, "duration": 12, "width": 720, "height": 1280}
    else:
        media = {"media_type": "multiple_images", "items": [{"item_type": "image", "images": images}, {"item_type": "image", "images": images}]}
    return {"id": str(900000 + n), "created_at": "2026-01-02T03:04:05", "link": "https://example.com/%d" % n, "title": title or "Warm studio shelf %d" % n,
            "description": "terracotta and linen in a calm studio", "alt_text": "a shelf with clay pots", "dominant_color": dominant, "board_id": "111", "board_section_id": None,
            "board_owner": {"username": "tester"}, "creative_type": "REGULAR", "media": media, "parent_pin_id": None, "is_standard": True}


def boards():
    return [{"id": "111", "name": "Warm Studio", "description": "", "pin_count": 14, "privacy": "PUBLIC", "owner": {"username": "tester"}},
            {"id": "222", "name": "Dark Tech", "description": "", "pin_count": 9, "privacy": "SECRET", "owner": {"username": "tester"}}]


WARM = [([238, 230, 216], 0.6), ([196, 98, 59], 0.2), ([46, 32, 24], 0.15), ([138, 154, 123], 0.05)]
DARK = [([12, 10, 30], 0.8), ([0, 255, 200], 0.2)]


class FakePinterest:
    """A transport that answers like the API: bookmarks, errors, rate limits. Records every call it gets."""

    def __init__(self, pins=None, page=5, token="tok_secret_value_1234567890"):
        self.pins = pins if pins is not None else [pin(i) for i in range(14)]
        self.page = page
        self.token = token
        self.calls = []
        self.fail = {}      # path -> [(status, headers, body)], served once each, in order
        self.images = {}    # url -> bytes; other pin pictures get the warm picture

    def __call__(self, method, url, headers, body, timeout, max_bytes):
        parts = urllib.parse.urlsplit(url)
        query = dict(urllib.parse.parse_qsl(parts.query))
        self.calls.append({"method": method, "host": parts.hostname, "path": parts.path, "query": query, "auth": headers.get("Authorization"), "body": body})
        queue = self.fail.get(parts.path)
        if queue:
            status, heads, data = queue.pop(0)
            return status, heads, json.dumps(data).encode()
        if parts.hostname == "i.pinimg.com":
            return 200, {"content-type": "image/png"}, self.images.get(url) or png(WARM)
        if headers.get("Authorization") != "Bearer %s" % self.token and not parts.path.endswith("/oauth/token"):
            return 401, {}, json.dumps({"code": 2, "message": "Authentication failed."}).encode()
        path = parts.path.replace("/v5", "", 1)

        def listing(items):
            start = int(query.get("bookmark") or 0)
            size = int(query.get("page_size") or 25)
            size = min(size, self.page)
            chunk = items[start:start + size]
            nxt = str(start + size) if start + size < len(items) else None
            return 200, {"x-ratelimit-remaining": "99"}, json.dumps({"items": chunk, "bookmark": nxt}).encode()

        if path == "/user_account":
            return 200, {}, json.dumps({"username": "tester", "account_type": "BUSINESS"}).encode()
        if path == "/boards":
            wanted = query.get("privacy")
            return listing([b for b in boards() if not wanted or b["privacy"] == wanted])
        if path == "/boards/111/sections":
            return listing([{"id": "777", "name": "Kitchen"}])
        if path in ("/boards/111/pins", "/boards/111/sections/777/pins"):
            return listing(self.pins)
        if path == "/boards/222/pins":
            return listing([pin(i, dominant="#101020") for i in range(9)])
        if path == "/oauth/token" and method == "POST":
            form = dict(urllib.parse.parse_qsl((body or b"").decode()))
            if not (headers.get("Authorization") or "").startswith("Basic "):
                return 401, {}, json.dumps({"code": 2, "message": "Authentication failed."}).encode()
            return 200, {}, json.dumps({"access_token": "pina_new_access_token_abcdefghij", "refresh_token": "pinr_new_refresh_token_abcdefghij", "token_type": "bearer", "expires_in": 2592000,
                                        "refresh_token_expires_in": 5184000, "scope": "boards:read pins:read", "response_type": form.get("grant_type")}).encode()
        return 404, {}, json.dumps({"code": 40, "message": "Board not found."}).encode()


def behance_project(n=1, owner="Ana Reyes", new=True, tags=("branding", "packaging", "terracotta"), images=3):
    """The project record as it sits in the page's data block, in the current shape or the older one."""
    def sizes(i):
        base = "https://mir-s3-cdn-cf.behance.net/project_modules"
        name = "p%dimg%d.png" % (n, i)
        return [{"url": "%s/disp/%s" % (base, name), "width": 600, "height": 400, "type": "disp"}, {"url": "%s/max_1200/%s" % (base, name), "width": 1200, "height": 800, "type": "max_1200"},
                {"url": "%s/fs/%s" % (base, name), "width": 1920, "height": 1280, "type": "fs"}]

    text = '<div style="font-family: \'Playfair Display\', serif; font-size: 48px; color: #2e2018">A calm brand for a clay studio.</div><p style="font-family:Inter;font-size:18px;color:rgb(46, 32, 24)">Made over six weeks with the founders.</p>'
    if new:
        modules = [{"__typename": "ImageModule", "id": i, "imageSizes": {"allAvailable": sizes(i)}} for i in range(images)]
        modules.insert(1, {"__typename": "TextModule", "id": 50, "text": text})
        modules.append({"__typename": "MediaCollectionModule", "id": 60, "components": [{"imageSizes": {"allAvailable": sizes(8)}}, {"imageSizes": {"allAvailable": sizes(9)}}]})
        modules.append({"__typename": "EmbedModule", "id": 70, "originalEmbed": "<iframe src=\"https://player.example/1\"></iframe>"})
        return {"id": 1000 + n, "name": "Clay Studio Identity %d" % n, "description": "A brand for a small studio.", "url": "https://www.behance.net/gallery/%d/Clay-Studio-Identity" % (1000 + n),
                "publishedOn": 1767225600, "owners": [{"displayName": owner, "url": "https://www.behance.net/%s" % owner.lower().replace(" ", "")}], "creator": {"displayName": owner, "url": "https://www.behance.net/x"},
                "fields": [{"label": "Branding"}, {"label": "Graphic Design"}], "tags": [{"title": t} for t in tags], "tools": [{"title": "Adobe Illustrator"}, {"title": "Figma"}],
                "stats": {"views": {"all": 4200}, "appreciations": {"all": 310}, "comments": {"all": 12}}, "colors": [{"r": 196, "g": 98, "b": 59}, {"r": 238, "g": 230, "b": 216}],
                "styles": {"background": {"color": "FBF7F0"}}, "matureAccess": "ALLOWED", "modules": modules, "premium": 0}
    modules = [{"type": "image", "id": i, "sizes": {"disp": sizes(i)[0]["url"], "original": sizes(i)[2]["url"]}, "src": sizes(i)[1]["url"], "width": 1200, "height": 800} for i in range(images)]
    modules.insert(1, {"type": "text", "id": 50, "text": text})
    modules.append({"type": "media_collection", "id": 60, "components": [{"src": sizes(8)[1]["url"], "width": 1200, "height": 1600}]})
    return {"id": 1000 + n, "name": "Clay Studio Identity %d" % n, "url": "https://www.behance.net/gallery/%d/Clay-Studio-Identity" % (1000 + n), "conceived_on": 1767225600,
            "owners": [{"display_name": owner, "url": "https://www.behance.net/x"}], "fields": ["Branding", "Graphic Design"], "tags": list(tags), "tools": [{"title": "Figma"}],
            "stats": {"views": 4200, "appreciations": 310, "comments": 12}, "colors": [{"r": 196, "g": 98, "b": 59}], "modules": modules}


def behance_page(kind="new", n=1, **over):
    """A whole saved page. kind: new, old, moved (data not where expected), meta (no data block), shell (sign-in page)."""
    if kind == "shell":
        return '<!doctype html><html><head><title>Behance</title><script type="application/json" id="beconfig-store_state">{"config":{"SSO":{}},"gates":[]}</script></head><body></body></html>'
    project = behance_project(n, new=kind != "old", **over)
    title = project["name"]
    head = '<title>%s :: Behance</title><meta property="og:title" content="%s :: Behance"><meta property="og:url" content="%s"><meta property="og:site_name" content="Behance"><link rel="canonical" href="%s">' % (title, title, project["url"], project["url"])
    ld = '<script type="application/ld+json">%s</script>' % json.dumps({"@context": "https://schema.org", "@type": "CreativeWork", "name": title, "author": {"@type": "Person", "name": "Ana Reyes"}, "datePublished": "2026-01-01T00:00:00Z", "keywords": "branding, clay"})
    body = "".join('<img src="./page_files/p%dimg%d.png" width="1200" height="800">' % (n, i) for i in range(3)) + '<a href="https://www.behance.net/search/projects?tags=ceramics">ceramics</a><img src="./page_files/avatar.png" width="50" height="50">'
    if kind == "meta":
        return "<!doctype html><html><head>%s%s</head><body>%s</body></html>" % (head, ld, body)
    state = {"config": {}, "gates": [], "project": {"project": project}} if kind != "moved" else {"config": {}, "page": {"data": {"item": project}}}
    return '<!doctype html><html><head>%s<script type="application/json" id="beconfig-store_state">%s</script></head><body>%s<a href="#top" id="abc">x</a></body></html>' % (head, json.dumps(state), body)
