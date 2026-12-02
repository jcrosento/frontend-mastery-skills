"""Turns a judged style guide into ordered steps: for a new site, or for the redesign of one that exists.

It reads the guide and the project's own style files and prints what to keep, move and replace.
It edits no code. The steps name the skill that does each part.
"""
from __future__ import annotations

import glob
import json
import os

from . import colour, cssread
from .judge import SAME, judge

CLOSE = 0.06
DEFAULT_ROOTS = (".",)  # the whole project; cssread skips dependencies, build output, backups, design/, docs/ and tests
SCOPE = "Colour, type and corner shape change. Layout and behaviour do not."


def _said(roots):
    return "the whole project (%s)" % cssread.SKIPPED_SAID if list(roots) == ["."] else ", ".join(roots)


def _current(css, tokens_path):
    roots = css or list(DEFAULT_ROOTS)
    found = cssread.scan(roots)
    named = {}
    if tokens_path and os.path.isfile(tokens_path):
        try:
            named = cssread.token_colours(tokens_path)
        except (OSError, ValueError):
            named = {}
    return roots, found, named


def plan(folder, mode="auto", css=None, tokens_path=os.path.join("design", "tokens.json")):
    """Returns (exit status, lines)."""
    status, judged, verdict = judge(folder)
    if status == 2:
        return 2, judged
    if status == 1:
        return 1, ["PLAN refused: the guide is %s. A plan is made from a READY guide only." % verdict] + judged[-2:]
    with open(os.path.join(folder, "tokens.proposed.json"), "r", encoding="utf-8") as handle:
        tokens = json.load(handle)["color"]
    try:
        with open(os.path.join(folder, "inspiration.json"), "r", encoding="utf-8") as handle:
            evidence = json.load(handle)
    except (OSError, ValueError):
        evidence = {}
    roots, found, named = _current(css, tokens_path)
    if mode == "auto":
        if not found["colours"] and not named and found["files"]:
            # Code is here but no colour was read. Calling that a new site would plan over a product that exists.
            return 2, [
                "PLAN could not tell: %d code files under %s, and no colour could be read from them." % (found["files"], ", ".join(roots)),
            ] + cssread.notes(found, roots) + [
                "NOTE The colour may come from a component library's defaults, or from files outside the folders read.",
                "NEXT Ask the user: is this a new site (`--mode new`), or should an existing one be restyled (`--mode redesign --css <the folder with the theme>`)?",
            ]
        mode = "redesign" if (found["colours"] or named) else "new"
    name = os.path.basename(os.path.normpath(folder))
    token_file = os.path.join(folder, "tokens.proposed.json")
    specs = sorted(glob.glob(os.path.join("design", "layers", "*", "spec.json")))
    lines = ["PLAN %s  guide %s  verdict READY" % (mode, name)]
    families = ((evidence.get("behance") or {}).get("type") or {}).get("families") or []

    if mode == "new":
        lines += [
            "STEP 1  Get \"approve\" on %s from the user. Nothing below starts before that." % os.path.join(folder, "style-guide.md"),
            "STEP 2  fe-concept: one direction that fits the guide's mood line and the product. Reject a second accent colour.",
            "STEP 3  fe-system: turn %s into design/tokens.json. Add the type and radius the guide's by-eye part names." % token_file,
            "STEP 4  fe-build: components read tokens only. No raw hex, no pin or project picture, no copied words.",
            "STEP 5  inspire.py judge %s --css .   (must print VERDICT READY)" % folder,
            "STEP 6  fe-second-eye by a different model, then the gates fe-master lists for a launch.",
        ]
        if families:
            lines.append("EVIDENCE type: the Behance projects set text in %s. Pick a free family of the same kind; do not take their font files." % ", ".join("%s (%d)" % (k, n) for k, n in families[:3]))
        lines.append("NEXT Do STEP 1 now.")
        return 0, lines

    lines.append("CURRENT %d colours in %d files under %s; %d font famil%s%s" % (len(found["colours"]), found["files"], _said(roots), len(found["fonts"]), "y" if len(found["fonts"]) == 1 else "ies", "; %d named in %s" % (len(named), tokens_path) if named else ""))
    lines += cssread.notes(found, roots)
    if not found["colours"] and not named:
        lines += ["NOTE No colours were found in this project. Pass the folders to read: --css <dir> ...", "NEXT Run plan again with --css, or use --mode new."]
        return 2, lines
    pool = [(value, colour.rgb_to_oklab(entry["rgb"]), entry) for value, entry in found["colours"].items()]
    used = set()
    serves = {}
    counts = {"keep": 0, "move": 0, "replace": 0}
    for role, token in tokens.items():
        want = colour.rgb_to_oklab(colour.from_hex(token["$value"]))
        same_name = next((v for k, v in named.items() if k.split(".")[-1] == role), None)
        if same_name:
            gap, now, uses, where = colour.distance(want, colour.rgb_to_oklab(colour.from_hex(same_name))), same_name, (found["colours"].get(same_name) or {}).get("uses", 0), "the %s token" % role
        elif pool:
            now, lab, entry = min(pool, key=lambda item: colour.distance(want, item[1]))
            gap, uses, where = colour.distance(want, lab), entry["uses"], entry["where"][0]
        else:
            gap, now, uses, where = 9, None, 0, ""
        action = "keep" if gap <= SAME else "move" if gap <= CLOSE else "replace"
        counts[action] += 1
        if now and action != "replace":
            used.add(now)
            serves.setdefault(now, []).append(role)
        detail = {
            "keep": "%s is already this colour (%d uses)" % (now, uses),
            "move": "%s is close; move it to the guide's value (%d uses, first at %s)" % (now, uses, where),
            "replace": ("%s today under the same name" % now) if same_name else "nothing close in the code today; this colour is new",
        }[action]
        lines.append("ROLE %s %s  %s  %s" % (role.ljust(10), token["$value"], action.ljust(7), detail))
    for value, names in serves.items():
        if len(names) > 1:
            lines.append("NOTE %s does %d jobs today (%s). Change it place by place, by what each use is for. Do not find-and-replace it." % (value, len(names), ", ".join(names)))
    left = sorted(((v, e) for v, _, e in pool if v not in used), key=lambda item: -item[1]["uses"])
    chromatic = [(v, e) for v, e in left if colour.chroma(colour.rgb_to_oklab(e["rgb"])) >= colour.NEUTRAL]
    for value, entry in left[:10]:
        lines.append("LEFT OVER %s  %d use%s  first at %s" % (value, entry["uses"], "" if entry["uses"] == 1 else "s", entry["where"][0]))
    if len(left) > 10:
        lines.append("LEFT OVER and %d more. `inspire.py judge %s --css %s` lists them after the change." % (len(left) - 10, folder, " ".join(roots)))
    if chromatic:
        lines.append("NOTE The strongest colour in use today is %s (%d uses). It is the likely old accent: map it to the guide's accent, or keep it for one named purpose (a status colour) and say so." % (chromatic[0][0], chromatic[0][1]["uses"]))
    fonts = sorted(found["fonts"].items(), key=lambda item: -item[1])
    lines.append("FONTS now: %s. %s" % (", ".join("%s (%d)" % (k, n) for k, n in fonts[:4]) or "none set in the files read", ("The Behance projects set text in %s." % ", ".join("%s (%d)" % (k, n) for k, n in families[:3])) if families else "The guide's by-eye part names the type; it was not measured."))
    lines.append("SCOPE %s" % SCOPE)
    route = "fe-layers" if specs else "fe-system"
    lines += [
        "STEP 1  Get \"approve\" on %s from the user. Nothing below starts before that." % os.path.join(folder, "style-guide.md"),
        "STEP 2  fe-guard: note what must keep working (routes, forms, data). This plan changes the skin only.",
    ]
    if specs:
        lines.append("STEP 3  fe-layers: node skills/fe-layers/scripts/layers.mjs colour %s %s   then build the colour layer and run its gate." % (specs[0], token_file))
    else:
        lines.append("STEP 3  fe-extract, then fe-system: turn %s into design/tokens.json, mapping each ROLE line above. %d kept, %d moved, %d new." % (token_file, counts["keep"], counts["move"], counts["replace"]))
    lines += [
        "STEP 4  Replace colours one role at a time, canvas and text first, accent last. One commit per role. Resolve every LEFT OVER line: map it to a role or remove it.",
        "STEP 5  inspire.py judge %s --css %s   (must print VERDICT READY)" % (folder, " ".join(roots)),
        "STEP 6  fe-second-eye by a different model on before and after screenshots.",
        "ROUTE %s%s" % (route, " (a layers spec exists: %s)" % specs[0] if specs else ""),
        "NEXT Do STEP 1 now.",
    ]
    return 0, lines
