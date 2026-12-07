#!/usr/bin/env python3
"""Fixture suite for check-parked.py. Every parked file is built here from invented
entries. Prints one PASS or FAIL line per assertion and exits non-zero on any FAIL.

    python3 scripts/test_check_parked.py
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "check-parked.py")
FAILURES = []

PREAMBLE = "# Parked\n\nA parked entry's second sighting moves it back, already carrying two sightings.\n\n"

ONE_SIGHTING = [
    "- A lamp left on drains the cell. → a-skill (1 sighting: a lamp; parked until a second lamp)",
    "- A door held open lets the heat out. → a-skill (Parked until a second door is held)",
    "- A reply read as another's. → a-skill (Parked, so a round after a second sighting carries a bar)",
    "- A survey read as consent. → a-skill (one sighting; the filter admitting two sightings or one that landed)",
    "- A flag that moves a checkout. → a-skill (Parked: unrecorded. A second sighting is a second moved checkout.)",
    "- A count read twice. → a-skill (parked: one sighting; a second sighting would be a second count)",
    "- A seam left open. → a-skill (parked: one sighting; a second sighting, when it comes, would be a second seam)",
    "- A bolt left loose. → a-skill (parked: one sighting; needs: two sightings before a round)",
    "- A hinge left dry. → a-skill (parked: one sighting; a second sighting, if one comes, would be a second hinge)",
    "- A latch left up. → a-skill (parked: one sighting; a second, once met, would be this: a second latch)",
]

TWO_SIGHTINGS = {
    "a leading count": "- A gate left open. → a-skill (2 sightings, the second landed: one; two)",
    "a count after a status word": "- A gate left open. → a-skill (untested; 3 sightings: one; two; three)",
    "a count in words": "- A gate left open. → a-skill (four sightings, all landed)",
    "a second sighting told under a count of one":
        "- A gate left open. → a-skill (1 sighting: one; a second sighting, of the same mechanism: two)",
    "a second sighting told with its own colon": "- A gate left open. → a-skill (one sighting: a; the second sighting: b)",
    "a second sighting of the same mechanism, no comma": "- A gate left open. → a-skill (1 sighting: a; a second sighting of the same mechanism: b)",
    "a second sighting joined by a comma": "- A gate left open. → a-skill (1 sighting: a, and a second sighting, elsewhere: b)",
    "a second sighting after a full stop": "- A gate left open. → a-skill (1 sighting: a. A second sighting: b)",
    "a second sighting after a dash": "- A gate left open. → a-skill (1 sighting: a - a second sighting, in another store: b)",
    "a count after a comma": "- A gate left open. → a-skill (untested, 2 sightings: a; b)",
    "a count with a word between": "- A gate left open. → a-skill (two landed sightings: a; b)",
    "a count after a full stop": "- A gate left open. → a-skill (parked once. 5 sightings, all measured)",
    "a count after a colon": "- A gate left open. → a-skill (parked: 2 sightings, both small)",
    "a second occurrence told without the word sighting": "- A gate left open. → a-skill (1 sighting: a; a second, in another store: b)",
    "a second sighting with a word before its colon": "- A gate left open. → a-skill (1 sighting: a; a second sighting elsewhere: b)",
}


def check(label, ok, detail=""):
    print("%s: %s" % ("PASS" if ok else "FAIL", label))
    if not ok:
        FAILURES.append(label)
        if detail:
            print("  " + detail.replace("\n", "\n  "))


def run(entries):
    with tempfile.TemporaryDirectory() as root:
        if entries is not None:
            os.makedirs(os.path.join(root, "backlog"))
            with open(os.path.join(root, "backlog", "parked.md"), "w", encoding="utf-8") as f:
                f.write(PREAMBLE + "".join(e + "\n" for e in entries))
        return subprocess.run([sys.executable, SCRIPT, root], capture_output=True, text=True, encoding="utf-8",
                              env=dict(os.environ, PYTHONIOENCODING="utf-8"))


def expect(label, done, code, *wording):
    ok = done.returncode == code and all(w in done.stdout for w in wording)
    check(label, ok, "exit %d\nstdout: %s\nstderr: %s" % (done.returncode, done.stdout, done.stderr))


def main():
    expect("entries met once pass, and a second sighting only awaited is not one", run(ONE_SIGHTING), 0,
           "10 entries")
    for name, entry in TWO_SIGHTINGS.items():
        expect(name + " is refused and the entry named", run(ONE_SIGHTING + [entry]), 1, "BROKEN",
               "A gate left open.")
    expect("every refused entry is reported, not only the first",
           run([TWO_SIGHTINGS["a leading count"], TWO_SIGHTINGS["a count in words"].replace("gate", "hatch")]),
           1, "A gate left open.", "A hatch left open.")
    expect("a file with no entry is not a pass", run([]), 1, "no entry")
    expect("a missing file is not a pass", run(None), 1, "not read")
    return 1 if FAILURES else 0


if __name__ == "__main__":
    sys.exit(main())
