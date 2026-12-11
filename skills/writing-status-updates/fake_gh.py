#!/usr/bin/env python3
"""A GitHub stand-in for status-facts.py's suite, installed on PATH as `gh`.

Every call's argument list and its GH_HOST are appended to calls.jsonl before it is
handled. The model in $FAKE_FORGE_DIR/model.json holds `hosts` (what `gh auth status`
lists), `login`, `faults` and `items`: pull requests and issues, each with `repo`,
`number`, `title`, `kind` ("pr" or "issue"), `author`, `created`, `closed`, `merged`
and the acts on it, `comments` ({user, at, review}) and `reviews` ({user, state, at}).

The stand-in interprets what it is sent and never echoes. A search applies its
qualifiers the way github.com does, as measured against it: a date range `A..B` is
inclusive at both ends and exact to the second, `>=A` and `<=A` likewise, `--commenter`
matches a comment, review comment or review made at any time, `--updated` reads the item's
latest act, `--merged-at` and `--reviewed-by` exist for pull requests only, a merged
request's closedAt is its merge time, and an open item's closedAt is the zero time.
Flags it does not know fail as gh does. Faults: `fail` (a list of call prefixes that
exit 1), `unauthenticated`.
"""

import json
import os
import re
import sys

ZERO = "%04d-%02d-%02dT00:00:00Z" % (1, 1, 1)
FIELDS = ("repository", "number", "title", "url", "createdAt", "closedAt", "updatedAt", "author", "state",
          "isPullRequest")
SEARCH_FLAGS = {"--author", "--created", "--closed", "--updated", "--commenter", "--limit", "--json", "--merged",
                "--merged-at", "--reviewed-by"}
ISSUE_ONLY_MISSING = {"--merged-at", "--reviewed-by", "--merged"}


def model_path():
    return os.path.join(os.environ["FAKE_FORGE_DIR"], "model.json")


def die(message, code=1):
    sys.stderr.write(message + "\n")
    return code


def log(argv):
    with open(os.path.join(os.environ["FAKE_FORGE_DIR"], "calls.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps({"argv": argv, "host": os.environ.get("GH_HOST"),
                            "colour": bool(os.environ.get("CLICOLOR_FORCE") or os.environ.get("GH_FORCE_TTY"))}) + "\n")


def acts(it):
    times = [it["created"]] + [c["at"] for c in it.get("comments", [])] + [r["at"] for r in it.get("reviews", [])]
    times += [t for t in (it.get("closed"), it.get("merged")) if t]
    return times


def closed_at(it):
    return it.get("merged") or it.get("closed") or ZERO


def in_range(value, text):
    """github.com's date qualifier: A..B, >=A, <=A, >A, <A, or A alone, compared to the second."""
    if ".." in text:
        lo, hi = text.split("..", 1)
        return lo <= value <= hi
    for op, test in ((">=", lambda v, x: v >= x), ("<=", lambda v, x: v <= x),
                     (">", lambda v, x: v > x), ("<", lambda v, x: v < x)):
        if text.startswith(op):
            return test(value, text[len(op):])
    return value == text


def search(model, kind, args):
    flags = {}
    i = 0
    while i < len(args):
        name, eq, value = args[i].partition("=")
        if name not in SEARCH_FLAGS or (kind == "issues" and name in ISSUE_ONLY_MISSING):
            return die("unknown flag: %s" % name)
        if eq:
            flags[name] = value
        else:
            i += 1
            if i >= len(args):
                return die("flag needs an argument: %s" % name)
            flags[name] = args[i]
        i += 1
    wanted = flags.get("--json", "").split(",")
    unknown = [f for f in wanted if f not in FIELDS]
    if unknown:
        return die("Unknown JSON field: %r" % unknown[0])
    out = []
    for it in model["items"]:
        if it["kind"] != ("pr" if kind == "prs" else "issue"):
            continue
        done = bool(it.get("closed") or it.get("merged"))
        who = it["author"]
        if "--author" in flags and who != flags["--author"]:
            continue
        if "--created" in flags and not in_range(it["created"], flags["--created"]):
            continue
        if "--merged-at" in flags and not (it.get("merged") and in_range(it["merged"], flags["--merged-at"])):
            continue
        if "--closed" in flags and not (done and in_range(closed_at(it), flags["--closed"])):
            continue
        if flags.get("--merged") == "false" and it.get("merged"):
            continue
        if "--updated" in flags and not in_range(max(acts(it)), flags["--updated"]):
            continue
        if "--commenter" in flags and not any(c["user"] == flags["--commenter"] for c in it.get("comments", [])) \
                and not any(r["user"] == flags["--commenter"] for r in it.get("reviews", [])):
            continue
        if "--reviewed-by" in flags and not any(r["user"] == flags["--reviewed-by"] for r in it.get("reviews", [])):
            continue
        state = "merged" if it.get("merged") else ("closed" if it.get("closed") else "open")
        row = {"repository": {"name": it["repo"].split("/")[1], "nameWithOwner": it["repo"]}, "number": it["number"],
               "title": it["title"], "url": "https://github.com/%s/%s/%d" % (it["repo"], "pull" if kind == "prs" else "issues", it["number"]),
               "createdAt": it["created"], "closedAt": closed_at(it), "updatedAt": max(acts(it)),
               "author": {"login": who}, "state": state, "isPullRequest": kind == "prs"}
        out.append({f: row[f] for f in wanted})
    out.sort(key=lambda r: r.get("createdAt", ""), reverse=True)
    limit = int(flags.get("--limit", 30))
    sys.stdout.write(json.dumps(out[:limit]))
    return 0


def user_rows(it, what, query):
    if what == "reviews":
        return [{"user": {"login": r["user"]}, "state": r["state"], "submitted_at": r["at"],
                 "html_url": "https://github.com/%s/pull/%d#pullrequestreview-%d" % (it["repo"], it["number"], i)}
                for i, r in enumerate(it.get("reviews", []), 1)]
    want_review = what == "pulls/comments"
    since = query.get("since", "")
    return [{"user": {"login": c["user"]} if c["user"] else None, "created_at": c["at"], "updated_at": c["at"]}
            for c in it.get("comments", []) if bool(c.get("review")) == want_review and c["at"] >= since]


def api(model, args):
    paginate = "--paginate" in args and "--slurp" in args
    rest = [a for a in args if a not in ("--paginate", "--slurp")]
    if len(rest) != 1:
        return die("accepts 1 arg(s), received %d" % len(rest))
    path, _, qs = rest[0].partition("?")
    query = dict(p.partition("=")[::2] for p in qs.split("&") if p)
    if path == "user":
        sys.stdout.write(json.dumps({"login": model["login"]}))
        return 0
    m = re.match(r"^repos/([^/]+/[^/]+)/(issues|pulls)/(\d+)/(comments|reviews)$", path)
    if not m or not paginate:
        return die("Not Found (HTTP 404)")
    repo, section, number, leaf = m.group(1), m.group(2), int(m.group(3)), m.group(4)
    it = next((x for x in model["items"] if x["repo"] == repo and x["number"] == number), None)
    if it is None or (section == "pulls" and it["kind"] != "pr"):
        return die("Not Found (HTTP 404)")
    what = "reviews" if leaf == "reviews" else ("pulls/comments" if section == "pulls" else "issues/comments")
    rows = user_rows(it, what, query)
    size = int(query.get("per_page", 30))
    sys.stdout.write(json.dumps([rows[i:i + size] for i in range(0, len(rows), size)] or [[]]))
    return 0


def main(argv):
    log(argv)
    with open(model_path(), encoding="utf-8") as f:
        model = json.load(f)
    host = os.environ.get("GH_HOST")
    faults = model.get("faults", {})
    if argv[:3] == ["auth", "status", "--active"]:
        if faults.get("unauthenticated") or not model["hosts"]:
            return die("You are not logged into any GitHub hosts. To log in, run: gh auth login")
        shown = [host] if host else model["hosts"]
        sys.stdout.write(json.dumps({"hosts": {h: [{"active": True, "host": h, "login": model["login"]}] for h in shown}}))
        return 0
    if host and host != "github.com":
        return die("error connecting to %s" % host)
    if faults.get("unauthenticated"):
        return die("HTTP 401: Bad credentials")
    if any(argv[:len(p)] == p for p in faults.get("fail", [])):
        return die("HTTP 502: Bad Gateway")
    if argv[:1] == ["search"] and len(argv) > 1 and argv[1] in ("prs", "issues"):
        return search(model, argv[1], argv[2:])
    if argv[:1] == ["api"]:
        return api(model, argv[1:])
    return die('unknown command %r for "gh"' % " ".join(argv[:2]))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
