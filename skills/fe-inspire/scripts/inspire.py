#!/usr/bin/env python3
"""fe-inspire: Pinterest boards (official API v5) and saved Behance pages in, a judged style guide out.

Usage:
  python3 inspire.py doctor
  python3 inspire.py boards
  python3 inspire.py collect --name <guide> [--board <name or id>] [--section <name>] [--behance <saved.html> ...] [--folder <dir> ...]
  python3 inspire.py judge design/style-guide/<guide> [--css src ...]
  python3 inspire.py plan design/style-guide/<guide> [--mode auto|new|redesign] [--css src ...]
  python3 inspire.py behance <saved.html> ... [--json]
  python3 inspire.py token status|url|exchange|refresh|save
  python3 inspire.py --selftest

Exit 0 good, 1 a problem the output names, 2 could not run. Needs Python 3.9 or newer. Pillow is optional.
"""
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

if sys.version_info < (3, 9):
    sys.stderr.write("fe-inspire needs Python 3.9 or newer. This is %s.\n" % sys.version.split()[0])
    sys.exit(2)

from inspire_lib.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
