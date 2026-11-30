"""Colour math and palette rules. A line-for-line port of fe-pinterest/scripts/palette-core.mjs.

No I/O here. test/fe-inspire.test.mjs feeds the same references to both files and fails when they
disagree, so a rule changed in one must be changed in the other.
"""
from __future__ import annotations

import math

MIN_PINS = 6
TEXT_CONTRAST = 4.5
BODY_CONTRAST = 7
NEUTRAL = 0.035
STRONG = 0.045
MIN_AGREEMENT = 0.6
SAME_COLOUR = 0.06


def js_round(x):
    """JavaScript's Math.round: halves go up. Python's round() sends them to the even number."""
    return int(math.floor(x + 0.5))


def _cbrt(x):
    return math.copysign(abs(x) ** (1.0 / 3.0), x)


cbrt = getattr(math, "cbrt", _cbrt)


def _lin(v):
    c = v / 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _unlin(v):
    c = v * 12.92 if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055
    return js_round(min(1, max(0, c)) * 255)


def rgb_to_oklab(rgb):
    R, G, B = _lin(rgb[0]), _lin(rgb[1]), _lin(rgb[2])
    l = cbrt(0.4122214708 * R + 0.5363325363 * G + 0.0514459929 * B)
    m = cbrt(0.2119034982 * R + 0.6806995451 * G + 0.1073969566 * B)
    s = cbrt(0.0883024619 * R + 0.2817188376 * G + 0.6299787005 * B)
    return [
        0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s,
        1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s,
        0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s,
    ]


def oklab_to_rgb(lab):
    L, a, b = lab
    l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s = (L - 0.0894841775 * a - 1.291485548 * b) ** 3
    return [
        _unlin(4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s),
        _unlin(-1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s),
        _unlin(-0.0041960863 * l - 0.7034186147 * m + 1.707614701 * s),
    ]


def to_hex(rgb):
    return "#" + "".join("%02x" % v for v in rgb)


def from_hex(text):
    """'#rrggbb' or '#rgb' (with or without '#') to [r, g, b]. None when it is not a colour."""
    t = str(text).strip().lstrip("#")
    if len(t) in (3, 4):
        t = "".join(ch * 2 for ch in t[:3])
    elif len(t) == 8:
        t = t[:6]
    if len(t) != 6:
        return None
    try:
        return [int(t[i:i + 2], 16) for i in (0, 2, 4)]
    except ValueError:
        return None


def chroma(lab):
    return math.hypot(lab[1], lab[2])


def hue(lab):
    return (math.atan2(lab[2], lab[1]) * 180 / math.pi + 360) % 360


def distance(p, q):
    return math.sqrt((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 + (p[2] - q[2]) ** 2)


def hue_gap(h1, h2):
    d = abs(h1 - h2) % 360
    return 360 - d if d > 180 else d


def luminance(rgb):
    return 0.2126 * _lin(rgb[0]) + 0.7152 * _lin(rgb[1]) + 0.0722 * _lin(rgb[2])


def contrast(rgb1, rgb2):
    hi, lo = sorted([luminance(rgb1), luminance(rgb2)], reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def cluster(points, k, rounds=12):
    """k-means with a fixed start, so the same references always give the same palette."""
    if not points:
        return []
    best = points[0]
    for p in points:
        if p["w"] > best["w"]:
            best = p
    centres = [best["lab"]]
    while len(centres) < min(k, len(points)):
        far, far_d = None, -1.0
        for p in points:
            d = min(distance(p["lab"], c) for c in centres) * math.sqrt(p["w"])
            if d > far_d:
                far_d, far = d, p
        if far_d <= 0:
            break
        centres.append(far["lab"])
    groups = []
    for _ in range(rounds):
        groups = [{"sum": [0.0, 0.0, 0.0], "w": 0.0, "pins": set()} for _ in centres]
        for p in points:
            at, best_d = 0, float("inf")
            for i, c in enumerate(centres):
                d = distance(p["lab"], c)
                if d < best_d:
                    best_d, at = d, i
            g = groups[at]
            w = p["w"]
            g["w"] += w
            g["sum"][0] += p["lab"][0] * w
            g["sum"][1] += p["lab"][1] * w
            g["sum"][2] += p["lab"][2] * w
            if p.get("pin") is not None:
                g["pins"].add(p["pin"])
        for i, g in enumerate(groups):
            if g["w"] > 0:
                centres[i] = [v / g["w"] for v in g["sum"]]
    out = [{"lab": centres[i], "w": g["w"], "pins": g["pins"]} for i, g in enumerate(groups) if g["w"] > 0]
    out.sort(key=lambda g: -g["w"])
    return out


def merge(groups, within=SAME_COLOUR):
    """Clusters closer than the eye can easily tell apart are one colour."""
    out = [{"lab": list(g["lab"]), "w": g["w"], "pins": set(g["pins"])} for g in groups]
    while True:
        pair, best = None, within
        for i in range(len(out)):
            for j in range(i + 1, len(out)):
                d = distance(out[i]["lab"], out[j]["lab"])
                if d < best:
                    best, pair = d, (i, j)
        if not pair:
            break
        i, j = pair
        a, b = out[i], out[j]
        w = a["w"] + b["w"]
        out[i] = {"lab": [(a["lab"][n] * a["w"] + b["lab"][n] * b["w"]) / w for n in range(3)], "w": w, "pins": a["pins"] | b["pins"]}
        del out[j]
    out.sort(key=lambda g: -g["w"])
    return out


def pin_colours(rgba, pin):
    """One image: RGBA values in, its five main colours out. Every image weighs the same, whatever its size."""
    points = []
    for i in range(0, len(rgba) - 3, 4):
        if rgba[i + 3] > 200:
            points.append({"lab": rgb_to_oklab([rgba[i], rgba[i + 1], rgba[i + 2]]), "w": 1})
    total = len(points) or 1
    out = [{"lab": g["lab"], "w": g["w"] / total, "pin": pin} for g in cluster(points, 5)]
    return [c for c in out if c["w"] >= 0.03]


def _shift(lab, L, max_chroma=float("inf")):
    c = chroma(lab)
    scale = max_chroma / c if c > max_chroma else 1
    return [L, lab[1] * scale, lab[2] * scale]


def readable_on(lab, canvas_rgb, ratio=TEXT_CONTRAST):
    """Move a colour's lightness away from the background until text in it can be read there. Hue is kept."""
    darker = luminance(canvas_rgb) > 0.4
    for step in range(101):
        L = lab[0] - step * 0.01 if darker else lab[0] + step * 0.01
        if L < 0.05 or L > 0.98:
            break
        rgb = oklab_to_rgb(_shift(lab, L))
        if contrast(rgb, canvas_rgb) >= ratio:
            return rgb
    return None


_NAMES = [(20, "red"), (50, "orange"), (75, "tan"), (110, "yellow"), (150, "green"), (200, "teal"), (265, "blue"), (310, "purple"), (345, "pink"), (361, "red")]


def describe(lab):
    h, c = hue(lab), chroma(lab)
    if c < NEUTRAL:
        return "off-white" if lab[0] > 0.85 else "near-black" if lab[0] < 0.3 else "grey"
    name = next(n for edge, n in _NAMES if h < edge)
    return "%s%s%s" % ("pale " if lab[0] > 0.8 else "deep " if lab[0] < 0.4 else "", "muted " if c < 0.07 else "", name)


def _num(x):
    """Print a number the way JavaScript does: 12 not 12.0."""
    return str(int(x)) if float(x).is_integer() else repr(float(x))


def board_palette(pins, noun="pins", whole="board"):
    """Per-reference colours in; the set's palette, mood, proposed roles and a verdict out.

    `pins` is [{'file': label, 'colours': [{'lab', 'w', 'pin'}]}]. `noun` and `whole` only change the wording.
    """
    if len(pins) < MIN_PINS:
        return {"status": 2, "verdict": "TOO FEW", "reason": "%d %s. A style needs at least %d; 12 to 30 is better." % (len(pins), noun, MIN_PINS)}
    count = len(pins)
    pool = [dict(c, w=c["w"] / count) for pin in pins for c in pin["colours"]]
    swatches = []
    for g in merge(cluster(pool, 10))[:8]:
        swatches.append({
            "hex": to_hex(oklab_to_rgb(g["lab"])), "name": describe(g["lab"]), "share": js_round(g["w"] * 1000) / 10, "pins": len(g["pins"]),
            "lightness": js_round(g["lab"][0] * 100) / 100, "chroma": js_round(chroma(g["lab"]) * 1000) / 1000, "hue": js_round(hue(g["lab"])),
            "lab": g["lab"], "pinSet": g["pins"],
        })
    mean_l = sum(p["lab"][0] * p["w"] for p in pool)
    mean_c = sum(chroma(p["lab"]) * p["w"] for p in pool)
    warm = sum((p["lab"][1] + p["lab"][2]) * p["w"] for p in pool)
    pin_l = [sum(c["lab"][0] * c["w"] for c in pin["colours"]) / (sum(c["w"] for c in pin["colours"]) or 1) for pin in pins]
    spread = math.sqrt(sum((L - mean_l) ** 2 for L in pin_l) / count)
    mode = "light" if mean_l >= 0.6 else "dark"

    neutrals = [s for s in swatches if s["chroma"] < NEUTRAL]
    colours = [s for s in swatches if s["chroma"] >= NEUTRAL]
    quarter = int(math.ceil(count / 4))
    families = []
    for s in sorted(colours, key=lambda s: -(s["chroma"] * s["share"])):
        home = next((f for f in families if hue_gap(f["hue"], s["hue"]) <= 30), None)
        if home:
            home["members"].append(s)
            home["pinSet"] |= s["pinSet"]
            home["share"] += s["share"]
        else:
            families.append({"hue": s["hue"], "members": [s], "pinSet": set(s["pinSet"]), "share": s["share"]})
    for f in families:
        best = f["members"][0]
        for m in f["members"]:
            if m["chroma"] * math.sqrt(m["share"]) > best["chroma"] * math.sqrt(best["share"]):
                best = m
        f.update({"hex": best["hex"], "name": best["name"], "lab": best["lab"], "chroma": best["chroma"], "hue": best["hue"], "pins": len(f["pinSet"])})
    strong = sorted([f for f in families if f["pins"] >= quarter and f["chroma"] >= STRONG], key=lambda f: -(f["chroma"] * f["pins"]))
    accent_seen = strong[0] if strong else None
    others = sorted([f for f in families if f is not accent_seen and f["pins"] >= quarter and (not accent_seen or hue_gap(f["hue"], accent_seen["hue"]) >= 40)], key=lambda f: -(f["pins"] * f["share"]))
    support_seen = others[0] if others else None
    light = mode == "light"
    sides = sorted([s for s in neutrals if (s["lightness"] >= 0.6 if light else s["lightness"] < 0.45)], key=lambda s: -s["share"])
    side = sides[0] if sides else None
    tint = side["lab"] if side else [mean_l, 0, 0]
    canvas = oklab_to_rgb(_shift(tint, 0.975 if light else 0.17, 0.012))
    surface = oklab_to_rgb(_shift(tint, 0.945 if light else 0.22, 0.014))
    border = oklab_to_rgb(_shift(tint, 0.86 if light else 0.34, 0.016))
    text = oklab_to_rgb(_shift(tint, 0.22 if light else 0.95, 0.02))
    muted = readable_on(_shift(tint, 0.55 if light else 0.72, 0.02), canvas, TEXT_CONTRAST)
    accent = readable_on(accent_seen["lab"], canvas, TEXT_CONTRAST) if accent_seen else text
    on_accent = sorted([[255, 255, 255], text, canvas], key=lambda rgb: -contrast(rgb, accent))[0] if accent else None
    support = oklab_to_rgb(support_seen["lab"]) if support_seen else None

    def role(rgb, source, use, against=None):
        if not rgb:
            return None
        out = {"value": to_hex(rgb), "from": source, "use": use}
        if against:
            out["contrast"] = js_round(contrast(rgb, against) * 100) / 100
        return out

    def seen(s):
        return "%s %s, %s %d of %d %s" % (s["hex"], s["name"], "a hue in" if "members" in s else "in", s["pins"], count, noun)

    roles = {
        "canvas": role(canvas, "tint of %s" % seen(side) if side else "no neutral on the %s; plain" % whole, "page background"),
        "surface": role(surface, "canvas, one step", "cards and sheets"),
        "border": role(border, "canvas, two steps", "dividers; too faint to be the only edge of a field"),
        "text": role(text, "canvas tint at the far end", "body text", canvas),
        "text-muted": role(muted, "text, softened until it still reads", "secondary text", canvas),
        "accent": role(accent, "%s, lightness moved until it reads on the canvas" % seen(accent_seen) if accent_seen else "the text colour; the %s shares no strong colour" % whole, "links, the primary button, the one thing to notice", canvas),
        "on-accent": role(on_accent, "whichever of white, text or canvas reads best on the accent", "text on the primary button", accent),
        "support": role(support, seen(support_seen) if support_seen else "", "decoration only: fills, illustration, charts. Not text unless checked", canvas),
    }
    roles = {k: v for k, v in roles.items() if v}

    problems, notes = [], []
    total = sum(s["share"] for s in swatches) or 1
    agreement = sum(s["share"] for s in swatches if s["pins"] >= count / 2) / total
    if agreement < MIN_AGREEMENT:
        problems.append("Only %d%% of the %s's colour is shared by half the %s or more. The %s do not agree on a palette." % (js_round(agreement * 100), whole, noun, noun))
    if not accent_seen:
        notes.append("No strong colour appears in %d or more %s. This reads as a neutral style: the accent is the text colour. Add a colour by hand if the product needs one." % (quarter, noun))
    elif accent_seen["pins"] < count / 2:
        problems.append("The strongest colour (%s) is in %d of %d %s. Under half the %s backs it." % (accent_seen["hex"], accent_seen["pins"], count, noun, whole))
    if accent_seen and not accent:
        problems.append("No lightness of %s reads on the canvas at %s:1." % (accent_seen["hex"], _num(TEXT_CONTRAST)))
    light_pins = len([L for L in pin_l if L >= 0.6])
    dark_pins = count - light_pins
    if spread > 0.17:
        problems.append("Light and dark %s are mixed: %d light, %d dark. Split the %s in two, or remove the smaller group." % (noun, light_pins, dark_pins, whole))
    if contrast(text, canvas) < BODY_CONTRAST:
        problems.append("Body text does not reach 7:1 on the canvas.")
    far = sorted([{"file": pin["file"], "off": abs(pin_l[i] - mean_l)} for i, pin in enumerate(pins) if abs(pin_l[i] - mean_l) > 0.25], key=lambda p: -p["off"])
    far = [p["file"] for p in far]
    outliers = far if len(far) <= count / 3 else []
    mixed = len(problems) > 0
    lightnesses = [s["lightness"] for s in swatches]
    return {
        "status": 1 if mixed else 0, "verdict": "MIXED" if mixed else "COHERENT", "pins": count, "mode": mode, "agreement": js_round(agreement * 100),
        "mood": {
            "lightness": js_round(mean_l * 100) / 100,
            "saturation": "muted" if mean_c < 0.05 else "balanced" if mean_c < 0.1 else "vivid",
            "temperature": "warm" if warm > 0.01 else "cool" if warm < -0.01 else "neutral",
            "contrast": "high" if swatches and max(lightnesses) - min(lightnesses) > 0.6 else "soft",
        },
        "swatches": [{k: v for k, v in s.items() if k not in ("lab", "pinSet")} for s in swatches],
        "roles": roles, "problems": problems, "notes": notes, "outliers": outliers,
    }


def proposed_tokens(result, by="fe-inspire"):
    """W3C design-token shape, the same shape fe-pinterest and fe-extract write. Colours only."""
    color = {name: {"$value": r["value"], "$type": "color", "$description": "%s. From %s." % (r["use"], r["from"])} for name, r in result["roles"].items()}
    return {"$description": "Proposed from references by %s. Not applied. fe-extract and fe-system turn an approved copy into design/tokens.json." % by, "color": color}


def format_report(name, result, noun="pins", whole="board"):
    if result["status"] == 2:
        return "PALETTE %s\nVERDICT TOO FEW  %s" % (name, result["reason"])
    mood = result["mood"]
    lines = ["PALETTE %s  %d %s  %s, %s, %s, %s contrast  agreement %d%%" % (name, result["pins"], noun, result["mode"], mood["saturation"], mood["temperature"], mood["contrast"], result["agreement"]), "Seen on the %s:" % whole]
    for s in result["swatches"]:
        lines.append("  %s  %s%%  %s/%d %s  %s" % (s["hex"], _num(s["share"]).rjust(4), str(s["pins"]).rjust(2), result["pins"], noun, s["name"]))
    lines.append("Proposed roles:")
    for key, r in result["roles"].items():
        lines.append("  %s %s%s  %s" % (key.ljust(10), r["value"], "  %s:1" % _num(r["contrast"]) if r.get("contrast") else "", r["use"]))
    for problem in result["problems"]:
        lines.append("PROBLEM %s" % problem)
    for note in result["notes"]:
        lines.append("NOTE %s" % note)
    if result["outliers"]:
        lines.append("ODD ONES %s" % ", ".join(result["outliers"]))
    return "\n".join(lines)
