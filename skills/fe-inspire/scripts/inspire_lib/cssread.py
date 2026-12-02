"""Finds the colours and font families a project's own files use. Reads files; changes nothing.

It reads hex, rgb(), hsl(), oklch(), oklab(), the bare triplets design systems keep in custom properties
(`--primary: 222 47% 11%` used as `hsl(var(--primary))`), basic colour names in style files, and Tailwind
palette classes (`bg-blue-600`). Colours inside a dark-theme block are counted apart, because a guide
describes one theme. Colour written in a form it cannot read (color-mix(), relative colours,
lab(), lch(), hwb(), color()) is counted and reported, never ignored in silence.
"""
from __future__ import annotations

import colorsys
import json
import math
import os
import re

from . import colour, tailwind

STYLE = (".css", ".scss", ".sass", ".less", ".pcss", ".styl")
MARKUP = (".astro", ".vue", ".svelte", ".html", ".htm", ".jsx", ".tsx", ".mdx", ".erb", ".php", ".twig", ".hbs", ".ejs", ".liquid", ".njk", ".heex")
SCRIPT = (".ts", ".js", ".mjs", ".cjs", ".mts", ".cts")
NOT_UI = (".min.js", ".min.css", ".d.ts", ".test.ts", ".test.js", ".test.tsx", ".test.jsx", ".spec.ts", ".spec.js", ".spec.tsx", ".spec.jsx", ".stories.ts", ".stories.js", ".stories.tsx", ".stories.jsx", ".stories.mdx")
SKIP = {
    "node_modules", "dist", "build", "out", "target", "coverage", "vendor", "venv", "__pycache__",
    "backup", "backups", "artifacts", "tmp", "temp",
    "design", "docs", "scripts", "tools", "bin",
    "functions", "api", "server", "backend", "apps-script", "supabase", "prisma", "drizzle", "convex", "migrations",  # UI work never edits these
    "test", "tests", "__tests__", "__mocks__", "e2e", "cypress", "fixtures", "playwright-report", "test-results", "storybook-static",
}
SKIPPED_SAID = "dependencies, build output, backups, backend folders, design/, docs/, scripts/ and tests are skipped"
MAX_FILE = 2 * 1024 * 1024
MAX_FILES = 3000
GENERIC = {"inherit", "initial", "unset", "revert", "serif", "sans-serif", "monospace", "system-ui", "ui-sans-serif", "ui-serif", "ui-monospace", "ui-rounded", "cursive", "fantasy", "-apple-system", "blinkmacsystemfont"}
NAMES = {
    "white": [255, 255, 255], "black": [0, 0, 0], "red": [255, 0, 0], "blue": [0, 0, 255], "green": [0, 128, 0], "gray": [128, 128, 128], "grey": [128, 128, 128],
    "silver": [192, 192, 192], "navy": [0, 0, 128], "teal": [0, 128, 128], "orange": [255, 165, 0], "yellow": [255, 255, 0], "purple": [128, 0, 128],
    "maroon": [128, 0, 0], "olive": [128, 128, 0], "lime": [0, 255, 0], "aqua": [0, 255, 255], "fuchsia": [255, 0, 255],
}

_HEX = re.compile(r"(?<![\w&])#([0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})(?![0-9a-zA-Z_-])")
_FUNC = re.compile(r"(?<![\w-])(rgba?|hsla?|oklch|oklab)\(\s*([^()]*)\)", re.I)
_NAMED = re.compile(r":[^;{}]*?(?<![\w./-])(%s)(?![\w(.-])" % "|".join(NAMES), re.I)
_FONT = re.compile(r"(?:font-family|--font-[\w-]+)\s*:\s*([^;{}]+)", re.I)
_JS_FONT = re.compile(r"fontFamily\s*:\s*\[?\s*[\"'`]([^\"'`]+)[\"'`]")
_JS_FONT_GROUP = re.compile(r"fontFamily\s*:\s*\{(.*?)\}", re.S)
_JS_FONT_ENTRY = re.compile(r":\s*\[\s*[\"'`]([^\"'`]+)[\"'`]")
_NEXT_FONT = re.compile(r"import\s*\{([^}]*)\}\s*from\s*[\"']next/font/google[\"']")
_SELECTOR_CALL = re.compile(r"(querySelector(All)?|closest|matches|getElementById|\$|find|locator)\(\s*[\"'`][^\"'`]*$")
_NOT_A_COLOUR = re.compile(r"(href|id|for|xlink:href|data-target|data-bs-target|aria-controls)\s*=\s*[\"']?$|url\(\s*[\"']?$")
_PROPERTY = re.compile(r"(--[\w-]+)\s*:\s*([^;{}]+)")
_WRAPPED = re.compile(r"(?<![\w-])(rgba?|hsla?|oklch|oklab)\(\s*var\(\s*(--[\w-]+)", re.I)
_HSL_TRIPLET = re.compile(r"^-?[\d.]+(deg)?[\s,]+[\d.]+%[\s,]+[\d.]+%(\s*/\s*[\d.]+%?)?$")
_PLAIN_TRIPLET = re.compile(r"^[\d.]+%?[\s,]+[\d.]+%?[\s,]+[\d.]+(deg|%)?(\s*/\s*[\d.]+%?)?$")
_UNREAD = re.compile(r"(?<![\w-])(color-mix|lab|lch|hwb|color)\(", re.I)
_MIX = re.compile(r"(?<![\w-])(?:color-mix\(|(?:rgba?|hsla?|oklch|oklab|lab|lch|hwb|color)\(\s*from(?![\w-]))", re.I)
# Component libraries that bring a default theme of their own. Their colours are not in the project's files.
LIBRARIES = {
    "@mui/material": "MUI", "antd": "Ant Design", "@chakra-ui/react": "Chakra UI", "@mantine/core": "Mantine", "bootstrap": "Bootstrap", "react-bootstrap": "Bootstrap",
    "@radix-ui/themes": "Radix Themes", "daisyui": "daisyUI", "flowbite": "Flowbite", "flowbite-react": "Flowbite", "primereact": "PrimeReact", "primevue": "PrimeVue",
    "@heroui/react": "HeroUI", "@nextui-org/react": "NextUI", "vuetify": "Vuetify", "element-plus": "Element Plus", "@shopify/polaris": "Polaris", "bulma": "Bulma",
    "@fluentui/react-components": "Fluent UI", "@carbon/react": "Carbon", "semantic-ui-react": "Semantic UI", "@ionic/react": "Ionic", "@ionic/vue": "Ionic", "quasar": "Quasar",
}
_DARK = re.compile(r"(?<![\w-])\.dark(?![\w-])|\.theme-dark|\[data-(theme|mode|bs-theme|color-scheme|color-mode)\s*[~|^$*]?=\s*[\"']?dark|prefers-color-scheme\s*:\s*dark|\.dark-mode|\.dark-theme", re.I)


def _number(text, scale):
    text = text.strip()
    if text.lower() == "none":
        return 0.0
    if text.endswith("%"):
        return float(text[:-1]) / 100.0 * scale
    return float(text)


def _angle(text):
    text = text.strip().lower()
    if text == "none":
        return 0.0
    for unit, turn in (("deg", 360.0), ("grad", 400.0), ("rad", 2 * math.pi), ("turn", 1.0)):
        if text.endswith(unit):
            return float(text[:-len(unit)]) / turn * 360.0
    return float(text)


def parse_function(name, body):
    """rgb()/hsl()/oklch()/oklab() in the comma form or the space form. Returns (rgb, alpha) or None."""
    parts = [p for p in re.split(r"[\s,/]+", body.strip()) if p]
    if len(parts) < 3 or len(parts) > 4:
        return None
    name = name.lower()
    try:
        alpha = _number(parts[3], 1.0) if len(parts) > 3 else 1.0
        if name.startswith("rgb"):
            rgb = [int(round(max(0.0, min(255.0, _number(p, 255.0))))) for p in parts[:3]]
        elif name.startswith("hsl"):
            hue = _angle(parts[0])
            s, l = _number(parts[1], 1.0), _number(parts[2], 1.0)
            if not parts[1].endswith("%"):
                s, l = s / 100.0, l / 100.0
            r, g, b = colorsys.hls_to_rgb((hue % 360) / 360.0, max(0.0, min(1.0, l)), max(0.0, min(1.0, s)))
            rgb = [int(round(v * 255)) for v in (r, g, b)]
        else:
            light = max(0.0, min(1.0, _number(parts[0], 1.0)))
            if name == "oklch":
                c, h = max(0.0, _number(parts[1], 0.4)), math.radians(_angle(parts[2]))
                lab = [light, c * math.cos(h), c * math.sin(h)]
            else:
                lab = [light, _number(parts[1], 0.4), _number(parts[2], 0.4)]
            rgb = colour.oklab_to_rgb(lab)  # outside sRGB it is clipped, as a browser on an sRGB screen shows it
    except (ValueError, OverflowError):
        return None
    return rgb, alpha


def without_mixes(line):
    """The line with color-mix(...) and relative colours (`oklch(from ...)`) cut out, and what was cut.

    What is inside them is an ingredient, not the colour the screen shows.
    """
    cut = []
    while True:
        hit = _MIX.search(line)
        if not hit:
            return line, cut
        depth, end = 0, len(line)
        for at in range(hit.start(), len(line)):
            if line[at] == "(":
                depth += 1
            elif line[at] == ")":
                depth -= 1
                if depth == 0:
                    end = at + 1
                    break
        cut.append("color-mix()" if hit.group(0).lower().startswith("color-mix") else "relative colours")
        line = line[:hit.start()] + " " + line[end:]


def package(folder, cache):
    """The dependencies of the nearest package.json at or above a folder. {} when there is none."""
    folder = os.path.abspath(folder)
    trail = []
    found = None
    for _ in range(12):
        if folder in cache:
            found = cache[folder]
            break
        trail.append(folder)
        try:
            with open(os.path.join(folder, "package.json"), "r", encoding="utf-8") as handle:
                pkg = json.load(handle)
            found = dict(pkg.get("dependencies") or {})
            found.update(pkg.get("devDependencies") or {})
            break
        except (OSError, ValueError, AttributeError, TypeError):
            pass
        if os.path.exists(os.path.join(folder, ".git")):
            break  # the project ends here; a package.json above it belongs to something else
        parent = os.path.dirname(folder)
        if parent == folder:
            break
        folder = parent
    found = found or {}
    for seen in trail:
        cache[seen] = found
    return found


def line_colours(line, named=False, wrapped=None, classes=None):
    """The literal colours on one line: [(rgb, alpha, the text as written)].

    `wrapped` maps a custom property to the function it is used inside ({'--primary': 'hsl'}), so a bare
    triplet can be read. `classes` is a Tailwind palette table; without it palette classes are not read.
    """
    out = []
    line = without_mixes(line)[0]
    for hit in _HEX.finditer(line):
        before, after = line[:hit.start()], line[hit.end():]
        declared = ":" in before or "=" in before or before.endswith("[") or "(" in before
        if not declared or re.match(r"\s*\{", after) or _NOT_A_COLOUR.search(before) or _SELECTOR_CALL.search(before):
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
    for hit in _PROPERTY.finditer(line):
        value = hit.group(2).strip()
        how = None
        if _HSL_TRIPLET.match(value):
            how = (wrapped or {}).get(hit.group(1)) or "hsl"
        elif wrapped and hit.group(1) in wrapped and _PLAIN_TRIPLET.match(value):
            how = wrapped[hit.group(1)]
        got = parse_function(how, value) if how else None
        if got:
            out.append((got[0], got[1], "%s: %s" % (hit.group(1), value)))
    if named:
        for hit in _NAMED.finditer(line):
            out.append((list(NAMES[hit.group(1).lower()]), 1.0, hit.group(1)))
    if classes:
        out.extend((rgb, alpha, text) for rgb, alpha, text, dark in tailwind.classes(line, classes) if not dark)
    return out


def files(paths):
    seen = []
    for root in paths:
        if os.path.isfile(root):
            seen.append(root)
            continue
        for folder, dirs, names in os.walk(root):
            dirs[:] = sorted(d for d in dirs if d.lower() not in SKIP and not d.startswith("."))
            for name in sorted(names):
                low = name.lower()
                if low.endswith(STYLE + MARKUP + SCRIPT) and not low.endswith(NOT_UI):
                    seen.append(os.path.join(folder, name))
                    if len(seen) >= MAX_FILES:
                        return seen
    return seen


def _read(path):
    try:
        if os.path.getsize(path) > MAX_FILE:
            return None
        with open(path, "r", encoding="utf-8", errors="replace") as handle:
            return handle.read()
    except OSError:
        return None


def _family(value):
    """The first family of a font list, or None when it is a keyword or a reference to another variable."""
    first = value.split(",")[0].strip()
    if first[:1] in ("'", '"', "`"):
        first = first[1:].split(first[0])[0]
    else:
        first = re.split(r"[\"'`<>!]", first)[0]
    first = first.strip()
    if not first or first.lower() in GENERIC or first.lower().startswith(("var(", "theme(", "$", "@")) or not re.search(r"[A-Za-z]", first) or re.search(r"[(){}=]", first):
        return None
    return first


def _fonts(path, text, fonts):
    def add(name):
        if name:
            fonts[name] = fonts.get(name, 0) + 1

    for line in text.split("\n"):
        if len(line) <= 4000:
            for hit in _FONT.finditer(line):
                add(_family(hit.group(1)))
    if path.lower().endswith(SCRIPT + (".jsx", ".tsx", ".astro", ".vue", ".svelte")):
        for hit in _JS_FONT.finditer(text):
            add(_family(hit.group(1)))
        for group in _JS_FONT_GROUP.finditer(text):
            for hit in _JS_FONT_ENTRY.finditer(group.group(1)):
                add(_family(hit.group(1)))
        for hit in _NEXT_FONT.finditer(text):
            for name in hit.group(1).split(","):
                name = name.split(" as ")[0].strip()
                if name:
                    add(name.replace("_", " "))


def scan(paths):
    """What the code uses today.

    {'colours': {hex: {'rgb', 'uses', 'where': [file:line]}}, 'fonts': {family: uses}, 'files': n,
     'dark': n colour uses inside dark-theme blocks, 'unread': {form: n}, 'classes': n Tailwind palette
     classes read, 'tailwind': the versions whose palette was used, 'libraries': component libraries found, 'long': n lines too long to be hand-written, 'capped': True when
     the file limit stopped the walk}
    """
    listed = files(paths)
    texts = []
    wrapped = {}
    for path in listed:
        text = _read(path)
        if text is None:
            continue
        texts.append((path, text))
        for hit in _WRAPPED.finditer(text):
            wrapped.setdefault(hit.group(2), hit.group(1).lower())
    hint = tailwind.from_texts(text for _, text in texts)
    cache = {}
    colours, fonts = {}, {}
    result = {"colours": colours, "fonts": fonts, "files": len(texts), "dark": 0, "unread": {}, "classes": 0, "tailwind": [], "libraries": [], "long": 0, "capped": len(listed) >= MAX_FILES}
    for path, text in texts:
        path = os.path.normpath(path)
        deps = package(os.path.dirname(path) or ".", cache)
        version = tailwind.from_deps(deps) or hint
        table = tailwind.table(version)
        for name, said in LIBRARIES.items():
            if name in deps and said not in result["libraries"]:
                result["libraries"].append(said)
        low = path.lower()
        named, script = low.endswith(STYLE), low.endswith(SCRIPT)
        depth, dark_from, pending = 0, None, False
        for number, line in enumerate(text.split("\n"), 1):
            if len(line) > 4000:
                result["long"] += 1
                continue  # minified or generated; not hand-written colour
            opens = "{" in line
            if dark_from is None and ((_DARK.search(line) and (opens or ";" not in line)) or (pending and opens)):
                if opens:
                    dark_from, pending = depth, False
                else:
                    pending = True
            in_dark = dark_from is not None
            depth += line.count("{") - line.count("}")
            if in_dark and depth <= dark_from:
                dark_from = None
            found = line_colours(line, named, wrapped, None)
            used = tailwind.classes(line, table)
            if used:
                result["classes"] += len(used)
                if version not in result["tailwind"]:
                    result["tailwind"] = sorted(result["tailwind"] + [version])
            if in_dark:
                result["dark"] += len(found) + len(used)
                continue
            rest, mixes = without_mixes(line)
            for form in mixes:
                result["unread"][form] = result["unread"].get(form, 0) + 1
            if not script:
                for hit in _UNREAD.finditer(rest):
                    if ":" in rest[:hit.start()]:
                        form = hit.group(1).lower() + "()"
                        result["unread"][form] = result["unread"].get(form, 0) + 1
            for rgb, alpha, _, dark in [(r, a, t, False) for r, a, t in found] + used:
                if dark:
                    result["dark"] += 1
                    continue
                if alpha < 0.5:
                    continue
                key = colour.to_hex(rgb)
                entry = colours.setdefault(key, {"rgb": rgb, "uses": 0, "where": []})
                entry["uses"] += 1
                if len(entry["where"]) < 5:
                    entry["where"].append("%s:%d" % (path, number))
        _fonts(path, text, fonts)
    return result


def notes(found, roots):
    """The lines that say what the reading could not see. Printed by judge and by plan."""
    out = []
    if found.get("classes"):
        out.append("NOTE %d Tailwind palette classes (bg-blue-600 and the like) were read with the default palette of Tailwind %s. A project that redefines those names is not read right." % (found["classes"], " and ".join(str(v) for v in found["tailwind"])))
    if found.get("dark"):
        out.append("NOTE %d colours inside dark-theme blocks or dark: classes were not judged. The guide describes one theme." % found["dark"])
    if found.get("unread"):
        out.append("NOTE Not read: %s. These forms mix or convert colour in the browser; check them by eye." % ", ".join("%s %d" % (form, n) for form, n in sorted(found["unread"].items())))
    if found.get("libraries"):
        out.append("NOTE This project uses %s. Colour that comes from the library's own default theme is not in these files and was not judged; check the screens by eye." % ", ".join(found["libraries"]))
    if found.get("long"):
        out.append("NOTE %d lines longer than 4000 characters were skipped as minified or generated code." % found["long"])
    if found.get("capped"):
        out.append("NOTE Stopped after %d files. Pass the folders that hold the screens with --css to read all of them." % MAX_FILES)
    return out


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
