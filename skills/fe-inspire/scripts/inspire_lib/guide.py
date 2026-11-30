"""Gathers references from Pinterest, saved Behance pages and local folders, and writes the style guide files.

One work is one vote: a pin counts once, and a Behance project counts once however many pictures it has.
Written to design/style-guide/<name>/: palette.json and tokens.proposed.json in the shapes fe-pinterest writes,
inspiration.json (the evidence) and style-guide.md. No pin id, title, link, picture address or picture is written.
"""
from __future__ import annotations

import datetime
import json
import os
import re

from . import __version__, behance, colour, pinterest, pixels
from .net import NetError

MAX_REFS = 120
START = "<!-- fe-inspire:measured:start -->"
END = "<!-- fe-inspire:measured:end -->"


def slug(text):
    return re.sub(r"^-|-$", "", re.sub(r"[^a-z0-9]+", "-", str(text).lower())) or "guide"


def today():
    return os.environ.get("FE_SCAN_STAMP") or datetime.date.today().isoformat()


def pinterest_works(api, board, section=None, limit=60, mode="auto", decode=None, say=lambda text: None):
    """Reads one board's pins. Returns (works, summary, private).

    `private` maps each work's label to the pin's title and link. It is shown in the terminal and never written.
    """
    pins = api.pins(board["id"], section_id=(section or {}).get("id"), limit=limit)
    use_pixels = decode is not None and mode in ("auto", "pixels")
    works, private, media, unread, fell_back = [], {}, {}, 0, 0
    for n, pin in enumerate(pins):
        label = "pin-%02d" % (n + 1)
        kind = (pin.get("media") or {}).get("media_type") or "unknown"
        media[kind] = media.get(kind, 0) + 1
        private[label] = {"title": (pin.get("title") or pin.get("alt_text") or "untitled")[:60], "link": "https://www.pinterest.com/pin/%s/" % pin.get("id")}
        colours, depth = [], "none"
        url = pinterest.pin_image_url(pin)
        if use_pixels and url and pinterest.is_pin_image(url):
            try:
                got = decode(api.http.get_bytes(url))
            except NetError as error:
                if error.status == 0 and "requests in one run" in error.message:
                    raise
                got = None
            if got:
                colours, depth = colour.pin_colours(got[0], n), "pixels"
        if not colours:
            rgb = behance.parse_colour(pin.get("dominant_color"))
            if rgb:
                colours, depth = [{"lab": colour.rgb_to_oklab(rgb), "w": 1.0, "pin": n}], "dominant"
                fell_back += 1 if use_pixels else 0
        if not colours:
            unread += 1
        works.append({"source": "pinterest", "label": label, "colours": colours, "depth": depth})
    if fell_back:
        say("NOTE %d pin picture%s could not be read; Pinterest's one dominant colour was used for %s." % (fell_back, "" if fell_back == 1 else "s", "it" if fell_back == 1 else "them"))
    summary = {"pins": len(pins), "media": media, "noColour": unread, "keywords": pinterest.keywords(pins)}
    return works, summary, private


def behance_works(paths, decode_file=None, say=lambda text: None):
    """Parses saved pages. Returns (works, records). A page that is not a project is reported and left out."""
    works, records, seen = [], [], set()
    for path in paths:
        try:
            record = behance.read_file(path)
        except (OSError, ValueError) as error:
            say("SKIPPED %s: %s" % (os.path.basename(path), error))
            continue
        if record["status"] in ("shell", "not-behance"):
            say("SKIPPED %s: %s" % (os.path.basename(path), " ".join(record["notes"])))
            continue
        key = record["id"] or record["url"] or record["title"]
        if key in seen:
            say("SKIPPED %s: the same project was already read." % os.path.basename(path))
            continue
        seen.add(key)
        colours, how = behance.project_colours(path, record, len(works), decode_file)
        record["colourFrom"] = how
        depth = "pixels" if how.startswith("pixels") else "dominant" if colours else "none"
        for note in record["notes"]:
            say("NOTE %s: %s" % (os.path.basename(path), note))
        owner = ", ".join(o["name"] for o in record["owners"] if o.get("name"))
        works.append({"source": "behance", "label": "%s%s" % (record["title"], " by %s" % owner if owner else ""), "colours": colours, "depth": depth, "owner": owner})
        records.append(record)
    return works, records


def folder_works(folder, decode_file, limit=60):
    works, unread = [], []
    for name in pixels.list_images(folder)[:limit]:
        got = decode_file(os.path.join(folder, name)) if decode_file else None
        if not got:
            unread.append(name)
            continue
        works.append({"source": "folder", "label": name, "colours": colour.pin_colours(got[0], len(works)), "depth": "pixels"})
    return works, unread


def _tally(records, key):
    counts = {}
    for record in records:
        for item in dict.fromkeys(i.strip() for i in record.get(key) or [] if i and i.strip()):
            low = item.lower()
            counts.setdefault(low, [item, 0])[1] += 1
    return [[v[0], v[1]] for v in sorted(counts.values(), key=lambda v: (-v[1], v[0].lower()))]


def _sum(records, key):
    total = {}
    for record in records:
        for name, n in (record.get(key) or {}).items():
            total[name] = total.get(name, 0) + n
    return dict(sorted(total.items(), key=lambda item: (-item[1], item[0])))


def _type(records):
    out = {}
    for part in ("families", "sizes", "colours"):
        counts = {}
        for record in records:
            for name, _ in record["type"].get(part) or []:
                counts[name] = counts.get(name, 0) + 1  # projects that use it, not how often
        out[part] = [[k, n] for k, n in sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:8]]
    return out


def build(name, works, records=(), pin_summary=None, date=None):
    """Everything that will be written, as plain data. Writes nothing."""
    date = date or today()
    coloured = [w for w in works if w["colours"]]
    labels, source_of = [], {}
    for i, w in enumerate(coloured):
        label = w["label"] if w["label"] not in source_of else "%s (%d)" % (w["label"], i + 1)
        labels.append(label)
        source_of[label] = w["source"]
    pins = [{"file": labels[i], "colours": [dict(c, pin=i) for c in w["colours"]]} for i, w in enumerate(coloured)]
    result = colour.board_palette(pins, noun="references", whole="set")
    depth = {"pixels": 0, "dominant": 0, "none": 0}
    for w in works:
        depth[w["depth"]] += 1
    sources = {}
    for w in works:
        sources[w["source"]] = sources.get(w["source"], 0) + 1
    odd = {"named": [], "pins": []}
    if result["status"] != 2:
        for label in result["outliers"]:
            odd["pins" if source_of[label] == "pinterest" else "named"].append(label)
        result = dict(result, outliers=odd["named"])  # pins are named in the terminal only
    records = list(records)
    owners = sorted({o["name"] for r in records for o in r["owners"] if o.get("name")})
    evidence = {
        "name": name, "date": date, "by": "fe-inspire %s" % __version__,
        "works": {"total": len(works), "withColour": len(coloured), "bySource": sources},
        "colourDepth": depth,
    }
    if pin_summary is not None:
        evidence["pinterest"] = {"pins": pin_summary["pins"], "media": pin_summary["media"], "kept": "Read live through API v5. No pin id, title, link, picture address or picture is kept; only the colours measured across the whole set."}
    if records:
        evidence["behance"] = {
            "projects": len(records), "owners": len(owners), "fields": _tally(records, "fields")[:12], "tags": _tally(records, "tags")[:30], "tools": _tally(records, "tools")[:12],
            "modules": _sum(records, "modules"), "pictureShapes": _sum(records, "shapes"), "type": _type(records),
            "read": [{"title": r["title"], "owners": [o["name"] for o in r["owners"]], "url": r["url"], "published": r["published"], "status": r["status"], "colourFrom": r["colourFrom"],
                      "pictures": len(r["images"]), "modules": r["modules"], "provenance": r["provenance"], "unusedKeys": r["unused"]} for r in records],
            "kept": "Parsed from pages the user saved. No project text or picture is kept; title, owner and link are kept for credit.",
        }
    out = {"result": result, "evidence": evidence, "odd": odd, "name": name, "date": date}
    if result["status"] != 2:
        palette = dict({"board": name, "date": date}, **result)
        palette["files"] = [label for label in labels if source_of[label] != "pinterest"]
        palette["sources"] = sources
        palette["unread"] = [w["label"] for w in works if not w["colours"] and w["source"] != "pinterest"]
        out["palette"] = palette
        out["tokens"] = colour.proposed_tokens(result, by="fe-inspire")
        out["measured"] = measured(out)
    return out


def _list(pairs, total, top=10):
    return ", ".join("%s (%d of %d)" % (k, n, total) for k, n in pairs[:top]) or "none found"


def measured(built):
    """The part of style-guide.md a script can stand behind. It is replaced on every run."""
    result, evidence, name = built["result"], built["evidence"], built["name"]
    sources = evidence["works"]["bySource"]
    parts = []
    if sources.get("pinterest"):
        parts.append("%d Pinterest pins read through the official API" % sources["pinterest"])
    if sources.get("behance"):
        parts.append("%d Behance projects from saved pages" % sources["behance"])
    if sources.get("folder"):
        parts.append("%d saved images" % sources["folder"])
    mood = result["mood"]
    depth = evidence["colourDepth"]
    lines = [
        START, "", "Measured by fe-inspire on %s. This block is rewritten on every run; write below it, not in it." % built["date"], "",
        "Source: %s. %d of %d have measurable colour (%d from pixels, %d from one listed colour)." % ("; ".join(parts) or "none", evidence["works"]["withColour"], evidence["works"]["total"], depth["pixels"], depth["dominant"]),
        "Set check: %s, agreement %d%%. %s, %s, %s, %s contrast." % (result["verdict"], result["agreement"], result["mode"], mood["saturation"], mood["temperature"], mood["contrast"]),
    ]
    lines += ["Problem: %s" % p for p in result["problems"]] + ["Note: %s" % n for n in result["notes"]]
    lines += ["", "## Colour", "", "| Role | Value | Contrast | From the references | Use |", "|------|-------|----------|---------------------|-----|"]
    for key, role in result["roles"].items():
        against = " on accent" if key == "on-accent" else " on canvas"
        lines.append("| %s | `%s` | %s | %s | %s |" % (key, role["value"], ("%s:1%s" % (colour._num(role["contrast"]), against)) if role.get("contrast") else "", role["from"], role["use"]))
    lines += ["", "Seen across the set: " + ", ".join("`%s` %s in %d of %d" % (s["hex"], s["name"], s["pins"], result["pins"]) for s in result["swatches"]) + "."]
    be = evidence.get("behance")
    if be:
        n = be["projects"]
        lines += ["", "## From the Behance projects", "", "%d projects by %d designer%s." % (n, be["owners"], "" if be["owners"] == 1 else "s"), "",
                  "- Fields: %s" % _list(be["fields"], n), "- Tags: %s" % _list(be["tags"], n, 14), "- Tools: %s" % _list(be["tools"], n),
                  "- Page make-up: %s" % (", ".join("%d %s blocks" % (c, k) for k, c in be["modules"].items()) or "not found"),
                  "- Picture shapes: %s" % (", ".join("%d %s" % (c, k) for k, c in be["pictureShapes"].items()) or "not found"),
                  "- Type set by hand in text blocks: %s" % (_list(be["type"]["families"], n, 6) if be["type"]["families"] else "none found; judge type by eye"),
                  "- Text sizes set by hand: %s" % (_list(be["type"]["sizes"], n, 6) if be["type"]["sizes"] else "none found")]
        lines += ["", "Credit, not assets. These are the designers' own work; nothing of theirs is copied:", ""]
        lines += ["- %s%s%s" % (r["title"], ", %s" % ", ".join(r["owners"]) if r["owners"] else "", ", %s" % r["url"] if r["url"] else "") for r in be["read"]]
    odd = built["odd"]
    if odd["named"] or odd["pins"]:
        n = len(odd["pins"])
        bits = list(odd["named"]) + (["%d Pinterest pin%s (named in the terminal when collected)" % (n, "" if n == 1 else "s")] if n else [])
        lines += ["", "Odd ones, much lighter or darker than the rest: %s." % "; ".join(bits)]
    lines += ["", END]
    return "\n".join(lines)


BY_EYE = """
## In one line

<Three mood words>. Not <three words it is not>.

## Type

| | Family (free or licensed) | Weight | Case | Seen in |
|-|---------------------------|--------|------|---------|
| Headings | | | | <n> of <n> references |
| Body | | | | |

## Shape and space

- Corners: <square, 4px, 12px, pill>. Seen in <n> of <n> references.
- Edges: <hairline borders or soft shadows or none>.
- Density: <airy or dense>; base spacing <n>px.

## Imagery

- Kind: <photo or illustration>. Light: <>. Colour treatment: <>. Subject and crop: <>.
- Real things stay real: <what must be photographed, not generated>.

## Changed by hand

<role, from, to, why, new contrast> or "nothing".

## What the references do not decide

<Layout, navigation, states, motion, copy. Name which skill decides each.>

Approved by: not yet approved
"""


def guide_text(name, block, existing=None):
    """A new guide, or the existing one with only its measured block replaced. None when the file has no markers."""
    if existing is None:
        return "# Style guide: %s\n\n%s\n%s" % (name, block, BY_EYE)
    if START in existing and END in existing and existing.index(START) < existing.index(END):
        return existing[:existing.index(START)] + block + existing[existing.index(END) + len(END):]
    return None


def write(built, out_dir):
    """Writes the four files. Returns the lines to print."""
    os.makedirs(out_dir, exist_ok=True)

    def save(file, value):
        with open(os.path.join(out_dir, file), "w", encoding="utf-8") as handle:
            json.dump(value, handle, indent=2, ensure_ascii=False)
            handle.write("\n")

    save("palette.json", built["palette"])
    save("tokens.proposed.json", built["tokens"])
    save("inspiration.json", built["evidence"])
    path = os.path.join(out_dir, "style-guide.md")
    existing = None
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as handle:
            existing = handle.read()
    text = guide_text(built["name"], built["measured"], existing)
    said = ["WROTE %s: palette.json, tokens.proposed.json, inspiration.json" % out_dir]
    if text is None:
        said.append("KEPT %s as it is: it has no fe-inspire block to replace. Delete it, or paste the block from inspiration.json by hand." % path)
    else:
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
        said.append("%s %s. The measured block is new; everything written by hand is unchanged." % ("UPDATED" if existing else "WROTE", path))
    said.append("No picture was copied and no Pinterest pin was recorded.")
    return said
