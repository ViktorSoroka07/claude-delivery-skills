#!/usr/bin/env python3
"""Read-only gate: no entry in backlog/parked.md records a second sighting.

    python3 scripts/check-parked.py [ROOT]

A parked entry waits for a second occurrence, so one that records two belongs back in
BACKLOG.md's queue. Two written forms are read: a count of two or more opening a clause
("(2 sightings", "; three landed sightings"), and a second or later occurrence narrated as
a clause of its own ("; a second sighting, ...", ". A second sighting of the same ...",
"; a second sighting elsewhere: ...", "; a second, in another store: ..."). A count after
"needs", and a narration that goes on "when", "if" or "once", state a condition and pass.

Not seen: a recurrence told in other words, among them a second sighting followed by any
word but "elsewhere" before its colon, "a second" followed by neither "sighting" nor a
comma, and a real second occurrence whose narration goes on "when", "if" or "once". A
condition worded another way ("a second sighting, were one met, ...", "wants two
sightings") is refused. Exit 0 clean; exit 1 with one BROKEN line per entry, or when the
file cannot be read or holds no entry.
"""
import os
import re
import sys

CLAUSE = r"(?:[(;:.,]| -)\s*"
COUNT = r"(?:[2-9]|[1-9]\d+|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|several) (?:[a-z]+ )?sightings\b"
NARRATED = (r"(?:and )?(?:a |the )?(?:second|third|fourth)(?!(?: sighting)?, (?:when|if|once)\b)"
            r"(?: sighting(?:\s*[,:(]| of the same\b| elsewhere\s*:)|, [^;:.()]*:)")
RECURRED = re.compile(r"(?<!needs)" + CLAUSE + "(?:" + COUNT + "|" + NARRATED + ")", re.IGNORECASE)
PARKED = os.path.join("backlog", "parked.md")


def main(argv):
    root = argv[0] if argv else os.path.join(os.path.dirname(__file__), "..")
    try:
        with open(os.path.join(root, PARKED), encoding="utf-8") as f:
            entries = [(n, line) for n, line in enumerate(f.read().split("\n"), 1) if line.startswith("- ")]
    except (OSError, UnicodeError) as e:
        print("BROKEN: %s: not read: %r" % (PARKED, e))
        return 1
    if not entries:
        print("BROKEN: %s: no entry read" % PARKED)
        return 1
    recurred = [(n, line) for n, line in entries if RECURRED.search(line)]
    for number, line in recurred:
        print("BROKEN: %s:%d records a second sighting, so it moves back to BACKLOG.md: %s" % (PARKED, number, line[2:90]))
    print("%s: %d entries, %d recording a second sighting" % (PARKED, len(entries), len(recurred)))
    return 1 if recurred else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
