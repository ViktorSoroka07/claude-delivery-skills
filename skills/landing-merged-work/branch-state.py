#!/usr/bin/env python3
"""Print what each local branch holds against a base branch, as one JSON object.

    branch-state.py [BRANCH ...] [--base BASE] [--repo DIR] [--request]

With no BRANCH, every local branch but the base, by name. BASE defaults to the branch
origin's HEAD names, then `main`, then `master`. The object opens with `base` and
`base_tip`, then `branches`, each with: `tip`; `ahead` and `behind` (commit counts
against the base) and `commits` (the newest 30 ahead, oldest first, with `commits_omitted`);
`base_is_ancestor` (the base could fast-forward to it) and `ancestor_of_base` (the
reachability test, which reads false for every squash-merged branch); `patch_equivalent`
(every commit ahead has its patch on the base); `paths_touched` (paths changed since
the merge base) and `paths_differing` (of those, the paths whose content still differs
from the base's tip; null for both where the histories share no commit);
`landed_evidence`, the ways the work is shown to be on the base, which an empty list
leaves unshown, never disproved; `trailers` (the trailer keys on the commits ahead);
`worktree` (null, or its path and whether it is `clean`, with the count of `changes`,
untracked files included; both null where its folder is gone) and `upstream` (null, or
its name and `state`: synced, `ahead N`, `behind N`, both, or gone), read from local
refs. `--request` adds `request` to each branch: the forge's pull requests from that
branch, each with its recorded head, whether that object is in this clone, and whether
the branch's tip is inside it; fetch `pull/N/head` when it is not. It asks `gh` and
reads whatever host the clone's remote names.

The run never changes the repository: no fetch, no index refresh, no lock. Exit status:
0 with the object printed; 1 when git or gh could not be read; 2 on a refusal before
any read. The reason is on stderr as `NAME message`, with nothing on stdout.
"""

import argparse
import json
import os
import subprocess
import sys

GIT_TIMEOUT = 120
GH_TIMEOUT = 60
COMMITS_SHOWN = 30
REQUESTS_LISTED = 30
GIT_ENV = dict(os.environ, LC_ALL="C")
GH_ENV = {k: v for k, v in os.environ.items() if k not in ("CLICOLOR_FORCE", "GH_FORCE_TTY")}
# Without it `status` refreshes the index of the worktree it reads.
GIT_PREFIX = ["git", "--no-optional-locks"]


class Stop(Exception):
    def __init__(self, name, message, code):
        super().__init__(message)
        self.name = name
        self.message = message
        self.code = code


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Stop("BAD-ARGS", message, 2)


def git(repo, args, ok=(0,)):
    try:
        proc = subprocess.run(GIT_PREFIX + ["-C", repo] + args, capture_output=True, env=GIT_ENV, timeout=GIT_TIMEOUT)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise Stop("GIT-FAILED", "git %s: %s" % (args[0], e), 1) from None
    if proc.returncode not in ok:
        detail = proc.stderr.decode("utf-8", "replace").strip().splitlines()
        raise Stop("GIT-FAILED", "git %s exited %d: %s" % (" ".join(args[:2]), proc.returncode,
                                                         detail[0] if detail else "no message"), 1)
    return proc.returncode, proc.stdout.decode("utf-8", "replace")


def gh_requests(repo, branch):
    try:
        proc = subprocess.run(["gh", "pr", "list", "--head", branch, "--state", "all", "--json",
                               "number,state,headRefOid,baseRefName,url", "--limit", str(REQUESTS_LISTED)],
                              capture_output=True, env=GH_ENV, cwd=repo, timeout=GH_TIMEOUT)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise Stop("GH-FAILED", "gh pr list: %s" % e, 1) from None
    if proc.returncode != 0:
        detail = proc.stderr.decode("utf-8", "replace").strip().splitlines()
        raise Stop("GH-FAILED", "gh pr list exited %d: %s" % (proc.returncode, detail[0] if detail else "no message"), 1)
    try:
        rows = json.loads(proc.stdout.decode("utf-8"))
    except ValueError:
        raise Stop("GH-FAILED", "gh pr list printed no JSON", 1) from None
    if not isinstance(rows, list):
        raise Stop("GH-FAILED", "gh pr list printed no list", 1)
    return rows


def refs_of_heads(repo):
    """name -> (tip, upstream name or None, upstream track text), for every local branch."""
    _, out = git(repo, ["for-each-ref", "--format=%(refname)%00%(objectname)%00%(upstream:short)%00%(upstream:track)", "refs/heads"])
    heads = {}
    for line in out.splitlines():
        ref, tip, upstream, track = line.split("\0")
        heads[ref[len("refs/heads/"):]] = (tip, upstream or None, track)
    return heads


def default_base(repo, heads):
    rc, out = git(repo, ["symbolic-ref", "-q", "--short", "refs/remotes/origin/HEAD"], ok=(0, 1))
    named = out.strip().split("/", 1)[-1] if rc == 0 and out.strip() else None
    for name in (named, "main", "master"):
        if name and name in heads:
            return name
    raise Stop("NO-SUCH-BASE", "no base branch found (origin's HEAD, main, master); pass --base", 2)


def resolve_base(repo, heads, given):
    if not given:
        given = default_base(repo, heads)
    rc, out = git(repo, ["rev-parse", "--verify", "-q", given + "^{commit}"], ok=(0, 1, 128))
    if rc != 0:
        raise Stop("NO-SUCH-BASE", "%s is not a commit in this repository" % given, 2)
    return given, out.strip()


def worktrees(repo):
    """branch name -> worktree path, for every worktree that has a branch checked out."""
    _, out = git(repo, ["worktree", "list", "--porcelain"])
    found = {}
    for block in out.split("\n\n"):
        path = branch = None
        for line in block.splitlines():
            if line.startswith("worktree "):
                path = line[len("worktree "):]
            elif line.startswith("branch refs/heads/"):
                branch = line[len("branch refs/heads/"):]
        if path and branch:
            found[branch] = path
    return found


def worktree_state(path):
    if not os.path.isdir(path):
        return {"path": path, "clean": None, "changes": None}
    _, out = git(path, ["status", "--porcelain=v1", "--untracked-files=normal"])
    changes = len(out.splitlines())
    return {"path": path, "clean": changes == 0, "changes": changes}


def upstream_state(upstream, track):
    if upstream is None:
        return None
    return {"name": upstream, "state": track.strip("[]") or "synced"}


def is_ancestor(repo, older, newer):
    rc, _ = git(repo, ["merge-base", "--is-ancestor", older, newer], ok=(0, 1))
    return rc == 0


def changed_paths(repo, old, new):
    _, out = git(repo, ["diff", "--name-only", "-z", "--no-renames", "--no-ext-diff", old, new])
    return set(p for p in out.split("\0") if p)


def trailer_keys(repo, span):
    _, out = git(repo, ["log", "--no-show-signature", "--format=%(trailers:only,keyonly,separator=%x1f)%x1e", span])
    keys = set()
    for record in out.split("\x1e"):
        keys.update(k.strip() for k in record.split("\x1f") if k.strip())
    return sorted(keys)


def patch_equivalent(repo, base, tip, ahead, span):
    if ahead == 0:
        return False
    _, merges = git(repo, ["rev-list", "--count", "--merges", span])
    if int(merges) > 0:
        return False
    _, cherry = git(repo, ["cherry", base, tip])
    return all(line.startswith("-") for line in cherry.splitlines())


def paths_against(repo, base, tip):
    rc, out = git(repo, ["merge-base", base, tip], ok=(0, 1))
    if rc != 0:
        return None, None
    touched = changed_paths(repo, out.strip(), tip)
    return len(touched), len(touched & changed_paths(repo, base, tip))


def forge_base_name(repo, base):
    """The name the forge knows the base by: a local branch is itself, a remote-tracking ref loses its remote."""
    rc, _ = git(repo, ["show-ref", "--verify", "-q", "refs/heads/" + base], ok=(0, 1))
    return base if rc == 0 else base.split("/", 1)[-1]


def request_state(repo, base, name, tip):
    found = []
    for row in gh_requests(repo, name):
        recorded = row["headRefOid"]
        rc, _ = git(repo, ["cat-file", "-e", recorded + "^{commit}"], ok=(0, 1, 128))
        local = rc == 0
        found.append({"number": row["number"], "state": row["state"], "url": row["url"], "base_ref": row["baseRefName"],
                      "recorded_head": recorded, "recorded_head_local": local,
                      "tip_in_recorded_head": is_ancestor(repo, tip, recorded) if local else None})
    return {"read": True, "found": found}


def survey(repo, base, base_tip, heads, name, with_request, forge_base):
    tip, upstream, track = heads[name]
    span = "%s..%s" % (base, tip)
    _, counts = git(repo, ["rev-list", "--left-right", "--count", "%s...%s" % (base, tip)])
    behind, ahead = (int(n) for n in counts.split())
    _, log = git(repo, ["log", "--no-show-signature", "--max-count=%d" % COMMITS_SHOWN, "--reverse", "--format=%H%x1f%s", span])
    commits = [{"sha": sha, "subject": subject} for sha, subject in (line.split("\x1f", 1) for line in log.splitlines())]
    ancestor = is_ancestor(repo, tip, base)
    equivalent = patch_equivalent(repo, base, tip, ahead, span)
    touched, differing = paths_against(repo, base, tip)
    request = request_state(repo, base, name, tip) if with_request else None
    evidence = []
    if ancestor:
        evidence.append("ancestor-of-base")
    if equivalent:
        evidence.append("patch-equivalent")
    if ahead > 0 and differing == 0:
        evidence.append("content-on-base")
    if request and any(r["state"] == "MERGED" and r["base_ref"] == forge_base and r["tip_in_recorded_head"]
                       for r in request["found"]):
        evidence.append("request-merged")
    row = {"name": name, "tip": tip, "ahead": ahead, "behind": behind, "commits": commits,
           "commits_omitted": ahead - len(commits), "base_is_ancestor": is_ancestor(repo, base, tip),
           "ancestor_of_base": ancestor, "patch_equivalent": equivalent, "paths_touched": touched,
           "paths_differing": differing, "landed_evidence": evidence, "trailers": trailer_keys(repo, span)}
    row["worktree"] = None
    row["upstream"] = upstream_state(upstream, track)
    if request:
        row["request"] = request
    return row


def main(argv):
    parser = Parser(description="Print what each local branch holds against a base branch, as JSON.")
    parser.add_argument("branches", nargs="*")
    parser.add_argument("--base")
    parser.add_argument("--repo", default=".")
    parser.add_argument("--request", action="store_true")
    try:
        args = parser.parse_args(argv)
        repo = args.repo
        rc, _ = git(repo, ["rev-parse", "--git-dir"], ok=(0, 128))
        if rc != 0:
            raise Stop("NOT-A-REPO", "%s is not inside a git repository" % os.path.abspath(repo), 2)
        heads = refs_of_heads(repo)
        base, base_tip = resolve_base(repo, heads, args.base)
        for name in args.branches:
            if name not in heads:
                raise Stop("NO-SUCH-BRANCH", "%s is not a local branch" % name, 2)
            if name == base:
                raise Stop("BASE-IS-THE-BRANCH", "%s is the base; name another branch" % name, 2)
        names = args.branches or sorted(n for n in heads if n != base)
        forge_base = forge_base_name(repo, base)
        checked_out = worktrees(repo)
        rows = []
        for name in names:
            row = survey(repo, base, base_tip, heads, name, args.request, forge_base)
            if name in checked_out:
                row["worktree"] = worktree_state(checked_out[name])
            rows.append(row)
    except Stop as stop:
        sys.stderr.write("%s %s\n" % (stop.name, " ".join(stop.message.split())))
        return stop.code
    print(json.dumps({"base": base, "base_tip": base_tip, "branches": rows}, indent=1))
    return 0


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.exit(main(sys.argv[1:]))
