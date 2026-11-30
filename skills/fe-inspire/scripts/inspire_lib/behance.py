"""Reads a Behance project page the user saved from their own browser. Opens no website.

Adobe's terms forbid automated data gathering on Behance (https://www.adobe.com/legal/terms.html, 6.18) and
its public API takes no new clients, so this module never fetches. It parses a file already on this machine.

Four layers, each tried in turn, and every fact says which layer it came from:
  state   the page's own data block, <script type="application/json" id="beconfig-store_state">
  json-ld <script type="application/ld+json">
  meta    og: tags, <title>, the canonical link
  dom     <img> elements and tag links in the saved markup

It keeps derived facts only: counts, names of tags and tools, sizes, colours. Never a project's prose or images.
The state layer follows three public parsers (gallery-dl, Danbooru, pond). Keys they do not confirm
(colours, tools, stats, styles) are read when present and reported as "unverified key" so a wrong guess shows.
"""
from __future__ import annotations

import datetime
import json
import os
import re
from html.parser import HTMLParser

from . import colour

MAX_HTML = 30 * 1024 * 1024
MAX_IMAGES = 24
KNOWN = set("""id name title description url publishedOn published_on conceived_on owners creator fields tags tools colors colours stats
styles modules covers matureAccess mature_access slug canvasWidth canvas_width allModules""".split())
SAVE_HELP = "In your browser: open the project, wait for it to load, scroll to the end, then File > Save Page As > \"Webpage, Complete\"."


class _Page(HTMLParser):
    def __init__(self):
        HTMLParser.__init__(self, convert_charrefs=True)
        self.title = ""
        self.meta = {}
        self.canonical = ""
        self.scripts = []  # (id, type, text)
        self.images = []   # {src, width, height}
        self.tag_links = []
        self._text = None
        self._script = None
        self._link = None

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag == "title":
            self._text = []
        elif tag == "meta":
            key = (a.get("property") or a.get("name") or "").lower()
            if key and key not in self.meta:
                self.meta[key] = a.get("content", "")
        elif tag == "link" and "canonical" in a.get("rel", "").lower():
            self.canonical = self.canonical or a.get("href", "")
        elif tag == "script":
            kind = a.get("type", "").lower()
            if "json" in kind:
                self._script = [a.get("id", ""), kind, []]
        elif tag == "img":
            self.images.append({"src": a.get("src") or a.get("data-src") or "", "width": _int(a.get("width")), "height": _int(a.get("height"))})
        elif tag == "a":
            href = a.get("href", "")
            if "/search/projects" in href and re.search(r"[?&](tags|search)=", href):
                self._link = []

    def handle_endtag(self, tag):
        if tag == "title" and self._text is not None:
            self.title = self.title or " ".join("".join(self._text).split())
            self._text = None
        elif tag == "script" and self._script:
            self.scripts.append((self._script[0], self._script[1], "".join(self._script[2])))
            self._script = None
        elif tag == "a" and self._link is not None:
            text = " ".join("".join(self._link).split())
            if 1 < len(text) <= 40:
                self.tag_links.append(text)
            self._link = None

    def handle_data(self, data):
        if self._script:
            self._script[2].append(data)
        if self._text is not None:
            self._text.append(data)
        if self._link is not None:
            self._link.append(data)


class _Styles(HTMLParser):
    """Inline styles of one text block: which fonts, sizes and colours the designer set. The words are not kept."""

    def __init__(self):
        HTMLParser.__init__(self, convert_charrefs=True)
        self.families, self.sizes, self.colours, self.words = {}, {}, {}, 0

    def handle_starttag(self, tag, attrs):
        style = dict(attrs).get("style") or ""
        for name, value in re.findall(r"([A-Za-z-]+)\s*:\s*([^;]+)", style):
            name, value = name.lower(), value.strip()
            if name == "font-family":
                first = value.split(",")[0].strip(" '\"")
                if first:
                    _bump(self.families, first)
            elif name == "font-size":
                _bump(self.sizes, value.lower())
            elif name == "color":
                rgb = parse_colour(value)
                if rgb:
                    _bump(self.colours, colour.to_hex(rgb))

    def handle_data(self, data):
        self.words += len(data.split())


def _bump(counts, key, by=1):
    counts[key] = counts.get(key, 0) + by


def _int(value):
    try:
        return int(float(str(value).strip().replace("px", "")))
    except (TypeError, ValueError):
        return 0


def _ranked(counts, top=12):
    return [[k, n] for k, n in sorted(counts.items(), key=lambda item: (-item[1], str(item[0])))[:top]]


def parse_colour(value):
    """'#abc', 'abcdef', 'rgb(1, 2, 3)' or {'r','g','b'} -> [r, g, b]. None when it is not a colour."""
    if isinstance(value, dict):
        try:
            rgb = [int(round(float(value[k]))) for k in ("r", "g", "b")]
        except (KeyError, TypeError, ValueError):
            return None
        return rgb if all(0 <= v <= 255 for v in rgb) else None
    text = str(value or "").strip().lower()
    hit = re.match(r"^rgba?\(\s*(\d{1,3})[\s,]+(\d{1,3})[\s,]+(\d{1,3})", text)
    if hit:
        rgb = [int(v) for v in hit.groups()]
        return rgb if all(v <= 255 for v in rgb) else None
    if re.match(r"^#?([0-9a-f]{3}|[0-9a-f]{6})$", text):
        return colour.from_hex(text if text.startswith("#") else "#" + text)
    return None


def _json(text):
    try:
        return json.loads(text)
    except ValueError:
        return None


def _find_project(state):
    """The project record: at state.project.project, or the first object that looks like one."""
    project = ((state or {}).get("project") or {}) if isinstance(state, dict) else {}
    inner = project.get("project") if isinstance(project, dict) else None
    if isinstance(inner, dict) and (inner.get("modules") is not None or inner.get("name")):
        return inner, "state.project.project"

    def walk(node, depth):
        if depth > 6:
            return None
        if isinstance(node, dict):
            if isinstance(node.get("modules"), list) and (node.get("name") or node.get("title")) and (node.get("owners") or node.get("creator")):
                return node
            for value in node.values():
                hit = walk(value, depth + 1)
                if hit:
                    return hit
        elif isinstance(node, list):
            for value in node[:50]:
                hit = walk(value, depth + 1)
                if hit:
                    return hit
        return None

    hit = walk(state, 0)
    return (hit, "state (found by shape)") if hit else (None, "")


def _name(item, keys):
    if isinstance(item, str):
        return item.strip()
    if isinstance(item, dict):
        for key in keys:
            value = item.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
    return ""


def _sizes(node):
    """Every {url, width, height} under an image-sizes object, whatever its nesting."""
    out = []
    if isinstance(node, dict):
        if node.get("url") and (node.get("width") or node.get("height")):
            out.append({"url": str(node["url"]), "width": _int(node.get("width")), "height": _int(node.get("height"))})
        for value in node.values():
            if isinstance(value, (dict, list)):
                out.extend(_sizes(value))
    elif isinstance(node, list):
        for value in node:
            out.extend(_sizes(value))
    return out


def _image(module, names):
    """One picture of a project, in either page shape: its file name and its largest known size."""
    if not isinstance(module, dict):
        return None
    sizes = _sizes(module.get("imageSizes")) or _sizes(module.get("sizes"))
    for value in (module.get("sizes") or {}).values() if isinstance(module.get("sizes"), dict) else []:
        if isinstance(value, str):
            names.add(_base(value))
    src = module.get("src") or module.get("url")
    if not sizes and isinstance(src, str) and src:
        sizes = [{"url": src, "width": _int(module.get("width")), "height": _int(module.get("height"))}]
    if not sizes:
        return None
    for size in sizes:
        names.add(_base(size["url"]))
    best = max(sizes, key=lambda s: s["width"])
    return {"name": _base(best["url"]), "width": best["width"], "height": best["height"]}


def _base(url):
    return os.path.basename(str(url).split("?")[0].split("#")[0])


def _kind(module):
    raw = str(module.get("__typename") or module.get("type") or "").lower().replace("module", "").replace("_", "")
    return {"image": "image", "mediacollection": "grid", "text": "text", "embed": "embed", "video": "video", "audio": "audio"}.get(raw, "other")


def _shape(width, height):
    if not width or not height:
        return None
    ratio = float(width) / height
    return "strip" if ratio < 0.5 else "portrait" if ratio < 0.9 else "square" if ratio <= 1.1 else "landscape" if ratio <= 2.2 else "banner"


def _date(value):
    if isinstance(value, (int, float)) and value > 0:
        try:
            return datetime.datetime.fromtimestamp(int(value), datetime.timezone.utc).strftime("%Y-%m-%d")
        except (OverflowError, OSError, ValueError):
            return ""
    hit = re.match(r"^(\d{4}-\d{2}-\d{2})", str(value or ""))
    return hit.group(1) if hit else ""


def _stat(value):
    if isinstance(value, dict):
        value = value.get("all", value.get("count"))
    return int(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def parse(html, file=""):
    """One saved page -> a record of derived facts. `status` is ok, thin (little was found), shell or not-behance."""
    page = _Page()
    try:
        page.feed(html)
        page.close()
    except Exception:
        pass  # a page cut off mid-tag still gives what was read
    out = {
        "source": "behance", "file": os.path.basename(file), "status": "ok", "id": "", "title": "", "url": "", "owners": [], "published": "",
        "fields": [], "tags": [], "tools": [], "stats": {}, "colours": [], "background": "", "modules": {}, "order": [], "images": [], "shapes": {},
        "type": {"families": [], "sizes": [], "colours": [], "words": 0}, "provenance": {}, "unused": [], "notes": [],
    }
    names = set()

    def put(key, value, layer):
        if value and not out[key]:
            out[key] = value
            out["provenance"][key] = layer

    state = None
    for ident, _, text in page.scripts:
        if ident == "beconfig-store_state":
            state = _json(text)
    project, where = _find_project(state)
    if project:
        put("id", str(project.get("id") or ""), "state")
        put("title", _name(project, ("name", "title")), "state")
        put("url", str(project.get("url") or ""), "state")
        owners = project.get("owners") or ([project["creator"]] if isinstance(project.get("creator"), dict) else [])
        put("owners", [{"name": _name(o, ("displayName", "display_name", "username", "name")), "url": str(o.get("url") or "")} for o in owners if isinstance(o, dict)], "state")
        put("published", _date(project.get("publishedOn") or project.get("published_on") or project.get("conceived_on")), "state")
        put("fields", [n for n in (_name(f, ("label", "name", "title")) for f in project.get("fields") or []) if n], "state")
        put("tags", [n for n in (_name(t, ("title", "name")) for t in project.get("tags") or []) if n], "state")
        put("tools", [n for n in (_name(t, ("title", "name")) for t in project.get("tools") or []) if n], "state (unverified key)")
        stats = {k: _stat(v) for k, v in (project.get("stats") or {}).items() if _stat(v) is not None} if isinstance(project.get("stats"), dict) else {}
        put("stats", stats, "state (unverified key)")
        colours = [colour.to_hex(rgb) for rgb in (parse_colour(c) for c in project.get("colors") or project.get("colours") or []) if rgb]
        put("colours", colours, "state (unverified key)")
        styles = project.get("styles") if isinstance(project.get("styles"), dict) else {}
        back = parse_colour(((styles.get("background") or {}) if isinstance(styles.get("background"), dict) else {}).get("color"))
        put("background", colour.to_hex(back) if back else "", "state (unverified key)")

        families, sizes, tints, words, counts, order, images = {}, {}, {}, 0, {}, [], []
        modules = project.get("modules") or project.get("allModules") or []
        for module in modules if isinstance(modules, list) else []:
            if not isinstance(module, dict):
                continue
            kind = _kind(module)
            _bump(counts, kind)
            order.append(kind)
            if kind == "image":
                picture = _image(module, names)
                if picture:
                    images.append(picture)
            elif kind == "grid":
                parts = module.get("components")
                for part in parts if isinstance(parts, list) else []:
                    picture = _image(part, names)
                    if picture:
                        images.append(picture)
            elif kind == "text":
                reader = _Styles()
                try:
                    reader.feed(str(module.get("text") or module.get("text_plain") or ""))
                except Exception:
                    pass
                for src, dst in ((reader.families, families), (reader.sizes, sizes), (reader.colours, tints)):
                    for key, n in src.items():
                        _bump(dst, key, n)
                words += reader.words
        put("modules", counts, "state")
        put("order", order[:60], "state")
        put("images", images, "state")
        out["type"] = {"families": _ranked(families, 6), "sizes": _ranked(sizes, 6), "colours": _ranked(tints, 6), "words": words}
        if families or sizes or tints:
            out["provenance"]["type"] = "state (inline styles of text blocks)"
        out["unused"] = sorted(k for k in project if k not in KNOWN)
        if where != "state.project.project":
            out["notes"].append("The project data was not where the public parsers expect it; it was found by its shape.")
        if not modules and (project.get("matureAccess") or project.get("mature_access")):
            out["notes"].append("Behance held the content back (mature-content gate). Sign in, open the project, then save it again.")

    for ident, kind, text in page.scripts:
        if "ld+json" not in kind:
            continue
        data = _json(text)
        for item in (data if isinstance(data, list) else [data]) if data else []:
            if not isinstance(item, dict):
                continue
            put("title", _name(item, ("name", "headline")), "json-ld")
            put("url", str(item.get("url") or ""), "json-ld")
            author = item.get("author") or item.get("creator")
            authors = author if isinstance(author, list) else [author] if author else []
            put("owners", [{"name": _name(a, ("name",)), "url": str(a.get("url") or "") if isinstance(a, dict) else ""} for a in authors if _name(a, ("name",))], "json-ld")
            put("published", _date(item.get("datePublished") or item.get("dateCreated")), "json-ld")
            words = item.get("keywords")
            put("tags", [w.strip() for w in (words.split(",") if isinstance(words, str) else words or []) if isinstance(w, str) and w.strip()], "json-ld")

    title = re.sub(r"\s*(::|\||on)\s*Behance\s*$", "", page.meta.get("og:title") or page.title).strip()
    if title.lower() != "behance":
        put("title", title, "meta")
    put("url", page.meta.get("og:url") or page.canonical, "meta")
    words = page.meta.get("keywords", "")
    put("tags", [w.strip() for w in words.split(",") if w.strip()][:30], "meta")
    put("tags", list(dict.fromkeys(page.tag_links))[:30], "dom (tag links)")
    if not out["images"]:
        big = [{"name": _base(i["src"]), "width": i["width"], "height": i["height"]} for i in page.images if i["src"] and i["width"] >= 600]
        put("images", big, "dom (<img> 600px or wider)")
        if big and not out["modules"]:
            put("modules", {"image": len(big)}, "dom (<img> 600px or wider)")
    names.update(i["name"] for i in out["images"])
    hit = re.search(r"/gallery/(\d+)", out["url"])
    if hit and not out["id"]:
        put("id", hit.group(1), "url")

    shapes = {}
    for picture in out["images"]:
        shape = _shape(picture["width"], picture["height"])
        if shape:
            _bump(shapes, shape)
    out["shapes"] = shapes
    out["_names"] = sorted(n for n in names if n)

    behance = state is not None or "behance.net" in (out["url"] + page.canonical + page.meta.get("og:url", "")) or page.meta.get("og:site_name", "").lower() == "behance" or "behance" in page.title.lower()
    if not behance:
        out["status"] = "not-behance"
        out["notes"].append("This file does not look like a Behance page.")
    elif not project and not out["images"] and not out["tags"]:
        out["status"] = "shell"
        out["notes"].append("This is Behance's sign-in or check page, not the project. %s" % SAVE_HELP)
    elif not project:
        out["status"] = "thin"
        out["notes"].append("The page's data block was missing, so only its title, link and picture sizes were read. %s" % SAVE_HELP)
    if out["status"] in ("ok", "thin") and not out["title"]:
        out["title"] = "Untitled project"
    return out


def read_file(path):
    size = os.path.getsize(path)
    if size > MAX_HTML:
        raise ValueError("%s is %d MB. A saved page is far smaller; this is not one." % (os.path.basename(path), size // (1024 * 1024)))
    with open(path, "rb") as handle:
        data = handle.read()
    head = data[:600]
    if head.startswith(b"bplist") or b"multipart/related" in head or head.startswith(b"From: <Saved by") or b"MIME-Version:" in head:
        raise ValueError("this is a single-file save (.mhtml or .webarchive), which drops the page's data. %s" % SAVE_HELP)
    return parse(data.decode("utf-8", "replace"), path)


def files_folder(path):
    """The folder a browser writes beside a page saved as "Webpage, Complete". None when there is none."""
    stem = os.path.splitext(path)[0]
    for candidate in (stem + "_files", stem + "_Files", stem + ".files", stem + "-Dateien"):
        if os.path.isdir(candidate):
            return candidate
    return None


def project_colours(path, record, index, decode_file, pin_colours=colour.pin_colours):
    """The project's five main colours, pooled from the pictures saved beside the page.

    Returns (colours, how). Files are found by listing the folder, never by a path taken from the page.
    """
    folder = files_folder(path)
    if folder and decode_file:
        wanted = set(record.get("_names") or [])
        listed = sorted(n for n in os.listdir(folder) if n.lower().endswith((".png", ".jpg", ".jpeg", ".webp", ".gif", ".avif")) and os.path.isfile(os.path.join(folder, n)))
        chosen = [n for n in listed if n in wanted]
        strict = bool(chosen)
        pool = []
        for name in (chosen or listed):
            if len(pool) >= MAX_IMAGES:
                break
            got = decode_file(os.path.join(folder, name))
            if not got:
                continue
            rgba, width, height = got
            if not strict and width < 600:
                continue  # icons, avatars and thumbnails of other projects
            pool.append(pin_colours(rgba, index))
        if pool:
            flat = [dict(c, w=c["w"] / len(pool)) for one in pool for c in one]
            groups = colour.merge(colour.cluster(flat, 5))
            total = sum(g["w"] for g in groups) or 1
            return [{"lab": g["lab"], "w": g["w"] / total, "pin": index} for g in groups], "pixels of %d saved picture%s" % (len(pool), "" if len(pool) == 1 else "s")
    listed = [colour.from_hex(h) for h in record.get("colours") or []]
    if listed:
        return [{"lab": colour.rgb_to_oklab(rgb), "w": 1.0 / len(listed), "pin": index} for rgb in listed], "colours listed on the page"
    return [], "none"


def public(record):
    return {k: v for k, v in record.items() if not k.startswith("_")}
