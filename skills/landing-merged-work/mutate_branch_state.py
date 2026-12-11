#!/usr/bin/env python3
"""Mutation harness for branch-state.py.

    python3 mutate_branch_state.py            # every mutation
    python3 mutate_branch_state.py NAME ...   # the named ones

Each mutation is applied to a copy of the script in a scratch folder, never to the
script itself, and the suite reads the copy through BRANCH_STATE_SCRIPT. The unmutated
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
SCRIPT = os.path.join(HERE, "branch-state.py")
SUITE = os.path.join(HERE, "test_branch_state.py")

# (name, text to find, replacement, target assertion)
MUTATIONS = [
    ("ahead-and-behind-swapped",
     "behind, ahead = (int(n) for n in counts.split())",
     "ahead, behind = (int(n) for n in counts.split())",
     "the tip, ahead and behind"),
    ("commits-newest-first",
     '"--max-count=%d" % COMMITS_SHOWN, "--reverse", ',
     '"--max-count=%d" % COMMITS_SHOWN, ',
     "the commits ahead, oldest first"),
    ("commits-uncapped-by-one",
     "COMMITS_SHOWN = 30",
     "COMMITS_SHOWN = 31",
     "thirty are listed, the omission is counted"),
    ("omission-uncounted",
     '"commits_omitted": ahead - len(commits)',
     '"commits_omitted": 0',
     "thirty are listed, the omission is counted"),
    ("ancestry-reversed",
     "ancestor = is_ancestor(repo, tip, base)",
     "ancestor = is_ancestor(repo, base, tip)",
     "ancestry is the evidence"),
    ("fast-forward-reversed",
     '"base_is_ancestor": is_ancestor(repo, base, tip)',
     '"base_is_ancestor": is_ancestor(repo, tip, base)',
     "a merged branch the base has moved past is not a descendant of the base"),
    ("empty-branch-called-equivalent",
     "    if ahead == 0:\n        return False",
     "    if ahead == 0:\n        return True",
     "an empty branch is not called patch-equivalent"),
    ("merge-commits-ignored",
     "    if int(merges) > 0:\n        return False\n",
     "",
     "git cherry skips the merge, so only the merge count refuses it"),
    ("cherry-plus-ignored",
     'return all(line.startswith("-") for line in cherry.splitlines())',
     "return True",
     "the collapsed patch matches neither commit"),
    ("touched-from-the-base-not-the-merge-base",
     "touched = changed_paths(repo, out.strip(), tip)",
     "touched = changed_paths(repo, base, tip)",
     "ahead, behind, differing paths"),
    ("differing-not-intersected",
     "len(touched & changed_paths(repo, base, tip))",
     "len(changed_paths(repo, base, tip))",
     "ahead, behind, differing paths"),
    ("renames-followed",
     '"--name-only", "-z", "--no-renames", "--no-ext-diff"',
     '"--name-only", "-z", "--no-ext-diff"',
     "the old path and the new one, though the config detects renames"),
    ("content-evidence-without-commits",
     "if ahead > 0 and differing == 0:",
     "if differing == 0:",
     "ancestry is the evidence"),
    ("no-merge-base-counted-as-zero",
     "    if rc != 0:\n        return None, None\n",
     "    if rc != 0:\n        return 0, 0\n",
     "no merge base means no path comparison, and it is said as null"),
    ("trailers-unread",
     'return sorted(keys)',
     'return []',
     "each trailer key once, sorted"),
    ("untracked-files-hidden-by-config",
     '"status", "--porcelain=v1", "--untracked-files=normal"',
     '"status", "--porcelain=v1"',
     "an untracked file counts though the config hides them"),
    ("index-refreshed",
     'GIT_PREFIX = ["git", "--no-optional-locks"]',
     'GIT_PREFIX = ["git"]',
     "refs and every index are as they were; the index is not refreshed"),
    ("missing-worktree-called-clean",
     '        return {"path": path, "clean": None, "changes": None}',
     '        return {"path": path, "clean": True, "changes": 0}',
     "the path is named and its state is unknown"),
    ("upstream-level-read-as-nothing",
     'track.strip("[]") or "synced"',
     'track.strip("[]") or "none"',
     "a branch level with its upstream"),
    ("upstream-none-invented",
     "    if upstream is None:\n        return None\n",
     "",
     "a branch that tracks nothing"),
    ("remote-head-ignored",
     'for name in (named, "main", "master"):',
     'for name in ("main", "master"):',
     "the remote's head names the base"),
    ("master-before-main",
     'for name in (named, "main", "master"):',
     'for name in (named, "master", "main"):',
     "main wins over master"),
    ("missing-base-accepted",
     '    if rc != 0:\n        raise Stop("NO-SUCH-BASE", "%s is not a commit in this repository" % given, 2)',
     '    if rc != 0:\n        return given, ""',
     "a missing base: exit 2, NO-SUCH-BASE, nothing on stdout"),
    ("missing-branch-accepted",
     '            if name not in heads:\n                raise Stop("NO-SUCH-BRANCH", "%s is not a local branch" % name, 2)\n',
     "",
     "a missing branch: exit 2, NO-SUCH-BRANCH, nothing on stdout"),
    ("base-accepted-as-a-branch",
     '            if name == base:\n                raise Stop("BASE-IS-THE-BRANCH", "%s is the base; name another branch" % name, 2)\n',
     "",
     "the base named as a branch: exit 2, BASE-IS-THE-BRANCH, nothing on stdout"),
    ("no-repository-accepted",
     '        if rc != 0:\n            raise Stop("NOT-A-REPO"',
     '        if False:\n            raise Stop("NOT-A-REPO"',
     "a folder that is no repository: exit 2, NOT-A-REPO, nothing on stdout"),
    ("names-sorted-when-given",
     "names = args.branches or sorted(n for n in heads if n != base)",
     "names = sorted(args.branches or [n for n in heads if n != base])",
     "names: those, in that order"),
    ("base-branch-listed",
     "sorted(n for n in heads if n != base)",
     "sorted(heads)",
     "no names: every branch but the base, by name"),
    ("forge-asked-without-request",
     "if with_request else None",
     "if True else None",
     "no forge call without --request"),
    ("only-open-requests-asked",
     '"--head", branch, "--state", "all"',
     '"--head", branch',
     "the forge was asked for the branch, every state"),
    ("request-state-unchecked",
     'any(r["state"] == "MERGED" and r["base_ref"] == forge_base',
     'any(r["base_ref"] == forge_base',
     "a merge into another branch is not a landing on the base"),
    ("request-base-unchecked",
     'and r["base_ref"] == forge_base and',
     "and",
     "a merge into another branch is not a landing on the base"),
    ("request-tip-containment-unchecked",
     'r["state"] == "MERGED" and r["base_ref"] == forge_base and r["tip_in_recorded_head"]',
     'r["state"] == "MERGED" and r["base_ref"] == forge_base',
     "an uncarried tip leaves no evidence"),
    ("missing-head-reads-false",
     "if local else None}",
     "if local else False}",
     "the object is missing, so the containment is unknown, not false"),
    ("gh-failure-read-as-no-requests",
     '        raise Stop("GH-FAILED", "gh pr list exited %d: %s" % (proc.returncode, detail[0] if detail else "no message"), 1)',
     "        return []",
     "a failing gh: exit 1, GH-FAILED, nothing on stdout"),
    ("gh-garbage-read-as-no-requests",
     '        raise Stop("GH-FAILED", "gh pr list printed no JSON", 1) from None',
     "        return []",
     "an answer that is not JSON: exit 1, GH-FAILED, nothing on stdout"),
    ("signature-lines-left-in-the-commit-list",
     '"log", "--no-show-signature", "--max-count=%d"',
     '"log", "--max-count=%d"',
     "a signed commit is read under a signature log config"),
    ("signature-lines-left-in-the-trailers",
     '["log", "--no-show-signature", "--format=%(trailers',
     '["log", "--format=%(trailers',
     "the trailers hold the trailer, not the signature line"),
    ("forge-base-name-not-stripped",
     "    return base if rc == 0 else base.split(\"/\", 1)[-1]",
     "    return base",
     "a request merged into main counts for origin/main"),
]


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def run_suite(script, scratch):
    env = {"PATH": "/usr/bin:/bin:" + os.path.dirname(sys.executable) + ":" + os.path.dirname(shutil.which("git")), "HOME": os.path.join(scratch, "home"),
           "TMPDIR": os.path.join(scratch, "tmp"), "BRANCH_STATE_SCRIPT": script}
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
    scratch = tempfile.mkdtemp(prefix="mutate-branch-state-")
    for d in ("home", "tmp"):
        os.makedirs(os.path.join(scratch, d))
    copy = os.path.join(scratch, "branch-state.py")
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
