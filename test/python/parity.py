"""Run by test/fe-inspire.test.mjs. Reads boards and pictures as JSON on stdin and prints what the Python colour
engine makes of them, so the same input can be put through the JavaScript engine and compared value by value."""
import json
import sys

from helpers import colour  # also puts the skill's scripts on the path


def main():
    given = json.load(sys.stdin)
    boards = []
    for pins in given["boards"]:
        result = colour.board_palette([
            {"file": pin["file"], "colours": [{"lab": colour.rgb_to_oklab(c["rgb"]), "w": c["w"], "pin": c["pin"]} for c in pin["colours"]]}
            for pin in pins
        ])
        boards.append({
            "result": result,
            "tokens": None if result["status"] == 2 else colour.proposed_tokens(result),
            "report": colour.format_report("board", result),
        })
    json.dump({
        "boards": boards,
        "pictures": [colour.pin_colours(rgba, n) for n, rgba in enumerate(given["pictures"])],
        "constants": {
            "MIN_PINS": colour.MIN_PINS, "TEXT_CONTRAST": colour.TEXT_CONTRAST, "BODY_CONTRAST": colour.BODY_CONTRAST, "NEUTRAL": colour.NEUTRAL,
            "STRONG": colour.STRONG, "MIN_AGREEMENT": colour.MIN_AGREEMENT, "SAME_COLOUR": colour.SAME_COLOUR,
        },
    }, sys.stdout)


if __name__ == "__main__":
    main()
