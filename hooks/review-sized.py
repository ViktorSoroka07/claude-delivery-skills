#!/usr/bin/env python3
"""Stop hook: hand a review back once when its readers were not dispatched
for a change past review-pr's size threshold by its all-lines count.

review-pr's section 3 reads a diff inline only where it is "roughly < 300
changed lines", and the skill does not say what a line is. A run that counts
the source lines alone takes the inline path for a change whose added plus
deleted lines, tests and docs included, are well past it, and the readers
the threshold exists for never run. The findings file's frontmatter names
the commits, so the true count is one `git diff --numstat` away.

What it reads, in a conversation that loaded review-pr: a findings file
(`review_findings.is_findings`) the Write tool or the shell wrote in this
stop's turn, whose `kind` is `review` or `delta-review` and whose `scope` is
`full` or a range `<old>..<new>`; any other scope reads less than the diff.
The diff is the range where the scope names one, counted only where both its
ends share a merge base with the base branch (a later round's delta is
review-pr's replay, which a plain diff equals only then), else `merge_base`
to `reviewed_sha`, else the base branch's three-dot diff to it. Its size is the
added plus the deleted lines of every file, binary files left out, counted in
the session's own clone (the conversation's working folders, tried latest
first, until git can diff it there). The hook speaks above 120% of the
skill's 300, so a count the skill's "roughly" covers is left alone.

Against it, the review's dispatches (`unverified-major.review_dispatches`):
a reader is an axis reviewer, or another role whose brief names the reviewed
commit or the file, as every axis brief must; the mutation tester and the
second reader are not, since the mutation axis runs beside an inline read, and
a dispatch that failed is not one.

Silent where the diff is within the threshold or cannot be counted (no clone
holds the commits, git fails), where a reader was dispatched, and for a file
only read or edited, a first Write that updated a file an earlier session
wrote, and a file this conversation was already handed back for. Fails open:
any error emits nothing.
"""
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))

SKILL_THRESHOLD = 300
LIMIT = SKILL_THRESHOLD * 12 // 10
SHA = re.compile(r"[0-9a-f]{7,40}", re.I)
RANGE = re.compile(r"(%s)\.\.(%s)" % (SHA.pattern, SHA.pattern), re.I)
KINDS = ("review", "delta-review")
MUTATION_ROLE = re.compile(r"(?:^|:)mutation-tester$")
AXIS_ROLE = re.compile(r"(?:^|:)axis-reviewer$")

HAND_BACK = (
    "review-sized: the findings file `%s` reviews %s, a change of %d changed lines (added plus deleted, "
    "tests, docs and generated files included; the largest are %s), and no axis reader completed. "
    "review-pr's section 3 reads a diff inline only where it is roughly under %d changed lines, and that "
    "count is the diff's own, not the source lines alone: this one is past it by more than a fifth. "
    "Dispatch the single-axis readers its triage picks now, stating the axes and why in one line first, "
    "each in a read worktree at the reviewed commit%s (create it again and enter it before dispatching "
    "if it was removed), then merge their findings into the file's Pass 1 and final findings, correct "
    "the counts, and tell the requester what changed. Two cases are answered in one line instead: the "
    "requester told you to review this inline; or most of the count is generated, lock or vendored "
    "files that nobody reads line by line, where you write those files and the count left into the "
    "findings file itself, where the requester reads the review and not only in your "
    "reply, and keep the inline read only if that count is under the threshold. Tests, docs and "
    "source never qualify.")


def load(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), os.path.join(HERE, name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


U = load("unverified-major")


def unquoted(value):
    return (value or "").strip("'\" ")


def base_branch(keys):
    """The target branch's name as the file records it, or None: the key is
    written bare (`main`), as a ref (`refs/heads/main`), or `null`."""
    base = unquoted(keys.get("base"))
    for prefix in ("refs/heads/", "origin/"):
        base = base[len(prefix):] if base.startswith(prefix) else base
    return base if re.fullmatch(r"[\w][\w./-]*", base) and base != "null" else None


def diff_spec(keys):
    """(the arguments `git diff` takes for the review's diff, how the diff is
    named, the base ref a range's two ends must share a merge base with) or
    None where the file's scope reads less
    than the diff or names no commit. A later round's delta is the replay
    review-pr's section 1 describes, which equals a plain diff of its two
    ends only where both sit on one merge base; so a range needs the base
    ref, and `changed_lines` leaves it uncounted where the ends differ."""
    scope, sha = unquoted(keys.get("scope")), unquoted(keys.get("reviewed_sha"))
    merge_base, base = unquoted(keys.get("merge_base")), base_branch(keys)
    if unquoted(keys.get("kind")) not in KINDS or not SHA.fullmatch(sha):
        return None
    named = RANGE.fullmatch(scope)
    if named:
        ends = [named.group(1), named.group(2)]
        return (ends, scope, "origin/" + base) if base else None
    if scope != "full":
        return None
    if SHA.fullmatch(merge_base):
        return [merge_base, sha], "%s..%s" % (merge_base[:7], sha[:7]), None
    if base:
        return ["origin/%s...%s" % (base, sha)], "%s...%s" % (base, sha[:7]), None
    return None


def git(cwd, *args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env["GIT_OPTIONAL_LOCKS"] = "0"
    try:
        run = subprocess.run(["git", "-C", cwd, *args], capture_output=True, encoding="utf-8", errors="replace", timeout=6, env=env)
    except (OSError, subprocess.SubprocessError):
        return None
    return run.stdout if run.returncode == 0 else None


def changed_lines(folders, spec, base_ref=None):
    """(added plus deleted lines of the diff, [(lines, path)] largest first),
    counted in the first folder where git can diff it and, where a base ref is
    given, finds one merge base for both ends of the range `spec` names; None
    where none can."""
    for folder in folders:
        if base_ref:
            bases = [git(folder, "merge-base", base_ref, end) for end in spec]
            if None in bases or len(set(bases)) != 1:
                continue
        out = git(folder, "diff", "--numstat", "-M", *spec, "--")
        if out is None:
            continue
        files = []
        for line in out.splitlines():
            added, deleted, name = (line.split("\t", 2) + ["", "", ""])[:3]
            if added.isdigit() and deleted.isdigit():
                files.append((int(added) + int(deleted), name))
        return sum(n for n, _ in files), sorted(files, reverse=True)
    return None


def folders_of(events, payload):
    """The working folders the conversation ran in, the latest first."""
    seen = []
    for cwd in [payload.get("cwd")] + [e.get("cwd") for e in reversed(events)]:
        if isinstance(cwd, str) and os.path.isdir(cwd) and cwd not in seen:
            seen.append(cwd)
    return seen


def reader(role, brief, own):
    """Whether a dispatch is one of the review's Pass 1 readers: an axis
    reviewer, or another role whose brief names the reviewed commit or the
    file, as every axis brief must. The mutation tester and the second
    reader are not."""
    if MUTATION_ROLE.search(role) or U.second_reader(role, brief):
        return False
    return bool(AXIS_ROLE.search(role) or U.names(brief, own))


def owed(events, payload):
    """(path, the diff named, its count, reviewed commit) for each findings
    file written in this turn that reads a change past the limit with no
    reader dispatched."""
    if not U.review_loaded(events):
        return
    done = U.results(events)
    written = U.writes(events, done)
    sent = U.dispatches(events, done)
    folders = None
    for path, _, keys in U.turn_files(events, payload.get("prompt_id"), written):
        found = diff_spec(keys)
        if not found:
            continue
        spec, named, base_ref = found
        sha = unquoted(keys.get("reviewed_sha"))
        review = U.review_dispatches(events, written, sent, path, sha)
        if any(state != "ended" and reader(role, brief, [sha[:7], path]) for role, brief, state in review):
            continue
        folders = folders_of(events, payload) if folders is None else folders
        counted = changed_lines(folders, spec, base_ref)
        if counted and counted[0] > LIMIT:
            yield path, named, counted, sha


def remembered(payload, path):
    key = "%s\0%s" % (payload.get("session_id"), path)
    flag = os.path.join(tempfile.gettempdir(), "delivery-skills-review-sized",
                        hashlib.sha1(key.encode("utf-8", "replace")).hexdigest())
    if os.path.exists(flag):
        return True
    try:
        os.makedirs(os.path.dirname(flag), exist_ok=True)
        with open(flag, "w") as fh:
            fh.write("handed back\n")
    except OSError:
        return None
    return False


def main():
    payload = json.load(sys.stdin)
    if not payload.get("session_id"):
        return
    events = U.on_line(payload.get("transcript_path") or "", payload.get("prompt_id"))
    for file, named, (size, files), sha in owed(events, payload):
        handed = remembered(payload, file)
        if handed is None:
            return
        if handed:
            continue
        largest = "; ".join("`%s` %d" % (name, lines) for lines, name in files[:3])
        sys.stdout.write(json.dumps({"hookSpecificOutput": {
            "hookEventName": "Stop",
            "additionalContext": HAND_BACK % (file, named, size, largest, SKILL_THRESHOLD,
                                              " (`%s`)" % sha[:7] if sha else "")}}))
        return


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
