"""The command line. Every command prints plain lines and ends with a line an agent can act on."""
from __future__ import annotations

import argparse
import getpass
import glob
import json
import os
import sys
import time
import urllib.parse

from . import __version__, behance, colour, guide, judge as judging, pinterest, pixels, plan as planning
from .net import Http, NetError

NO_TOKEN = "No Pinterest token found. Set PINTEREST_ACCESS_TOKEN, or run `inspire.py token save`. How to get one: skills/fe-inspire/references/pinterest-api.md"


def say(text=""):
    print(text)


def _api(token, budget=150):
    base = os.environ.get("FE_INSPIRE_API_BASE")  # tests only: a server on this machine
    if base:
        parts = urllib.parse.urlsplit(base)
        if parts.hostname != "127.0.0.1":
            raise NetError(0, "FE_INSPIRE_API_BASE may only point at 127.0.0.1.")
        http = Http(allowed=[], token=token, loopback=True, budget=budget)
        return pinterest.Pinterest(http, base.rstrip("/"))
    return pinterest.client(token, budget=budget)


def _decoders(mode):
    """(decode bytes, decode file) or (None, None) when Pillow is missing."""
    if mode == "dominant" or not pixels.available():
        return None, None
    return pixels.decode, pixels.decode_file


def _pages(items):
    out = []
    for item in items or []:
        if os.path.isdir(item):
            out += sorted(os.path.join(item, n) for n in os.listdir(item) if n.lower().endswith((".html", ".htm")))
        else:
            out += sorted(glob.glob(item)) or [item]
    return out


def cmd_doctor(args):
    ok = True
    say("fe-inspire %s  Python %s" % (__version__, sys.version.split()[0]))
    if pixels.available():
        say("ok       Pillow is installed: colour is measured from the pictures.")
    else:
        say("missing  Pillow. Without it a pin gives one colour and a Behance project gives none. Install: %s" % pixels.INSTALL)
    token, where, record = pinterest.read_token()
    if not token:
        say("missing  Pinterest token. Saved Behance pages and folders still work. %s" % NO_TOKEN)
    else:
        left = ""
        if record.get("expires_at"):
            days = (record["expires_at"] - time.time()) / 86400.0
            left = "  expires in %d days" % days if days > 0 else "  EXPIRED; run `inspire.py token refresh`"
        say("ok       Pinterest token from %s%s" % (where, left))
        try:
            account = _api(token, budget=3).account()
            say("ok       Pinterest answered for the account \"%s\"." % account.get("username", "?"))
        except NetError as error:
            ok = False
            say("problem  %s %s" % (error.message, error.hint))
    say("NEXT %s" % ("`inspire.py boards` lists what can be read; `inspire.py collect --name <guide> ...` builds a guide." if ok else "Fix the line marked problem, then run doctor again."))
    return 0 if ok else 1


def cmd_boards(args):
    token, _, _ = pinterest.read_token()
    if not token:
        say(NO_TOKEN)
        return 2
    boards = _api(token, budget=20).boards()
    if not boards:
        say("This account has no boards the token can read. Secret boards need the boards:read_secret permission.")
        return 1
    for board in sorted(boards, key=lambda b: str(b.get("name", "")).lower()):
        say("%s  %s pins  %s  id %s" % (str(board.get("name", "?")).ljust(32), str(board.get("pin_count", "?")).rjust(4), str(board.get("privacy", "")).lower().ljust(9), board.get("id")))
    say("NEXT inspire.py collect --name <guide> --board \"<one of the names above>\"")
    return 0


def cmd_collect(args):
    name = guide.slug(args.name)
    limit = max(1, min(guide.MAX_REFS, args.max))
    if args.colour == "pixels" and not pixels.available():
        say("--colour pixels needs Pillow. Install: %s" % pixels.INSTALL)
        return 2
    decode, decode_file = _decoders(args.colour)
    if decode is None and args.colour == "auto":
        say("NOTE Pillow is not installed, so pictures are not measured: a pin gives one colour, a Behance project only the colours its page lists. Install: %s" % pixels.INSTALL)
    if args.folder and decode_file is None:
        say("--folder needs Pillow to read image files. Install: %s" % pixels.INSTALL)
        return 2
    works, records, private, pin_summary = [], [], {}, None
    for wanted in args.board or []:
        token, _, _ = pinterest.read_token()
        if not token:
            say(NO_TOKEN)
            return 2
        api = _api(token, budget=40 + limit)
        board = api.find_board(wanted)
        section = api.find_section(board["id"], args.section) if args.section else None
        got, summary, names = guide.pinterest_works(api, board, section, limit - len(works), args.colour, decode, say)
        for work in got:
            fresh = "pin-%02d" % (len([w for w in works if w["source"] == "pinterest"]) + 1)
            private[fresh] = names[work["label"]]
            work["label"] = fresh
            works.append(work)
        if pin_summary is None:
            pin_summary = summary
        else:
            pin_summary["pins"] += summary["pins"]
            for kind, n in summary["media"].items():
                pin_summary["media"][kind] = pin_summary["media"].get(kind, 0) + n
        say("READ %d pins from the board \"%s\"%s through the API (%d requests)." % (summary["pins"], board.get("name"), " / %s" % section.get("name") if section else "", api.http.calls))
        if summary["keywords"]:
            say("PIN WORDS (shown here only, not saved) %s" % ", ".join("%s %d" % (w, n) for w, n in summary["keywords"]))
        if len(works) >= limit:
            break
    pages = _pages(args.behance)
    if pages:
        got, records = guide.behance_works(pages, decode_file, say)
        works += got
        say("READ %d Behance project%s from %d saved page%s." % (len(got), "" if len(got) == 1 else "s", len(pages), "" if len(pages) == 1 else "s"))
    for folder in args.folder or []:
        if not os.path.isdir(folder):
            say("Not a folder: %s" % folder)
            return 2
        got, unread = guide.folder_works(folder, decode_file, limit)
        works += got
        say("READ %d images from %s%s." % (len(got), folder, "; could not read %s" % ", ".join(unread[:6]) if unread else ""))
    if not works:
        say("Nothing to read. Give --board, --behance or --folder. Usage: inspire.py collect --name <guide> --board \"<board>\" --behance saved/*.html")
        return 2
    built = guide.build(name, works[:guide.MAX_REFS], records, pin_summary)
    result = built["result"]
    say(colour.format_report(name, result, noun="references", whole="set"))
    if result["status"] == 2:
        say("VERDICT TOO FEW  %s" % result["reason"])
        say("NEXT Add references until there are at least %d with colour, then collect again." % colour.MIN_PINS)
        return 2
    for label in built["odd"]["pins"]:
        say("ODD PIN (shown here only) \"%s\"  %s" % (private[label]["title"], private[label]["link"]))
    out = args.out or os.path.join("design", "style-guide", name)
    if args.dry_run:
        say("DRY RUN nothing was written. Without --dry-run this writes to %s." % out)
        say("VERDICT %s" % result["verdict"])
        return result["status"]
    for line in guide.write(built, out):
        say(line)
    status, lines, _ = judging.judge(out)
    for line in lines:
        say(line)
    return status


def cmd_judge(args):
    status, lines, _ = judging.judge(args.dir, args.css)
    for line in lines:
        say(line)
    return status


def cmd_plan(args):
    status, lines = planning.plan(args.dir, args.mode, args.css, args.tokens)
    for line in lines:
        say(line)
    if status == 0 and not args.dry_run:
        path = os.path.join(args.dir, "plan.md")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("# Plan: %s\n\nWritten by `inspire.py plan`. Rerun it after the code changes; do not edit by hand.\n\n```text\n%s\n```\n" % (os.path.basename(os.path.normpath(args.dir)), "\n".join(lines)))
        say("WROTE %s" % path)
    return status


def cmd_behance(args):
    worst, records = 0, []
    for path in _pages(args.files):
        try:
            record = behance.read_file(path)
        except (OSError, ValueError) as error:
            say("COULD NOT READ %s: %s" % (path, error))
            worst = 2
            continue
        records.append(behance.public(record))
        if args.json:
            continue
        say("PROJECT %s  [%s]" % (record["title"] or os.path.basename(path), record["status"]))
        if record["status"] in ("ok", "thin"):
            say("  by %s  published %s  %s" % (", ".join(o["name"] for o in record["owners"]) or "?", record["published"] or "?", record["url"] or "no link found"))
            say("  fields: %s" % (", ".join(record["fields"]) or "none found"))
            say("  tags:   %s" % (", ".join(record["tags"][:20]) or "none found"))
            say("  tools:  %s" % (", ".join(record["tools"]) or "none found"))
            say("  make-up: %s; %d pictures (%s)" % (", ".join("%d %s" % (n, k) for k, n in record["modules"].items()) or "not found", len(record["images"]), ", ".join("%d %s" % (n, k) for k, n in record["shapes"].items()) or "sizes unknown"))
            kinds = record["type"]
            if kinds["families"] or kinds["sizes"]:
                say("  type set by hand: %s; sizes %s" % (", ".join(k for k, _ in kinds["families"]) or "no family", ", ".join(k for k, _ in kinds["sizes"]) or "none"))
            if record["colours"] or record["background"]:
                say("  colours on the page: %s%s" % (" ".join(record["colours"]) or "none", "  background %s" % record["background"] if record["background"] else ""))
            folder = behance.files_folder(path)
            say("  pictures saved beside it: %s" % (folder if folder else "none. Save as \"Webpage, Complete\" to measure colour from them."))
            say("  where each fact came from: %s" % ", ".join("%s=%s" % (k, v) for k, v in sorted(record["provenance"].items())))
            if record["unused"]:
                say("  keys on the page this reader does not use: %s" % ", ".join(record["unused"][:30]))
        for note in record["notes"]:
            say("  NOTE %s" % note)
        worst = max(worst, 2 if record["status"] in ("shell", "not-behance") else 1 if record["status"] == "thin" else 0)
    if args.json:
        say(json.dumps(records, indent=2, ensure_ascii=False))
    elif not records and worst == 0:
        say("No saved page given. Usage: inspire.py behance <saved.html> ...")
        return 2
    return worst


def cmd_token(args):
    env = os.environ
    if args.action == "status":
        token, where, record = pinterest.read_token()
        if not token:
            say(NO_TOKEN)
            return 1
        say("A token is set, from %s. It is never printed." % where)
        if record.get("expires_at"):
            days = (record["expires_at"] - time.time()) / 86400.0
            say("It expires in %d days." % days if days > 0 else "It has expired. Run `inspire.py token refresh`.")
        if record.get("scope"):
            say("Permissions: %s" % record["scope"])
        return 0
    if args.action == "save":
        value = (sys.stdin.readline() if not sys.stdin.isatty() else getpass.getpass("Paste the access token (it is not shown): ")).strip()
        if len(value) < 20 or " " in value:
            say("That does not look like a token. Nothing was saved.")
            return 2
        say("Saved to %s, readable by you only. The token was not printed." % pinterest.save_token({"access_token": value}))
        return 0
    app, secret = env.get("PINTEREST_APP_ID", "").strip(), env.get("PINTEREST_APP_SECRET", "").strip()
    if not app:
        say("Set PINTEREST_APP_ID (and PINTEREST_APP_SECRET for exchange and refresh) in this terminal first. They are read from the environment so they stay out of files and prompts.")
        return 2
    if args.action == "url":
        if not args.redirect:
            say("Give --redirect <the redirect link registered on your Pinterest app>.")
            return 2
        say("Open this in your browser, approve, then copy the `code` value from the address you land on:")
        say(pinterest.authorize_url(app, args.redirect))
        say("NEXT inspire.py token exchange --code <code> --redirect %s" % args.redirect)
        return 0
    if not secret:
        say("Set PINTEREST_APP_SECRET in this terminal first.")
        return 2
    http = Http(allowed=[pinterest.API_HOST])
    if args.action == "exchange":
        if not args.code or not args.redirect:
            say("Usage: inspire.py token exchange --code <code> --redirect <redirect link>")
            return 2
        body = pinterest.exchange_code(http, app, secret, args.code, args.redirect)
    else:
        _, _, record = pinterest.read_token(env={})
        old = env.get("PINTEREST_REFRESH_TOKEN", "").strip() or record.get("refresh_token")
        if not old:
            say("No refresh token is saved. Run `inspire.py token url` and `token exchange` again.")
            return 2
        body = pinterest.refresh(http, app, secret, old)
        body.setdefault("refresh_token", old)
    say("Saved a new token to %s, readable by you only. It lasts %d days. The token was not printed." % (pinterest.save_token(body), int(body.get("expires_in", 0)) // 86400))
    return 0


def parser():
    p = argparse.ArgumentParser(prog="inspire.py", description="Pinterest boards (API v5) and saved Behance pages in, a judged style guide out.")
    p.add_argument("--selftest", action="store_true", help="run the built-in checks; no network")
    sub = p.add_subparsers(dest="command")
    sub.add_parser("doctor", help="what is installed and whether Pinterest answers")
    sub.add_parser("boards", help="list the boards the token can read")
    c = sub.add_parser("collect", help="read references and write the style guide files")
    c.add_argument("--name", required=True)
    c.add_argument("--board", action="append", help="board name or id; repeat for more")
    c.add_argument("--section")
    c.add_argument("--behance", nargs="+", action="extend", default=[], help="saved Behance project pages, or a folder of them")
    c.add_argument("--folder", action="append", help="a folder of saved images; each image is one reference")
    c.add_argument("--max", type=int, default=60)
    c.add_argument("--colour", "--color", choices=["auto", "pixels", "dominant"], default="auto")
    c.add_argument("--out")
    c.add_argument("--dry-run", action="store_true")
    j = sub.add_parser("judge", help="verdict on a guide, and on code built from it with --css")
    j.add_argument("dir")
    j.add_argument("--css", nargs="+")
    pl = sub.add_parser("plan", help="ordered steps for a new site or a redesign")
    pl.add_argument("dir")
    pl.add_argument("--mode", choices=["auto", "new", "redesign"], default="auto")
    pl.add_argument("--css", nargs="+")
    pl.add_argument("--tokens", default=os.path.join("design", "tokens.json"))
    pl.add_argument("--dry-run", action="store_true")
    b = sub.add_parser("behance", help="show what one saved Behance page gives")
    b.add_argument("files", nargs="*")
    b.add_argument("--json", action="store_true")
    t = sub.add_parser("token", help="check, get, refresh or save the Pinterest token")
    t.add_argument("action", choices=["status", "url", "exchange", "refresh", "save"])
    t.add_argument("--code")
    t.add_argument("--redirect")
    return p


def main(argv):
    args = parser().parse_args(argv)
    if args.selftest:
        from .selftest import run
        return run()
    if not args.command:
        parser().print_help()
        return 2
    try:
        return {"doctor": cmd_doctor, "boards": cmd_boards, "collect": cmd_collect, "judge": cmd_judge, "plan": cmd_plan, "behance": cmd_behance, "token": cmd_token}[args.command](args)
    except NetError as error:
        say("Could not finish: %s" % error.message)
        if error.hint:
            say("NEXT %s" % error.hint)
        return 2
    except KeyboardInterrupt:
        return 2
