#!/usr/bin/env python3
"""PostToolUse hook (Bash): warn when a command lands a branch on its target.

Companion to the landing-merged-work skill: the skill owns the close-out, this
fires at the moment the work lands, whichever way it happened - a merge through
one of the three forge CLIs, or a local merge that moved the default branch. The
moment has no other trigger: the finishing skill hands off while the request is
still open, and the landing usually happens in a later session.

A local merge is judged by what the repository recorded, not by the command's
text or exit status: an exit status is the last command's of a pipe or list, so
a merge that stopped on a conflict or a fatal error reads as success, a landing
followed by a failing step reads as failure, and a checkout after the merge
leaves HEAD off the branch that moved. The default branch's reflog says whether
a merge moved it while the command ran, and the commits it brought in; where
each of those was already in the branch's upstream when the command began, or
reached it by a fetch while the command ran, the merge is a sync, not a
landing. A squash stages a landing without recording one, so it is read from
the message git leaves for the commit that finishes it and from the index. A
merge in a repository that keeps no reflog for the branch is never read as
landed.

Warn-only by design, and fails open on any error - a broken backstop must not
disturb a merge that already succeeded.
"""
import datetime
import itertools
import json
import os
import re
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shell_text import ARG, CD_ANCHOR, ENDS_COMMAND, blank, expanded, git_verb, target_dir  # noqa: E402
from transcript import LOOK, events_last_first  # noqa: E402

# Matched against the command with quoted spans and heredoc bodies blanked:
# both carry message text, and message text names merges without running
# them. The trailing guard on `merge` keeps the plumbing commands
# (merge-base, merge-tree) out.
FORGE_MERGE = re.compile(
    r"\bgh\b[^|;&]*\bpr\b[^|;&]*\bmerge(?![-\w])"
    r"|\bglab\b[^|;&]*\bmr\b[^|;&]*\bmerge(?![-\w])"
    r"|\baz\b[^|;&]*\brepos\b[^|;&]*\bpr\b[^|;&]*--status\s+completed\b"
)
# A commit is read too: a merge stopped by a conflict, or run with
# --no-commit, lands when the commit that finishes it runs.
LOCAL_ACT = git_verb("(?P<verb>merge|commit)")
# A forge merge's own flags: help prints, and arming auto-merge lands nothing
# until checks pass, which the CLI reports in its output when it merges at once.
# A repository with a merge queue only queues even a plain merge.
FORGE_INERT = re.compile(r"--help\b|\s-h\b")
FORGE_ARMS = re.compile(r"--(?:auto|disable-auto|auto-merge|when-pipeline-succeeds)\b")
FORGE_MERGED = re.compile(r"\bMerged\b|\band merged\b")
FORGE_QUEUED = re.compile(r"\bmerge queue\b")
SIMPLE_END = re.compile(r"[;&|\n)]")
MOVES = re.compile(r"(?<![\w./-])(?:cd|pushd|popd)(?![\w./-])")
# A merge's reflog entry names what was merged as the command typed it, and
# says whether it fast-forwarded; a commit that finishes a stopped merge is
# recorded as one, whatever its message names.
MERGED = re.compile(r"merge (?P<names>[^:]+): (?P<how>.*)")
FETCHED = re.compile(r"(?P<sha>[0-9a-f]{40,64})\t\t(?:branch '(?P<name>[^']+)' of )?")
SLACK = 2  # seconds: a reflog stamp is whole seconds, and the hook starts after the command ends
COMMIT = frozenset()  # what given_words returns for a commit, told apart by identity

ADVICE = (
    "landing-merged-work backstop: this command lands a branch on its target, or stages the "
    "squash whose commit lands it, and the close-out has no other trigger. Run it now - after "
    "that commit, where one is still to make - rather than at the end of the session: "
    "confirm the local tip is contained in the request's recorded head (ancestry commands "
    "report every squash-merge as unmerged), sweep the branch and any worktree this tooling "
    "created - announcing each deleted tip SHA with the command that restores it - prune the "
    "memory entries and plan docs that name the branch, and close the tracker item where it "
    "is yours, asking for any effort figures rather than inferring them. Call the Skill tool "
    "with landing-merged-work for the full procedure.\n"
)


def git(args, cwd):
    try:
        out = subprocess.run(["git", "-c", "log.showSignature=false", *args], cwd=cwd, capture_output=True, text=True, timeout=5)
    except Exception:
        return ""
    return out.stdout.strip() if out.returncode == 0 else ""


def ok(args, repo):
    try:
        return subprocess.run(["git", *args], cwd=repo, capture_output=True, timeout=5).returncode == 0
    except Exception:
        return False


def holds(repo, commit, tip):
    return ok(["merge-base", "--is-ancestor", commit, tip], repo)


def exists(repo, branch):
    return bool(git(["rev-parse", "--verify", "-q", "refs/heads/" + branch], repo))


def default_branches(repo):
    """The branch the repo integrates into: origin's HEAD where it names a
    branch that exists here, else main, master or the configured initial
    branch, whichever exist. A remote renamed its default since the clone
    leaves origin's HEAD naming a branch that is gone."""
    ref = git(["symbolic-ref", "--short", "refs/remotes/origin/HEAD"], repo)
    if "/" in ref and exists(repo, ref.split("/", 1)[1]):
        return [ref.split("/", 1)[1]]
    names = ("main", "master", git(["config", "init.defaultBranch"], repo))
    return [b for b in dict.fromkeys(names) if b and exists(repo, b)]


def reflog(repo, ref):
    """The recorded moves of `ref`, newest first: (commit, epoch second,
    subject)."""
    moves = []
    for entry in git(["log", "-g", "-n", "30", "--date=unix", "--format=%H%x09%gd%x09%gs", ref], repo).splitlines():
        sha, selector, subject = (entry.split("\t", 2) + ["", ""])[:3]
        try:
            moves.append((sha, int(selector.rsplit("@{", 1)[1].rstrip("}")), subject))
        except (IndexError, ValueError):
            continue
    return moves


def fetched_heads(repo):
    """What the last fetch left to merge: each commit FETCH_HEAD holds, with
    the branch it was fetched as (None for a tag or other ref). A merge of
    FETCH_HEAD records the commit, not the name."""
    path = git(["rev-parse", "--git-path", "FETCH_HEAD"], repo)
    try:
        with open(os.path.join(repo, path)) as fh:
            lines = fh.read().splitlines()
    except OSError:
        return {}
    return {m.group("sha"): m.group("name") for m in map(FETCHED.match, lines) if m}


def upstream_tips(repo, branch, since, fetched=False):
    """Where the branch's upstream stood while the command ran: its
    configured upstream and the same branch on any remote, each as it was
    when the command began and wherever a fetch moved it since, plus, for a
    merge of FETCH_HEAD (`fetched`), what a fetch of the branch left there. A
    push moves them too, but only to what the branch already held, so a push
    after a landing does not make it a sync; nor does a fetch after it, which
    rewrites FETCH_HEAD with the pushed tip."""
    refs = {r for r in git(["for-each-ref", "--format=%(refname)", "refs/remotes/"], repo).split() if r.split("/", 3)[3:] == [branch]}
    refs.add(git(["rev-parse", "--symbolic-full-name", branch + "@{upstream}"], repo))
    tips = {sha for sha, name in fetched_heads(repo).items() if name == branch} if fetched else set()
    for ref in filter(None, refs):
        moves = reflog(repo, ref)
        before = [sha for sha, moved, _ in moves if moved < since]
        tips.update(before[:1] or ([] if moves else [git(["rev-parse", ref], repo)]))
        tips.update(sha for sha, moved, subject in moves if moved >= since and not subject.startswith("update by push"))
    tips.discard("")
    return tips


def brought_in(repo, sha, fast_forward):
    """The commits a move of the branch to `sha` brought in: the new tip for a
    fast-forward, else the merge commit's other parents."""
    if fast_forward:
        return [sha]
    return git(["rev-list", "--parents", "-n", "1", sha], repo).split()[2:] or [sha]


def moved_here(repo, sha, since, subject):
    """The worktree the act ran in recorded the same move of its HEAD while
    the command ran. HEAD's reflog is the worktree's own, so another session
    finishing a merge on the same branch from another worktree never shows in
    it, and a worktree merely checked out at that commit records another
    act."""
    return (sha, subject) in {(s, subj) for s, moved, subj in reflog(repo, "HEAD") if moved >= since}


def landed_in(repo, since, given, acts=1, squashed=False, own=True):
    """A merge this command ran moved the repo's default branch at or after
    `since`, bringing in something its upstream did not already hold. Another
    session may land on the same branch while the command runs, so an entry
    counts only where the act could have written it: a merge entry where the
    merge was given the name it records, or FETCH_HEAD where it records a
    fetched commit; any other entry - one for a merge given a word that cannot
    be read here, a commit finishing a merge, the commit after a squash - only
    where the act's own worktree (`own`) recorded the same move, and the last
    two only for a commit or a merge's --continue among the `acts` newest
    moves, one for each merge and commit the command runs. A squash that left
    its message and staged changes on the default branch has staged a
    landing whose commit is the only step left."""
    if given not in (None, COMMIT) and "--squash" in given:
        msg = git(["rev-parse", "--git-path", "SQUASH_MSG"], repo)
        try:
            staged = os.path.getmtime(os.path.join(repo, msg)) >= since
        except OSError:
            staged = False
        staged = staged and not ok(["diff", "--cached", "--quiet"], repo)
        return staged and git(["symbolic-ref", "--short", "HEAD"], repo) in default_branches(repo)
    fetched = bool(given) and "FETCH_HEAD" in given
    if fetched:
        given = given | set(fetched_heads(repo))
    finishes = given is COMMIT or "--continue" in (given or ())
    for branch in default_branches(repo):
        tips = None
        for newest, (sha, moved, subject) in enumerate(reflog(repo, "refs/heads/" + branch)):
            if moved < since:
                continue
            merged = MERGED.match(subject)
            if merged and given is not COMMIT:
                if given is None and not (own and moved_here(repo, sha, since, subject)):
                    continue
                if given is not None and not given & set(merged.group("names").split()):
                    continue
                commits = brought_in(repo, sha, merged.group("how") == "Fast-forward")
            elif finishes and own and newest < acts and subject.startswith("commit (merge): ") and moved_here(repo, sha, since, subject):
                commits = brought_in(repo, sha, False)
            elif squashed and given is COMMIT and own and newest < acts and subject.startswith("commit: ") and moved_here(repo, sha, since, subject):
                return True
            else:
                continue
            tips = upstream_tips(repo, branch, since, fetched) if tips is None else tips
            if not all(any(holds(repo, c, t) for t in tips) for c in commits):
                return True
    return False


def given_words(command, stripped, act):
    """The words an act was given, up to the end of its simple command, each
    as the shell would pass it where the command itself assigned what it
    names; None where a word holds a name or substitution it does not."""
    if act.group("verb") == "commit":
        return COMMIT
    words, pos = set(), act.end()
    while not ENDS_COMMAND.match(command, pos):
        word = ARG.match(command, pos)
        if not word:
            break
        value = next((g for g in word.groups() if g is not None), "")
        value = expanded(command, stripped, value, act.start())
        if "$" in value or "`" in value:
            return None
        words.add("@{-1}" if value == "-" else value)
        pos = word.end()
    return words


def call_record(payload):
    """Where and when the call started, each None where the transcript does
    not say. The hook runs after the command, in whatever directory the
    command left the shell. The record of the call carries the directory its
    message began in, which is the call's own unless an earlier call of the
    same message moved the shell; that call's result, written after the
    record, carries where it left it. The record's stamp is when the call was
    issued, at or before the command began. A subagent's calls are recorded in
    its own file beside the session's."""
    try:
        path = payload["transcript_path"]
        if payload.get("agent_id"):
            path = os.path.join(os.path.splitext(path)[0], "subagents", "agent-%s.jsonl" % payload["agent_id"])
        call = payload["tool_use_id"]
        earlier = None
        for event in itertools.islice(events_last_first(path), LOOK):
            content = (event.get("message") or {}).get("content")
            items = [c for c in content if isinstance(c, dict)] if isinstance(content, list) else []
            if any(c.get("id") == call for c in items):
                return earlier or event.get("cwd") or None, stamp(event.get("timestamp"))
            if earlier is None and any(c.get("type") == "tool_result" and c.get("tool_use_id") != call for c in items):
                earlier = event.get("cwd")
    except Exception:
        pass
    return None, None


def stamp(iso):
    try:
        return datetime.datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp()
    except Exception:
        return None


def started_at(payload, record):
    """The epoch second the command began, None where nothing says: the run's
    own duration where the payload carries it, else the call's record."""
    duration = payload.get("duration_ms")
    if isinstance(duration, (int, float)) and not isinstance(duration, bool) and duration > 0:
        return time.time() - duration / 1000.0
    return record()[1]


def merged_in(command, stripped, merge, start):
    """The repository a local merge ran in, None where it cannot be told. A
    directory change the shared reader does not follow (a subshell's, pushd's)
    could have taken the merge anywhere; a relative path is read from the
    directory the command started in, which is the hook's own only when nothing
    in the command changed directory."""
    before = stripped[: merge.start()]
    if len(MOVES.findall(before)) > len(CD_ANCHOR.findall(before)):
        return None
    if start is not None:
        os.chdir(start)
    where = target_dir(command, stripped, merge)
    if where == "" or (start is None and not (where and os.path.isabs(where))):
        return None
    return where or os.getcwd()


def lands_locally(command, stripped, payload):
    merges = list(LOCAL_ACT.finditer(stripped))
    if not merges:
        return False
    cache = []

    def record():
        if not cache:
            cache.append(call_record(payload))
        return cache[0]

    began = started_at(payload, record)
    if began is None:
        return False
    start = record()[0] if MOVES.search(stripped) else os.getcwd()
    if start is not None and not os.path.isdir(start):
        start = None
    acts = [(merge, given_words(command, stripped, merge)) for merge in merges]
    squashed = any(g not in (None, COMMIT) and "--squash" in g for _, g in acts)
    since = int(began) - SLACK
    for merge, given in acts:
        repo = merged_in(command, stripped, merge, start)
        if repo and landed_in(repo, since, given, len(acts), squashed):
            return True
        if not repo and given not in (None, COMMIT):
            # A directory the command moved to where this reader cannot follow
            # is often a worktree of the repository the command started in,
            # whose branches and their reflogs all its worktrees share; the
            # name the merge was given keeps another repository's entries out.
            for where in dict.fromkeys(d for d in (start, os.getcwd()) if d):
                if landed_in(where, since, given, len(acts), own=False):
                    return True
    return False


def failed(payload):
    if payload.get("hook_event_name") == "PostToolUseFailure" or payload.get("is_interrupt"):
        return True
    response = payload.get("tool_response")
    if not isinstance(response, dict):
        return False
    return bool(response.get("is_error") or response.get("interrupted"))


def output(payload):
    response = payload.get("tool_response")
    if isinstance(response, dict):
        return "%s\n%s" % (response.get("stdout") or "", response.get("stderr") or "")
    return response if isinstance(response, str) else ""


def lands_on_forge(stripped, payload):
    """A forge CLI merged a request. Only its text says so, and a call that
    failed merged nothing; a merge that only armed auto-merge, or joined a
    merge queue, lands later or never, unless the CLI says it merged at once."""
    if failed(payload) or FORGE_QUEUED.search(output(payload)):
        return False
    for match in FORGE_MERGE.finditer(stripped):
        end = SIMPLE_END.search(stripped, match.end())
        own = stripped[match.start(): end.start() if end else len(stripped)]
        if FORGE_INERT.search(own):
            continue
        if not FORGE_ARMS.search(own) or FORGE_MERGED.search(output(payload)):
            return True
    return False


def main():
    try:
        payload = json.load(sys.stdin)
    except Exception:
        return 0
    if payload.get("tool_name") != "Bash":
        return 0
    command = (payload.get("tool_input", {}) or {}).get("command", "") or ""
    _, stripped = blank(command)
    try:
        landed = lands_on_forge(stripped, payload) or lands_locally(command, stripped, payload)
    except Exception:
        return 0
    if not landed:
        return 0
    sys.stderr.write(ADVICE)
    return 2  # PostToolUse and PostToolUseFailure: exit 2 surfaces stderr to the model, non-blocking


if __name__ == "__main__":
    sys.exit(main())
