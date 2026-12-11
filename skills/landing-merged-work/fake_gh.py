#!/usr/bin/env python3
"""A GitHub stand-in for branch-state.py's suite, installed on PATH as `gh`.

Every call's argument list is appended to calls.jsonl before it is handled. The model
in $FAKE_FORGE_DIR/model.json holds `requests` (each with `head`, the branch it was
opened from, `number`, `state`, `headRefOid`, `baseRefName`, `url` and `mergeCommit`)
and `faults` (`fail`: every call exits 1; `bad_json`: the answer is not JSON).

Only `gh pr list --head BRANCH --state all|open|closed|merged --json FIELDS [--limit N]`
is understood, and it interprets what it is sent: a request is listed when its head is
BRANCH and its state is within --state, and only the named fields are printed. Any
other call, flag or field fails as gh does.
"""

import json
import os
import sys

FIELDS = ("number", "state", "headRefOid", "baseRefName", "url", "mergeCommit", "headRefName")
STATES = {"all": None, "open": {"OPEN"}, "closed": {"CLOSED", "MERGED"}, "merged": {"MERGED"}}


def die(message):
    sys.stderr.write(message + "\n")
    return 1


def main(argv):
    forge = os.environ["FAKE_FORGE_DIR"]
    with open(os.path.join(forge, "calls.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps({"argv": argv}) + "\n")
    with open(os.path.join(forge, "model.json"), encoding="utf-8") as f:
        model = json.load(f)
    faults = model.get("faults", {})
    if faults.get("fail"):
        return die("HTTP 502: bad gateway")
    if argv[:2] != ["pr", "list"]:
        return die("unknown command %r" % " ".join(argv[:2]))
    opts, i = {}, 2
    while i < len(argv):
        if argv[i] not in ("--head", "--state", "--json", "--limit", "-L") or i + 1 >= len(argv):
            return die("unknown flag %r" % argv[i])
        opts[{"-L": "--limit"}.get(argv[i], argv[i])] = argv[i + 1]
        i += 2
    if "--head" not in opts or "--json" not in opts:
        return die("--head and --json are required here")
    fields = opts["--json"].split(",")
    unknown = [f for f in fields if f not in FIELDS]
    if unknown:
        return die("Unknown JSON field: %r" % unknown[0])
    state = opts.get("--state", "open")
    if state not in STATES:
        return die("invalid state %r" % state)
    rows = []
    for req in model.get("requests", []):
        if req["head"] != opts["--head"]:
            continue
        if STATES[state] is not None and req["state"] not in STATES[state]:
            continue
        rows.append({f: dict(req, headRefName=req["head"]).get(f) for f in fields})
    rows = rows[:int(opts.get("--limit", 30))]
    if faults.get("bad_json"):
        print("<html>not json</html>")
    else:
        print(json.dumps(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
