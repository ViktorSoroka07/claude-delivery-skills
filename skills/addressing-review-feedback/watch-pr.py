#!/usr/bin/env python3
"""Watch a pull request after a round's push; end on the first event a session would act on.

    watch-pr.py REQUEST [--repo OWNER/NAME] [--timeout SECONDS] [--interval SECONDS]
                [--ignore-check NAME ...] [--self LOGIN] [--state FILE] [--reset]
    watch-pr.py --print-exit-vocab

REQUEST is a number or a github.com pull request URL. A watch's first poll also
reads the review threads and the merge state, and ends the wait at once on what
already waits on the session: an unresolved thread whose last comment, already
on the request, is another author's, or a BLOCKED merge with every check
finished; each is reported once. The last line printed is
`EXIT <NAME> ...`; the lines above it say what is new. Exit status: 0 when an
event or the time bound ended the wait, 1 when the forge could not be read,
2 on a refusal: of the arguments, or of a run nobody will hear end.

Start it as the shell tool's background task, so its exit wakes the session; a
run started with `&` inside a call that returns is handed to the system's first
process, and it ends on DETACHED before its next read, since its exit would
reach no one.
"""

import argparse
import collections
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import time

EXITS = ("CLOSED", "HEAD-MOVED", "DEQUEUED", "CHECK-FAILED", "COMMENT", "ACTIONABLE-AT-START", "CHECKS-DONE",
         "TIMEOUT", "UNREADABLE", "UNSUPPORTED-FORGE", "BAD-REQUEST", "STATE-UNREADABLE", "DETACHED")
EVENTS = EXITS[:7]
CLOSE_OUT = " merged; its close-out is due now: call the Skill tool with landing-merged-work"
MERGE_WAIT = (" not merged yet; to wait for the merge, run this same watch again without --reset: it ends on the "
              "merge and on a removal from the merge queue while it runs, which a loop on the merged state sleeps "
              "through")
REMOVAL_SETTLE_SECONDS = 30
UNSETTLED = ("NOTE the last poll showed the request open and out of the merge queue: a removal, or a merge the forge "
             "does not show yet; run this same watch again without --reset, which settles it once the request has been "
             "out for %d seconds" % REMOVAL_SETTLE_SECONDS)

SCHEMA = 1
FIRST_PROCESSES = ("launchd", "init", "systemd")
WRAPPERS = ("timeout", "gtimeout", "nohup", "env", "sh", "bash", "zsh", "dash")
MAX_WRAPPERS = 4
READ_RETRIES = 3
GH_TIMEOUT = 60
SSH_TIMEOUT = 5
GITHUB_SSH_HOSTS = ("github.com", "ssh.github.com")
SSH_WORD = r"[A-Za-z0-9_][A-Za-z0-9._-]*"
SSH_ADDRESS = re.compile(
    r"^(?:ssh://(?P<url>(?:{word}@)?{word})(?::(?P<port>\d+))?/|(?P<scp>(?:{word}@)?{word}):(?!//|:))"
    r"/*(?P<owner>[^/]+)/(?P<name>[^/]+?)(?:\.git)?/*$".format(word=SSH_WORD))
# A forced colour turns gh's answer into escape sequences, and with no GH_HOST gh takes the host its
# configuration holds, which need not be github.com.
CHILD_ENV = {k: v for k, v in os.environ.items() if k not in ("CLICOLOR_FORCE", "GH_FORCE_TTY")}
CHILD_ENV["GH_HOST"] = "github.com"
SURFACES = (
    ("review_comments", "review comment", "repos/%s/%s/pulls/%d/comments"),
    ("reviews", "review", "repos/%s/%s/pulls/%d/reviews"),
    ("issue_comments", "request comment", "repos/%s/%s/issues/%d/comments"),
)
FAILED_RUNS = ("FAILURE", "TIMED_OUT", "STARTUP_FAILURE")
FAILED_STATUSES = ("FAILURE", "ERROR")
PENDING_STATUSES = ("PENDING", "EXPECTED")

QUERY = (
    "query($owner: String!, $name: String!, $number: Int!, $after: String) { "
    "repository(owner: $owner, name: $name) { pullRequest(number: $number) { "
    "state headRefOid isInMergeQueue "
    "commits(last: 1) { nodes { commit { statusCheckRollup { "
    "contexts(first: 100, after: $after) { pageInfo { hasNextPage endCursor } nodes { __typename "
    "... on CheckRun { name status conclusion } ... on StatusContext { context state } } } } } } } } } }"
)
THREADS_QUERY = (
    "query($owner: String!, $name: String!, $number: Int!, $after: String) { viewer { login } "
    "repository(owner: $owner, name: $name) { pullRequest(number: $number) { mergeStateStatus "
    "reviewThreads(first: 100, after: $after) { pageInfo { hasNextPage endCursor } nodes { "
    "id isResolved isOutdated path line originalLine "
    "comments(last: 1) { totalCount nodes { fullDatabaseId author { login } } } } } } } }"
)


class Stop(Exception):
    def __init__(self, name, message, code):
        super().__init__(message)
        self.name = name
        self.message = message
        self.code = code
        self.fatal = False


def unreadable(message, fatal=False):
    stop = Stop("UNREADABLE", message, 1)
    stop.fatal = fatal
    return stop


# --- the request ---------------------------------------------------------------


def ssh_hostname(destination, port):
    """The lowercased host name ssh would connect to, None where it cannot say; `-G` opens no connection."""
    argv = ["ssh", "-G"] + (["-p", port] if port else []) + ["--", destination, "git-upload-pack"]
    try:
        out = subprocess.run(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                             timeout=SSH_TIMEOUT).stdout
    except (OSError, subprocess.TimeoutExpired):
        return None
    found = re.search(r"(?m)^hostname (\S+)", out.decode("utf-8", "replace"))
    return found.group(1).lower() if found else None


def remote_repo(url):
    """(owner, name) of a remote URL that names github.com, in any spelling or through an ssh alias, else None."""
    url = url.strip()
    match = re.match(r"^(?:https?://(?:[^@/]+@)?|ssh://(?:[^@/]+@)?|[^@/]+@)github\.com[:/]+"
                     r"([^/]+)/([^/]+?)(?:\.git)?/*$", url, re.I)
    if match:
        return match.group(1), match.group(2)
    match = SSH_ADDRESS.match(url)
    if match and ssh_hostname(match.group("url") or match.group("scp"), match.group("port")) in GITHUB_SSH_HOSTS:
        return match.group("owner"), match.group("name")
    return None


def resolve_request(args):
    target = args.request.strip()
    url = re.match(r"^https?://([^/]+)/([^/]+)/([^/]+)/pull/(\d+)(?:[/?#].*)?$", target)
    if url:
        if url.group(1).lower() != "github.com":
            raise Stop("UNSUPPORTED-FORGE", "only github.com requests are watched, not %s" % url.group(1), 2)
        return url.group(2), url.group(3), int(url.group(4))
    if not re.match(r"^\d+$", target):
        raise Stop("BAD-REQUEST", "the request is a number or a github.com pull request URL, "
                   "not %r" % target, 2)
    if args.repo:
        parts = args.repo.split("/")
        if len(parts) != 2 or not all(parts):
            raise Stop("BAD-REQUEST", "--repo is OWNER/NAME, not %r" % args.repo, 2)
        return parts[0], parts[1], int(target)
    proc = subprocess.run(["git", "remote", "get-url", "origin"], capture_output=True)
    remote = proc.stdout.decode("utf-8", "replace").strip()
    if proc.returncode != 0 or not remote:
        raise Stop("BAD-REQUEST", "no origin remote to read the repository from; pass --repo OWNER/NAME", 2)
    repo = remote_repo(remote)
    if repo is None:
        raise Stop("UNSUPPORTED-FORGE", "origin was not read as a github.com address, and only GitHub is "
                   "watched; for a github.com request pass its URL or --repo OWNER/NAME", 2)
    return repo[0], repo[1], int(target)


# --- the forge -----------------------------------------------------------------


class Gh:
    def __init__(self, retry_pause, deadline):
        self.retry_pause = retry_pause
        self.deadline = deadline

    def api(self, argv):
        """The parsed JSON `gh api` prints, read up to READ_RETRIES times."""
        failure = ""
        for attempt in range(READ_RETRIES):
            left = self.deadline - time.monotonic()
            if attempt:
                if left <= 0:
                    break
                time.sleep(self.retry_pause)
            patience = min(GH_TIMEOUT, max(left, 1))
            try:
                proc = subprocess.run(["gh", "api"] + argv, capture_output=True, timeout=patience, env=CHILD_ENV)
            except subprocess.TimeoutExpired:
                failure = "no answer within %ds" % patience
                continue
            except OSError as e:
                raise unreadable("gh cannot be run: %s" % e, fatal=True) from e
            err = proc.stderr.decode("utf-8", "replace").strip()
            if proc.returncode == 0:
                try:
                    return json.loads(proc.stdout.decode("utf-8", "replace"))
                except ValueError:
                    failure = "gh printed something that is not JSON"
                    continue
            failure = err or "gh exited %d" % proc.returncode
            if re.search(r"HTTP 40[14]|gh auth login|authentication|Could not resolve", err):
                hint = " (check gh auth status)" if re.search(r"HTTP 401|gh auth login", err) else ""
                raise unreadable(failure + hint, fatal=True)
        raise unreadable(failure)

    def login(self):
        try:
            data = self.api(["user"])
        except Stop as stop:
            stop.message += " (pass --self LOGIN to skip reading the user)"
            raise
        if not isinstance(data, dict) or not isinstance(data.get("login"), str):
            raise unreadable("the authenticated user has no login; pass --self LOGIN", fatal=True)
        return data["login"]

    def listing(self, template, owner, name, number):
        items = []
        page = 1
        while True:
            data = self.api(["%s?per_page=100&page=%d" % (template % (owner, name, number), page)])
            if not isinstance(data, list):
                raise unreadable("%s is not a list" % (template % (owner, name, number)))
            items += data
            if len(data) < 100:
                return items
            page += 1

    def request_state(self, owner, name, number):
        """(state, head, in_queue, checks) with checks a list of (name, "pending"|"failed"|"done")."""
        checks = []
        after = None
        state = None
        while True:
            argv = ["graphql", "-f", "query=" + QUERY, "-f", "owner=" + owner, "-f", "name=" + name,
                    "-F", "number=%d" % number]
            if after:
                argv += ["-f", "after=" + after]
            data = self.api(argv)
            try:
                pull = data["data"]["repository"]["pullRequest"]
                if state is None:
                    state = (pull["state"], pull["headRefOid"], bool(pull["isInMergeQueue"]))
                nodes = pull["commits"]["nodes"]
                rollup = nodes[0]["commit"]["statusCheckRollup"] if nodes else None
            except (KeyError, IndexError, TypeError) as e:
                raise unreadable("the request %s/%s#%d could not be read: %s" % (
                    owner, name, number, json.dumps(data.get("errors", data))[:300] if isinstance(data, dict)
                    else "not an object"), fatal=True) from e
            if rollup is None:
                return state + ([],)
            contexts = rollup["contexts"]
            checks += [classify(node) for node in contexts["nodes"]]
            if not contexts["pageInfo"]["hasNextPage"]:
                return state + (checks,)
            after = contexts["pageInfo"]["endCursor"]

    def review_state(self, owner, name, number):
        """(viewer, merge state, threads) with each thread a dict: id, resolved, outdated, path, line,
        its number of comments and its last comment's id and author."""
        threads = []
        after = None
        while True:
            argv = ["graphql", "-f", "query=" + THREADS_QUERY, "-f", "owner=" + owner, "-f", "name=" + name,
                    "-F", "number=%d" % number]
            if after:
                argv += ["-f", "after=" + after]
            data = self.api(argv)
            try:
                if after is None:
                    viewer = data["data"]["viewer"]["login"]
                    merge_state = data["data"]["repository"]["pullRequest"]["mergeStateStatus"]
                page = data["data"]["repository"]["pullRequest"]["reviewThreads"]
                threads += [thread_of(node) for node in page["nodes"]]
                more = page["pageInfo"]["hasNextPage"]
                after = page["pageInfo"]["endCursor"]
            except (KeyError, IndexError, TypeError, ValueError) as e:
                raise unreadable("the review threads of %s/%s#%d could not be read: %s" % (
                    owner, name, number, json.dumps(data.get("errors", data))[:300] if isinstance(data, dict)
                    else "not an object"), fatal=True) from e
            if not more:
                return viewer, merge_state, threads


def thread_of(node):
    comments = node["comments"]
    last = comments["nodes"][-1] if comments["nodes"] else None
    return {"id": node["id"], "resolved": bool(node["isResolved"]), "outdated": bool(node["isOutdated"]),
            "path": node["path"], "line": node["line"] or node["originalLine"], "comments": comments["totalCount"],
            "last_comment": last and {"id": int(last["fullDatabaseId"]),
                                      "author": (last["author"] or {}).get("login")}}


def classify(node):
    if node.get("__typename") == "CheckRun":
        if node.get("status") != "COMPLETED":
            return node.get("name", "?"), "pending"
        return node.get("name", "?"), "failed" if node.get("conclusion") in FAILED_RUNS else "done"
    state = node.get("state")
    if state in PENDING_STATUSES:
        return node.get("context", "?"), "pending"
    return node.get("context", "?"), "failed" if state in FAILED_STATUSES else "done"


def request_snapshot(gh, owner, name, number, threads):
    """The request's state and checks, and with `threads` the viewer, the merge state and the review threads."""
    state, head, in_queue, checks = gh.request_state(owner, name, number)
    snap = {"state": state, "head": head, "in_queue": in_queue, "checks": checks}
    if threads:
        snap["viewer"], snap["merge_state"], snap["threads"] = gh.review_state(owner, name, number)
    return snap


def snapshot(gh, owner, name, number, threads=False):
    """The threads are read after the comment surfaces, so a reply landing between the two reads is not yet
    seen and stays the comment exit's; read the other way, the baseline would mark it seen unreported."""
    snap = request_snapshot(gh, owner, name, number, False)
    snap["comments"] = {key: gh.listing(template, owner, name, number) for key, _, template in SURFACES}
    if threads:
        snap["viewer"], snap["merge_state"], snap["threads"] = gh.review_state(owner, name, number)
    return snap


def state_object(owner, name, number, snap):
    """The object pr-state.py prints, from a snapshot read with its threads."""
    return {"repo": "%s/%s" % (owner, name), "number": number, "viewer": snap["viewer"], "state": snap["state"],
            "head": snap["head"], "in_merge_queue": snap["in_queue"], "merge_state": snap["merge_state"],
            "checks": {kind: [n for n, k in snap["checks"] if k == kind] for kind in ("pending", "failed", "done")},
            "threads": snap["threads"]}


# --- what has been seen --------------------------------------------------------


def state_path(args, owner, name, number):
    if args.state:
        return args.state
    base = os.environ.get("XDG_STATE_HOME") or os.path.join(os.path.expanduser("~"), ".local", "state")
    return os.path.join(base, "delivery-skills", "watch-pr", "%s__%s__%d.json" % (
        owner.lower(), name.lower(), number))


def load_state(path, owner, name, number):
    try:
        with open(path, encoding="utf-8") as f:
            raw = f.read()
    except FileNotFoundError:
        return None
    except OSError as e:
        raise Stop("STATE-UNREADABLE", "%s cannot be read (%s); pass --reset to start over" % (path, e), 2) from e
    try:
        st = json.loads(raw)
        ok = (st["schema"] == SCHEMA and st["repo"].lower() == ("%s/%s" % (owner, name)).lower() and st["request"] == number
              and isinstance(st["head"], str) and isinstance(st["queued_seen"], bool)
              and isinstance(st["armed"], bool) and isinstance(st["failed"], list)
              and all(isinstance(st["seen"][k], list) and all(isinstance(i, int) for i in st["seen"][k])
                      for k, _, _ in SURFACES) and all(isinstance(n, str) for n in st["failed"])
              and isinstance(st.get("start_reported", []), list)
              and all(isinstance(k, str) for k in st.get("start_reported", []))
              and isinstance(st.get("blocked_head", ""), str)
              and (st.get("removal_since") is None
                   or type(st["removal_since"]) in (int, float) and math.isfinite(st["removal_since"])))
    except (ValueError, KeyError, TypeError, OverflowError):
        ok = False
    if not ok:
        raise Stop("STATE-UNREADABLE", "%s is not this watch's state file; pass --reset to start over" % path, 2)
    return st


def save_state(path, st):
    try:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        handle, tmp = tempfile.mkstemp(dir=os.path.dirname(path) or ".", prefix=".watch-pr-")
        with os.fdopen(handle, "w", encoding="utf-8") as f:
            json.dump(st, f, indent=1, sort_keys=True)
        os.replace(tmp, path)
    except OSError as e:
        raise Stop("STATE-UNREADABLE", "%s cannot be written (%s); pass --state FILE where it can" % (
            path, e), 2) from e


def counts(checks):
    return {kind: sum(1 for _, k in checks if k == kind) for kind in ("pending", "failed", "done")}


def new_state(owner, name, number, snap, ids):
    """The baseline: every id already on a surface counts as seen, the head is the live head, and
    the all-done exit is armed only if a check is pending now."""
    return {"schema": SCHEMA, "repo": "%s/%s" % (owner, name), "request": number, "head": snap["head"],
            "queued_seen": snap["in_queue"], "armed": counts(snap["checks"])["pending"] > 0, "failed": [],
            "seen": {key: sorted(ids[key]) for key in ids}, "start_reported": [], "blocked_head": "",
            "removal_since": None}


def rebase_round(st, snap):
    """A restart on a head that is not the saved one is a new round: what belonged to the old head
    (checks, queue) starts over; the ids already seen stay seen."""
    st["head"] = snap["head"]
    st["queued_seen"] = snap["in_queue"]
    st["armed"] = counts(snap["checks"])["pending"] > 0
    st["failed"] = []


# --- the exits -----------------------------------------------------------------


def one_line(text, limit=160):
    text = " ".join(re.sub(r"[\x00-\x1f\x7f-\x9f]", " ", text or "").split())
    return text if len(text) <= limit else text[:limit - 1] + "…"


def describe(surface, item):
    who = (item.get("user") or {}).get("login", "?")
    if surface == "review_comments":
        where = "%s:%s" % (item.get("path", "?"), item.get("line") or item.get("original_line") or "?")
        reply = " (reply to %s)" % item["in_reply_to_id"] if item.get("in_reply_to_id") else ""
        return "review comment %s by %s on %s%s: %s" % (item.get("id"), who, where, reply,
                                                         one_line(item.get("body")))
    if surface == "reviews":
        return "review %s by %s, %s: %s" % (item.get("id"), who, item.get("state", "?"),
                                            one_line(item.get("body")) or "(no body)")
    return "request comment %s by %s: %s" % (item.get("id"), who, one_line(item.get("body")))


def is_news(surface, item, me, seen):
    if item.get("id") in seen:
        return False
    if str((item.get("user") or {}).get("login")).lower() == me.lower():
        return False
    if surface == "reviews":
        if item.get("state") == "PENDING":
            return False
        if item.get("state") == "COMMENTED" and not (item.get("body") or "").strip():
            return False
    return True


def same_login(a, b):
    """GraphQL spells an app's login without the `[bot]` that REST and `--self` carry."""
    return str(a).lower().replace("[bot]", "") == str(b).lower().replace("[bot]", "")


def at_start(st, snap, me):
    """What already waits on the session at a watch's first poll, as lines, each reported once across
    restarts: an unresolved thread whose last comment is another author's and was on the request before
    this poll (a newer one is the comment exit's), and a BLOCKED merge with every check finished, once a
    head. `st` is brought up to date in place; call it before `evaluate` moves the seen ids."""
    lines = []
    seen = set(st["seen"]["review_comments"])
    reported = set(st.get("start_reported", []))
    for thread in snap["threads"]:
        last = thread["last_comment"]
        if thread["resolved"] or not last or same_login(last["author"], me) or last["id"] not in seen:
            continue
        key = "%s:%d" % (thread["id"], last["id"])
        if key not in reported:
            reported.add(key)
            lines.append("unresolved review thread on %s:%s, last comment %d by %s" % (
                one_line(thread["path"]), thread["line"] or "?", last["id"], last["author"] or "a deleted account"))
    st["start_reported"] = sorted(reported)
    if (snap["merge_state"] == "BLOCKED" and snap["checks"] and not counts(snap["checks"])["pending"]
            and st.get("blocked_head") != snap["head"]):
        st["blocked_head"] = snap["head"]
        lines.append("the merge is BLOCKED at %s with every check finished: nothing running will unblock it" %
                     snap["head"][:12])
    return lines


def evaluate(st, snap, me, ignore, asked, answered):
    """What happened since `st`, as {exit name: [lines]}; `st` is brought up to date in place. `asked` and
    `answered` are the wall-clock seconds just before and just after `snap` was read."""
    events = {}

    def add(name, line):
        events.setdefault(name, []).append(line)

    if snap["state"] != "OPEN":
        add("CLOSED", "the request is %s at %s" % (snap["state"].lower(), snap["head"][:12]))
    moved = snap["head"] != st["head"]
    if moved:
        add("HEAD-MOVED", "head %s -> %s" % (st["head"][:12], snap["head"][:12]))

    # At a merge the forge can answer "open, not queued" for some seconds: a removal is that answer still given
    # later. Taking the start after its read and the age before the next one keeps a slow read from counting.
    out = snap["state"] == "OPEN" and not snap["in_queue"]
    since = st.get("removal_since") if out else None
    if since is not None:
        age = asked - since
        if not 0 <= age:
            since = answered
        elif age >= REMOVAL_SETTLE_SECONDS:
            add("DEQUEUED", "removed from the merge queue; the request is still open at %s, first seen out %s ago" % (
                snap["head"][:12], "%d seconds" % age if age < 120 else "%d minutes" % (age // 60)))
            since = None
    elif out and st["queued_seen"]:
        since = answered
    st["removal_since"] = since
    st["queued_seen"] = snap["in_queue"]

    if not moved:
        failing = sorted(n for n, kind in snap["checks"] if kind == "failed" and n not in ignore)
        known = collections.Counter(st["failed"])
        for check, count in sorted(collections.Counter(failing).items()):
            if count > known[check]:
                add("CHECK-FAILED", "check failed: %s%s" % (check, " (%d of that name)" % count if count > 1 else ""))
        st["failed"] = failing
        now = counts(snap["checks"])
        if now["pending"]:
            st["armed"] = True
        elif st["armed"] and snap["checks"]:
            add("CHECKS-DONE", "every check has finished: %d passed or ended without failing, %d failed" % (
                now["done"], now["failed"]))
            st["armed"] = False

    for surface, _, _ in SURFACES:
        seen = set(st["seen"][surface])
        for item in snap["comments"][surface]:
            if is_news(surface, item, me, seen):
                add("COMMENT", describe(surface, item))
        st["seen"][surface] = sorted(seen | {i.get("id") for i in snap["comments"][surface]})
    return events


def ids_of(snap):
    return {key: {i.get("id") for i in snap["comments"][key]} for key, _, _ in SURFACES}


def baseline_line(verb, owner, name, number, snap, st, args):
    now = counts(snap["checks"])
    seen = st["seen"]
    return ("%s %s/%s#%d head=%s %s; %d review comments, %d reviews, %d request comments already seen; "
            "checks %d pending, %d failed, %d done; %s; for at most %gs, every %gs" % (
                verb, owner, name, number, snap["head"][:12], snap["state"].lower(),
                len(seen["review_comments"]), len(seen["reviews"]), len(seen["issue_comments"]),
                now["pending"], now["failed"], now["done"],
                "in the merge queue" if snap["in_queue"] else "not in the merge queue",
                args.timeout, args.interval))


# --- the run -------------------------------------------------------------------


def say(text):
    print(text, flush=True)


def finish(events, merged, failed):
    name = next(n for n in EVENTS if n in events)
    for event in EVENTS:
        for line in events.get(event, []):
            say("new %s: %s" % (event, line))
    # On the last line, the one a session that reads only the end of the output still sees.
    after = CLOSE_OUT if merged else MERGE_WAIT if name == "CHECKS-DONE" and not failed else ""
    say("EXIT %s%s" % (name, after))
    return 0


def resolve_on_github(args):
    """resolve_request, refusing a number with --repo while GH_HOST names another server."""
    owner, name, number = resolve_request(args)
    host = os.environ.get("GH_HOST") or "github.com"
    if args.repo and args.request.strip().isdigit() and host.lower() != "github.com":
        raise Stop("UNSUPPORTED-FORGE", "GH_HOST sends gh to %r; only github.com is covered: if the request is on "
                   "github.com, unset GH_HOST or pass its URL" % host, 2)
    return owner, name, number


def parent_of(pid):
    """(parent pid, command name) of a process, or None where it cannot be read."""
    try:
        words = subprocess.run(["ps", "-o", "ppid=,comm=", "-p", str(pid)], capture_output=True, text=True,
                               timeout=5).stdout.split(None, 1)
        return int(words[0]), os.path.basename(words[1].strip()).lstrip("-")
    except (OSError, ValueError, IndexError, subprocess.TimeoutExpired):
        return None


def detached():
    """Whether the parent that started this run, or the wrappers it was started behind (a time limit,
    nohup, a shell running it), are gone to the system's first process, so that nothing is waiting to
    hear it end. A first process of another name (a container's own init) is not read as one, nor is
    a chain that cannot be read: the run is left alone there."""
    if os.name != "posix":
        return False
    pid = os.getppid()
    for _ in range(MAX_WRAPPERS + 1):
        if pid == 1:
            try:
                with open("/proc/1/comm", encoding="utf-8") as f:
                    name = f.read().strip()
            except OSError:
                name = "launchd" if sys.platform == "darwin" else ""
            return name in FIRST_PROCESSES
        read = parent_of(pid)
        if read is None or read[1] not in WRAPPERS:
            return False
        pid = read[0]
    return False


def refuse_detached():
    if detached():
        raise Stop("DETACHED", "this run was started where its end wakes nobody (with & inside a call that "
                   "returned): start it as the shell tool's background task instead", 2)


def watch(args):
    owner, name, number = resolve_on_github(args)
    path = state_path(args, owner, name, number)
    deadline = time.monotonic() + args.timeout
    gh = Gh(args.retry_pause, deadline)
    st = None if args.reset else load_state(path, owner, name, number)
    me = args.self_login
    ignore = set(args.ignore_check)
    failures = 0
    last_failure = None
    announced = False
    while True:
        refuse_detached()
        try:
            me = me or gh.login()
            asked = time.time()
            snap = snapshot(gh, owner, name, number, threads=not announced)
            answered = time.time()
            failures = 0
            last_failure = None
        except Stop as stop:
            if stop.name != "UNREADABLE":
                raise
            last_failure = stop
            failures += 1
            sys.stderr.write("poll failed (%d of %d): %s\n" % (failures, args.max_failures, stop.message))
            if stop.fatal or failures >= args.max_failures:
                raise
            snap = None
        if snap is not None:
            first = not announced
            if st is None:
                st = new_state(owner, name, number, snap, ids_of(snap))
                say(baseline_line("WATCHING", owner, name, number, snap, st, args))
            elif not announced:
                if snap["head"] != st["head"]:
                    say("NOTE the request's head was %s when this watch last ran and is %s now: taken as "
                        "this round's push" % (st["head"][:12], snap["head"][:12]))
                    rebase_round(st, snap)
                say(baseline_line("RESUMED", owner, name, number, snap, st, args))
            announced = True
            start = at_start(st, snap, me) if first else []
            events = evaluate(st, snap, me, ignore, asked, answered)
            if start:
                events["ACTIONABLE-AT-START"] = start
            if events:
                if st["removal_since"] is not None:
                    say(UNSETTLED)
                code = finish(events, snap["state"] == "MERGED", st["failed"])
                save_state(path, st)
                return code
            save_state(path, st)
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            if last_failure is not None:
                raise unreadable("the time bound came with the last poll unread, so nothing can be said "
                                 "about the request: %s" % last_failure.message)
            say(UNSETTLED if st["removal_since"] is not None else "nothing happened within %gs" % args.timeout)
            say("EXIT TIMEOUT")
            return 0
        time.sleep(min(args.interval, remaining))


def parse_args(argv):
    parser = argparse.ArgumentParser(description="Watch a pull request after a round's push.")
    parser.add_argument("request", nargs="?")
    parser.add_argument("--repo", help="OWNER/NAME; default: origin's")
    parser.add_argument("--timeout", type=float, default=3600, help="seconds until the time bound (default 3600)")
    parser.add_argument("--interval", type=float, default=60, help="seconds between polls (default 60)")
    parser.add_argument("--ignore-check", action="append", default=[], metavar="NAME",
                        help="a check whose failure is known and does not end the wait")
    parser.add_argument("--self", dest="self_login", metavar="LOGIN",
                        help="whose comments are not news; default: the signed-in user")
    parser.add_argument("--state", help="the state file; default: under $XDG_STATE_HOME")
    parser.add_argument("--reset", action="store_true", help="discard the state file and take a new baseline")
    parser.add_argument("--max-failures", type=int, default=5, help=argparse.SUPPRESS)
    parser.add_argument("--retry-pause", type=float, default=2, help=argparse.SUPPRESS)
    parser.add_argument("--print-exit-vocab", action="store_true")
    return parser.parse_args(argv)


def main(argv):
    if sys.stdout is not None:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    args = parse_args(argv)
    if args.print_exit_vocab:
        say("\n".join(EXITS))
        return 0
    try:
        if not args.request:
            raise Stop("BAD-REQUEST", "name the request: a number, or a github.com pull request URL", 2)
        if not (math.isfinite(args.timeout) and args.timeout >= 0 and math.isfinite(args.interval)
                and args.interval > 0 and args.max_failures >= 1 and args.retry_pause >= 0):
            raise Stop("BAD-REQUEST", "--timeout is a finite number of seconds, --interval a positive one", 2)
        return watch(args)
    except Stop as stop:
        message = " ".join(stop.message.split())
        sys.stderr.write("%s\n" % message)
        say("EXIT %s %s" % (stop.name, message))
        return stop.code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
