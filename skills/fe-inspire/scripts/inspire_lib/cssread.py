"""Finds the colours and font families a project's own files use. Reads files; changes nothing."""
from __future__ import annotations

import colorsys
import json
import os
import re

from . import colour

STYLE = (".css", ".scss", ".sass", ".less", ".pcss")
MARKUP = (".astro", ".vue", ".svelte", ".html", ".jsx", ".tsx")
SKIP = {"node_modules", "dist", "build", ".git", ".next", ".astro", ".output", ".vercel", "coverage", ".agents", ".cursor", "vendor"}
MAX_FILE = 2 * 1024 * 1024
MAX_FILES = 3000
GENERIC = {"inherit", "initial", "unset", "revert", "serif", "sans-serif", "monospace", "system-ui", "ui-sans-serif", "ui-serif", "ui-monospace", "cursive", "fantasy"}

_HEX = re.compile(r"(?<![\w&])#([0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})(?![0-9a-zA-Z_-])")
_FUNC = re.compile(r"\b(rgba?|hsla?)\(\s*([^()]*)\)", re.I)
_NAMED = re.compile(r":[^;{}]*?(?<![\w-])(white|black)(?![\w-])", re.I)
_FONT = re.compile(r"font-family\s*:\s*([^;{}]+)", re.I)


def _number(text, scale):
    text = text.strip()
    if text.endswith("%"):
        return float(text[:-1]) / 100.0 * scale
    return float(text)


def parse_function(name, body):
    """rgb()/hsl() in the comma form or the space form. Returns (rgb, alpha) or None."""
    parts = [p for p in re.split(r"[\s,/]+", body.strip()) if p]
    if len(parts) < 3:
        return None
    try:
        alpha = _number(parts[3], 1.0) if len(parts) > 3 else 1.0
        if name.lower().startswith("rgb"):
            rgb = [int(round(max(0.0, min(255.0, _number(p, 255.0))))) for p in parts[:3]]
        else:
            hue = float(re.sub(r"(deg|turn|rad)$", "", parts[0]))
            s, l = _number(parts[1], 1.0), _number(parts[2], 1.0)
            if not parts[1].endswith("%"):
                s, l = s / 100.0, l / 100.0
            r, g, b = colorsys.hls_to_rgb((hue % 360) / 360.0, max(0.0, min(1.0, l)), max(0.0, min(1.0, s)))
            rgb = [int(round(v * 255)) for v in (r, g, b)]
    except ValueError:
        return None
    return rgb, alpha


def line_colours(line, named=False):
    """The literal colours on one line: [(rgb, alpha, the text as written)]."""
    out = []
    for hit in _HEX.finditer(line):
        before, after = line[:hit.start()], line[hit.end():]
        declared = ":" in before or "=" in before or before.endswith("[") or "(" in before
        if not declared or re.match(r"\s*\{", after) or re.search(r"(href|id|for|xlink:href)\s*=\s*[\"']?$|url\(\s*[\"']?$", before):
            continue
        digits = hit.group(1)
        if len(digits) in (3, 4):
            digits = "".join(ch * 2 for ch in digits)
        alpha = int(digits[6:8], 16) / 255.0 if len(digits) == 8 else 1.0
        out.append(([int(digits[i:i + 2], 16) for i in (0, 2, 4)], alpha, hit.group(0)))
    for hit in _FUNC.finditer(line):
        got = parse_function(hit.group(1), hit.group(2))
        if got:
            out.append((got[0], got[1], hit.group(0)))
    if named:
        for hit in _NAMED.finditer(line):
            out.append(([255, 255, 255] if hit.group(1).lower() == "white" else [0, 0, 0], 1.0, hit.group(1)))
    return out


def files(paths):
    seen = []
    for root in paths:
        if os.path.isfile(root):
            seen.append(root)
            continue
        for folder, dirs, names in os.walk(root):
            dirs[:] = sorted(d for d in dirs if d not in SKIP and not d.startswith("."))
            for name in sorted(names):
                if name.lower().endswith(STYLE + MARKUP):
                    seen.append(os.path.join(folder, name))
                    if len(seen) >= MAX_FILES:
                        return seen
    return seen


def scan(paths):
    """{'colours': {hex: {'rgb', 'uses', 'where': [file:line]}}, 'fonts': {family: uses}, 'files': n}."""
    colours, fonts, count = {}, {}, 0
    for path in files(paths):
        try:
            if os.path.getsize(path) > MAX_FILE:
                continue
            with open(path, "r", encoding="utf-8", errors="replace") as handle:
                text = handle.read()
        except OSError:
            continue
        count += 1
        named = path.lower().endswith(STYLE)
        for number, line in enumerate(text.split("\n"), 1):
            if len(line) > 4000:
                continue  # minified or generated; not hand-written colour
            for rgb, alpha, _ in line_colours(line, named):
                if alpha < 0.5:
                    continue
                key = colour.to_hex(rgb)
                entry = colours.setdefault(key, {"rgb": rgb, "uses": 0, "where": []})
                entry["uses"] += 1
                if len(entry["where"]) < 5:
                    entry["where"].append("%s:%d" % (path, number))
            for hit in _FONT.finditer(line):
                first = hit.group(1).split(",")[0].strip()
                if first[:1] in ("'", '"'):
                    first = first[1:].split(first[0])[0]
                else:
                    first = re.split(r"[\"'<>!]", first)[0]
                first = first.strip()
                if first and first.lower() not in GENERIC and not first.lower().startswith("var("):
                    fonts[first] = fonts.get(first, 0) + 1
    return {"colours": colours, "fonts": fonts, "files": count}


def token_colours(path):
    """{name: hex} from a W3C design-token file, however deeply the colours are nested."""
    with open(path, "r", encoding="utf-8") as handle:
        data = json.load(handle)
    out = {}

    def walk(node, trail):
        if not isinstance(node, dict):
            return
        value = node.get("$value")
        if isinstance(value, str):
            got = line_colours("x: " + value, True)
            if got and got[0][1] >= 0.5:
                out[".".join(trail)] = colour.to_hex(got[0][0])
            return
        for key, child in node.items():
            if not key.startswith("$"):
                walk(child, trail + [key])

    walk(data.get("color") or data.get("colour") or data, [])
    return out
