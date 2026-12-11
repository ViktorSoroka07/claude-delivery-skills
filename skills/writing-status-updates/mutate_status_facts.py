#!/usr/bin/env python3
"""Mutation harness for status-facts.py.

    python3 mutate_status_facts.py            # every mutation
    python3 mutate_status_facts.py NAME ...   # the named ones

Each mutation is applied to a copy of the script in a scratch folder, never to the
script itself, and the suite reads the copy through STATUS_FACTS_SCRIPT. The unmutated
copy runs the suite first; a mutation counts as killed only when its named assertion
fails on it. Each verdict is printed as it is reached.
"""

import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "status-facts.py")
SUITE = os.path.join(HERE, "test_status_facts.py")

# (name, text to find, replacement, target assertion)
MUTATIONS = [
    ("to-inclusive",
     "return start <= moment < end",
     "return start <= moment <= end",
     "opened pull requests: from is in, to is out, a second before from is out, another author's is out"),
    ("from-exclusive",
     "return start <= moment < end",
     "return start < moment < end",
     "opened pull requests: from is in, to is out, a second before from is out, another author's is out"),
    ("comment-search-bounded-above",
     'since = [">=" + stamp(lo)]',
     "since = [span]",
     "every comment search bounds --updated from below only"),
    ("comment-times-unchecked",
     "return ([t for t in comments if within(t, start, end)],",
     "return (comments,",
     "an item the login commented on only before, or after, the window is left out, though another's comment moved it into it"),
    ("review-times-unchecked",
     "[r for r in reviews if within(r[0], start, end)])",
     "reviews)",
     "reviews inside the window, with their state, oldest first"),
    ("review-comments-unread",
     'paged("repos/%s/pulls/%d/comments?%s" % (repo, number, since))',
     "[]",
     "an inline comment counts as a comment on its pull request"),
    ("other-peoples-comments-kept",
     '                if c["user"] and c["user"]["login"] == login]\n    reviews = []',
     '                if c["user"]]\n    reviews = []',
     "an item the login commented on only before, or after, the window is left out, though another's comment moved it into it"),
    ("self-reviews-listed",
     "            self_reviews += len(reviews)\n            continue\n",
     "            self_reviews += len(reviews)\n",
     "no review is listed"),
    ("self-reviews-uncounted",
     "self_reviews += len(reviews)",
     "self_reviews += 0",
     "the omission is counted"),
    ("truncation-unreported",
     "if len(found) >= limit:",
     "if len(found) > limit:",
     "the list is short and says so"),
    ("host-check-dropped",
     "if HOST not in hosts:",
     "if False:",
     "a gh signed in to another host only is refused, naming it"),
    ("host-not-pinned",
     'CHILD_ENV["GH_HOST"] = HOST',
     "pass",
     "each read names github.com and carries no colour"),
    ("colour-kept",
     'if k not in ("CLICOLOR_FORCE", "GH_FORCE_TTY")}',
     "if k not in ()}",
     "each read names github.com and carries no colour"),
    ("touched-not-merged",
     'touched[(found["repository"]["nameWithOwner"], found["number"])] =',
     'touched[(name, found["repository"]["nameWithOwner"], found["number"])] =',
     "an item found by both searches is listed once"),
    ("merge-time-from-creation",
     '("pull_requests_merged", "prs", "closedAt"',
     '("pull_requests_merged", "prs", "createdAt"',
     "merged in the window, at the merge time"),
    ("closed-includes-merged",
     '["--closed", span, "--merged=false"]',
     '["--closed", span]',
     "closed without merging in the window, never the merged ones"),
    ("one-page-read",
     "return [row for page in pages for row in page]",
     "return pages[0] if pages else []",
     "the count spans pages"),
    ("naive-time-accepted",
     "if moment.tzinfo is None:",
     "if False:",
     "a time with no offset: exit 3, a reason, nothing on stdout, no call"),
    ("backwards-window-accepted",
     "if not start < end:",
     "if False:",
     "a backwards window: exit 3, a reason, nothing on stdout, no call"),
]


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def run_suite(script, scratch):
    env = {"PATH": "/usr/bin:/bin:" + os.path.dirname(sys.executable), "HOME": os.path.join(scratch, "home"),
           "TMPDIR": os.path.join(scratch, "tmp"), "STATUS_FACTS_SCRIPT": script}
    proc = subprocess.run([sys.executable, SUITE], capture_output=True, env=env, timeout=900)
    return proc.stdout.decode("utf-8", "replace")


def verdicts(output):
    return {m.group(2): m.group(1) for m in (re.match(r"\s*(PASS|FAIL) (.*)", line) for line in output.splitlines()) if m}


def main(argv):
    wanted = argv or None
    unknown = [n for n in (wanted or []) if n not in {m[0] for m in MUTATIONS}]
    if unknown:
        print("unknown mutation: %s" % unknown[0])
        return 2
    original = sha(SCRIPT)
    scratch = tempfile.mkdtemp(prefix="mutate-status-facts-")
    for d in ("home", "tmp"):
        os.makedirs(os.path.join(scratch, d))
    copy = os.path.join(scratch, "status-facts.py")
    shutil.copy(SCRIPT, copy)
    survivors, mislabelled, killed = [], [], 0
    try:
        base = verdicts(run_suite(copy, scratch))
        bad = [label for label, v in base.items() if v == "FAIL"]
        if bad or not base:
            print("the unmutated suite is not green: %s" % (bad[:3] or "no output"))
            return 1
        print("baseline: %d assertions, all PASS" % len(base))
        for name, find, replace, target in MUTATIONS:
            if wanted and name not in wanted:
                continue
            with open(SCRIPT, encoding="utf-8") as f:
                text = f.read()
            if text.count(find) != 1:
                print("BAD-MUTATION %s: its text appears %d times" % (name, text.count(find)))
                mislabelled.append(name)
                continue
            if target not in base:
                print("BAD-MUTATION %s: no baseline assertion is labelled %r" % (name, target))
                mislabelled.append(name)
                continue
            with open(copy, "w", encoding="utf-8") as f:
                f.write(text.replace(find, replace))
            got = verdicts(run_suite(copy, scratch))
            if got.get(target) == "FAIL":
                killed += 1
                print("KILLED   %s" % name, flush=True)
            else:
                survivors.append(name)
                print("SURVIVED %s (%s)" % (name, got.get(target, "not run")), flush=True)
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    if sha(SCRIPT) != original:
        print("the script itself changed during the sweep")
        return 1
    print("%d killed, %d survived, %d bad" % (killed, len(survivors), len(mislabelled)))
    return 1 if survivors or mislabelled else 0


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.exit(main(sys.argv[1:]))
