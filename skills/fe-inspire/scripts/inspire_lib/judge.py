"""A scripted second look at a style guide, and at the code built from it. Same files in, same verdict out.

It checks what can be measured: agreement, breadth of evidence, contrast, whether each colour is backed by the
references, and (with --css) whether the code uses colours the guide does not have. It cannot judge taste;
that is fe-second-eye, run by a different model than the one that built the screen.

Verdicts: READY (exit 0); THIN, MIXED, OFF (exit 1); COULD NOT RUN (exit 2).
"""
from __future__ import annotations

import json
import os

from . import colour, cssread

SAME = 0.02       # OKLab distance under which two colours look the same
PAIRS = [("text", "canvas", colour.BODY_CONTRAST), ("text-muted", "canvas", colour.TEXT_CONTRAST), ("accent", "canvas", colour.TEXT_CONTRAST), ("on-accent", "accent", colour.TEXT_CONTRAST)]
ORDER = ["OFF", "MIXED", "THIN", "READY"]
ROLES = ("canvas", "surface", "border", "text", "text-muted", "accent", "support", "on-accent")
NEXT = {
    "OFF": "Fix the lines marked fail, then run judge again. Do not change the guide to fit the code without the user saying so.",
    "MIXED": "Show the user the problems. Ask them to split the references into two guides or remove the smaller group, then collect again. Do not average two looks.",
    "THIN": "Ask the user for more references of the kind named above, then collect again. Do not build from this guide yet.",
}


def _load(folder, name):
    with open(os.path.join(folder, name), "r", encoding="utf-8") as handle:
        return json.load(handle)


def _lab(value):
    return colour.rgb_to_oklab(colour.from_hex(value))


def judge(folder, css=None):
    """Returns (exit status, lines to print, verdict)."""
    try:
        palette = _load(folder, "palette.json")
        tokens = _load(folder, "tokens.proposed.json")
    except (OSError, ValueError) as error:
        return 2, ["VERDICT COULD NOT RUN  %s" % str(error).split("\n")[0], "NEXT Run `inspire.py collect` first; it writes palette.json and tokens.proposed.json into this folder."], "COULD NOT RUN"
    try:
        evidence = _load(folder, "inspiration.json")
    except (OSError, ValueError):
        evidence = None
    roles = {}
    for name, token in (tokens.get("color") or {}).items():
        try:
            roles[name] = colour.from_hex(token["$value"])
        except Exception:
            roles[name] = None
        if not roles[name]:
            return 2, ["VERDICT COULD NOT RUN  tokens.proposed.json: the colour for %s is not a hex value." % name, "NEXT Write it as #rrggbb, then run judge again."], "COULD NOT RUN"
    if "canvas" not in roles or "text" not in roles:
        return 2, ["VERDICT COULD NOT RUN  tokens.proposed.json has no canvas or no text colour.", "NEXT Run `inspire.py collect` again to rewrite it."], "COULD NOT RUN"

    checks, notes, worst = [], [], ["READY"]

    def check(ok, name, detail, level):
        checks.append("CHECK %s  %s%s" % ("pass" if ok else "fail", name, "  %s" % detail if detail else ""))
        if not ok and ORDER.index(level) < ORDER.index(worst[0]):
            worst[0] = level

    count = palette.get("pins", 0)
    check(palette.get("status") == 0, "the references agree on one look", "agreement %s%%%s" % (palette.get("agreement"), "".join("; " + p for p in palette.get("problems") or [])), "MIXED")
    if count < 12:
        notes.append("NOTE %d references. It is enough to start; 12 to 30 gives a steadier palette." % count)

    if evidence:
        works = evidence.get("works") or {}
        total = works.get("total") or count
        be = evidence.get("behance") or {}
        if be.get("projects", 0) * 2 > total:
            check(be.get("owners", 0) >= 3, "the look comes from more than one designer", "%d Behance projects by %d designer%s; under 3 is following one person's work, not a style" % (be["projects"], be.get("owners", 0), "" if be.get("owners") == 1 else "s"), "THIN")
        depth = evidence.get("colourDepth") or {}
        coloured = works.get("withColour") or count
        check(depth.get("dominant", 0) * 2 <= coloured, "colour was measured from the pictures", "%d of %d references gave one listed colour only%s" % (depth.get("dominant", 0), coloured, "; install Pillow (python3 -m pip install --user pillow) and collect again" if depth.get("dominant", 0) * 2 > coloured else ""), "THIN")
    else:
        notes.append("NOTE No inspiration.json here (a guide written by fe-pinterest has none), so breadth of evidence was not checked.")

    for front, back, need in PAIRS:
        if front in roles and back in roles:
            ratio = colour.contrast(roles[front], roles[back])
            check(ratio >= need, "%s reads on %s" % (front, back), "%.2f:1, needs %s:1" % (ratio, colour._num(need)), "OFF")

    seen = [s for s in palette.get("swatches") or [] if s.get("chroma", 0) >= colour.NEUTRAL]
    for name in ("accent", "support"):
        if name not in roles:
            continue
        lab = _lab(tokens["color"][name]["$value"])
        if colour.chroma(lab) < colour.NEUTRAL:
            continue  # a neutral accent is the text colour; nothing to back
        gap = min([colour.hue_gap(colour.hue(lab), s["hue"]) for s in seen] or [180])
        near = min(seen, key=lambda s: colour.hue_gap(colour.hue(lab), s["hue"])) if seen else None
        check(gap <= 30, "%s is a colour the references show" % name, ("nearest seen hue is %s, %d degrees away" % (near["hex"], round(gap))) if near else "the references show no strong colour at all", "OFF")

    proposed = palette.get("roles") or {}
    for name, rgb in roles.items():
        was = (proposed.get(name) or {}).get("value")
        if was and was.lower() != colour.to_hex(rgb):
            notes.append("NOTE %s was changed by hand from %s to %s. Say why in the guide under \"Changed by hand\"." % (name, was, colour.to_hex(rgb)))

    if css:
        found = cssread.scan(css)
        labs = [colour.rgb_to_oklab(rgb) for rgb in roles.values()]
        off = []
        for value, entry in found["colours"].items():
            lab = colour.rgb_to_oklab(entry["rgb"])
            if min(colour.distance(lab, t) for t in labs) > SAME:
                off.append((value, entry))
        off.sort(key=lambda item: (-item[1]["uses"], item[0]))
        check(found["files"] > 0, "style files were found to check", "%d files under %s" % (found["files"], ", ".join(css)), "OFF")
        if found["files"]:
            # Files with no colour in them prove nothing: the colour is set somewhere this script cannot read.
            check(bool(found["colours"]), "colour could be read from the code", "%d colours in %d files%s" % (len(found["colours"]), found["files"], "" if found["colours"] else ". It reads hex, rgb(), hsl(), oklch(), oklab(), triplets in custom properties and Tailwind palette classes. Pass the folder that holds the theme, or `--css .` for the whole project"), "OFF")
        if found["colours"]:
            check(not off, "the code uses only the guide's colours", "%d colour%s off the palette in %d files read" % (len(off), "" if len(off) == 1 else "s", found["files"]), "OFF")
        for value, entry in off[:12]:
            notes.append("OFF PALETTE %s  %d use%s  first at %s" % (value, entry["uses"], "" if entry["uses"] == 1 else "s", entry["where"][0]))
        if len(off) > 12:
            notes.append("OFF PALETTE and %d more." % (len(off) - 12))
        if off:
            notes.append("NOTE Each OFF PALETTE colour is either replaced by a guide colour, or, when the product needs it (an error red, a success green, a hover step), added by name to %s with what it is for in $description, on the user's word." % os.path.join(folder, "tokens.proposed.json"))
        notes.extend(cssread.notes(found, css))
    extra = [name for name in roles if name not in ROLES]
    if extra:
        notes.append("NOTE The guide names %d colour%s beyond the seven roles: %s. They were added by hand and count as on the palette." % (len(extra), "" if len(extra) == 1 else "s", ", ".join(extra)))

    unfilled = False
    try:
        with open(os.path.join(folder, "style-guide.md"), "r", encoding="utf-8") as handle:
            text = handle.read()
        unfilled = "<Three mood words>" in text
        approved = "not yet approved" not in text and "Approved by:" in text
    except OSError:
        approved = False
    verdict = worst[0]
    said = {
        "READY": "The references agree, the evidence is broad enough and every text colour reads.",
        "THIN": "The guide leans on too little evidence.",
        "MIXED": "The references are more than one look.",
        "OFF": "Something no longer matches the references or does not read.",
    }[verdict]
    if verdict == "READY":
        if css:
            step = "The code stays on the palette. Ask a different model for the taste check with fe-second-eye before calling it done."
        elif unfilled:
            step = "Look at the references and fill the by-eye parts of style-guide.md (mood, type, shape, imagery). Then show the user the guide and wait for \"approve\"."
        elif not approved:
            step = "Show the user style-guide.md and wait for \"approve\". Apply nothing before that. After approval: `inspire.py plan %s`." % folder
        else:
            step = "Approved. Run `inspire.py plan %s` and follow its steps." % folder
    else:
        step = NEXT[verdict]
    head = "JUDGE %s  %d references%s" % (palette.get("board") or os.path.basename(os.path.normpath(folder)), count, "  code: %s" % ", ".join(css) if css else "")
    return (0 if verdict == "READY" else 1), [head] + checks + notes + ["VERDICT %s  %s" % (verdict, said), "NEXT %s" % step], verdict
