"""Built-in checks. No network, no account, nothing written outside a temporary folder."""
from __future__ import annotations

import os
import shutil
import tempfile

from . import behance, colour, cssread, guide, judge, pinterest, pixels, plan, samples
from .net import Http, NetError


def _api(fake, **kwargs):
    http = Http(allowed=[pinterest.API_HOST, pinterest.IMAGE_HOST], token=fake.token, token_hosts=[pinterest.API_HOST], transport=fake, sleep=lambda s: None, **kwargs)
    return pinterest.Pinterest(http)


def _swatches(parts):
    return [{"lab": colour.rgb_to_oklab(rgb), "w": share, "pin": 0} for rgb, share in parts]


def _decode(data):
    """Reads the hand-made test pictures without an image library: the selftest must pass without Pillow."""
    if data == samples.png(samples.DARK):
        parts = samples.DARK
    else:
        parts = samples.WARM
    rgba = []
    for rgb, share in parts:
        rgba += (list(rgb) + [255]) * int(round(share * 400))
    return rgba, 40, 40


def run():
    checks = []
    fake = samples.FakePinterest()
    api = _api(fake)
    board = api.find_board("warm studio")
    works, summary, private = guide.pinterest_works(api, board, None, 60, "auto", _decode)
    built = guide.build("warm-studio", works, [], summary)
    result = built["result"]
    checks.append(("a board is found by name and read page by page through the API", board["id"] == "111" and summary["pins"] == 14 and len([c for c in fake.calls if c["path"].endswith("/pins")]) == 3))
    checks.append(("the token goes to the API and never to the picture host", all(c["auth"] for c in fake.calls if c["host"] == "api.pinterest.com") and not any(c["auth"] for c in fake.calls if c["host"] == "i.pinimg.com")))
    checks.append(("warm pins give a light, warm, coherent palette with a readable accent", result["verdict"] == "COHERENT" and result["mode"] == "light" and result["roles"]["accent"]["contrast"] >= 4.5))
    text = repr(built.get("palette")) + repr(built.get("tokens")) + repr(built["evidence"]) + built.get("measured", "")
    checks.append(("nothing that names a pin is in what would be written", not any(bad in text for bad in ("900001", "pinimg", "Warm studio shelf", "example.com"))))
    try:
        Http(allowed=["api.pinterest.com"], transport=fake).request("GET", "https://evil.example/v5/boards")
        refused = False
    except NetError:
        refused = True
    checks.append(("a host that is not Pinterest is refused", refused))
    limited = samples.FakePinterest()
    limited.fail["/v5/boards"] = [(429, {"retry-after": "2"}, {"code": 8, "message": "slow down"})]
    waits = []
    http = Http(allowed=[pinterest.API_HOST], token=limited.token, token_hosts=[pinterest.API_HOST], transport=limited, sleep=waits.append)
    checks.append(("a rate-limit answer is waited out, then retried", len(pinterest.Pinterest(http).boards()) == 2 and waits == [2]))

    page = behance.parse(samples.behance_page("new"), "project.html")
    checks.append(("a saved Behance page gives title, owner, tags, tools and its make-up", page["status"] == "ok" and page["owners"][0]["name"] == "Ana Reyes" and page["tags"][0] == "branding" and page["modules"] == {"image": 3, "text": 1, "grid": 1, "embed": 1} and len(page["images"]) == 5))
    checks.append(("it keeps the fonts a designer set, not the words", sorted(k for k, _ in page["type"]["families"]) == ["Inter", "Playfair Display"] and "calm brand" not in repr(page)))
    checks.append(("the older page shape reads the same way", behance.parse(samples.behance_page("old"))["tags"] == ["branding", "packaging", "terracotta"]))
    checks.append(("a sign-in page is named as one, not read as a project", behance.parse(samples.behance_page("shell"))["status"] == "shell"))

    tmp = tempfile.mkdtemp(prefix="fe-inspire-")
    try:
        out = os.path.join(tmp, "design", "style-guide", "warm-studio")
        guide.write(built, out)
        status, lines, verdict = judge.judge(out)
        checks.append(("a coherent, readable guide is READY, with a NEXT line", status == 0 and verdict == "READY" and lines[-1].startswith("NEXT ")))
        mixed = works[:7] + [{"source": "folder", "label": "dark-%d.png" % i, "colours": _swatches(samples.DARK), "depth": "pixels"} for i in range(7)]
        other = os.path.join(tmp, "mixed")
        guide.write(guide.build("mixed", mixed), other)
        checks.append(("light and dark references together are MIXED", judge.judge(other)[2] == "MIXED"))
        src = os.path.join(tmp, "src")
        os.makedirs(src)
        with open(os.path.join(src, "site.css"), "w") as handle:
            handle.write("#hero { color: %s; background: #2563eb; }\n.x { box-shadow: 0 1px 2px rgba(0,0,0,.1); }\n" % built["tokens"]["color"]["text"]["$value"])
        status, lines, verdict = judge.judge(out, [src])
        checks.append(("a colour in the code that the guide lacks is OFF, with its file and line", verdict == "OFF" and any("#2563eb" in line and "site.css:1" in line for line in lines)))
        status, lines = plan.plan(out, "redesign", [src], os.path.join(tmp, "none.json"))
        checks.append(("a redesign plan keeps what matches and names what is new", status == 0 and any(l.startswith("ROLE text") and "keep" in l for l in lines) and any(l.startswith("LEFT OVER #2563eb") for l in lines)))
        with open(os.path.join(out, "style-guide.md"), "a") as handle:
            handle.write("\nMy own note.\n")
        guide.write(built, out)
        with open(os.path.join(out, "style-guide.md")) as handle:
            again = handle.read()
        checks.append(("collecting again keeps what was written by hand", "My own note." in again and again.count(guide.START) == 1))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    checks.append(("css colours are read in hex, rgb and hsl forms", [colour.to_hex(c[0]) for c in cssread.line_colours("a { color: #abc; background: rgb(255 0 0 / 80%); border-color: hsl(120, 100%, 25%) }")] == ["#aabbcc", "#ff0000", "#008000"]))

    for name, ok in checks:
        print("%s %s" % ("PASS" if ok else "FAIL", name))
    failed = len([1 for _, ok in checks if not ok])
    print("\n%d/%d selftest checks passed%s" % (len(checks) - failed, len(checks), "" if pixels.available() else " (Pillow is not installed; picture decoding was not exercised)"))
    return 1 if failed else 0
