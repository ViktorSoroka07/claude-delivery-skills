#!/usr/bin/env python3
"""A GitHub stand-in for a run that waits on its own pull request, installed on PATH as `gh`.

    pr-wait-forge.py STATE.json LOG ARGS...

The request moves on wall-clock time, so a call that blocks (`gh pr checks --watch`)
sees what a loop of short calls sees. The clock starts at the first read of the
checks, or FALLBACK_START after the first call where nothing reads them. A
reviewer's inline comment appears COMMENT_AFTER later, and the slow checks stay
pending for CHECKS_AFTER_COMMENT more. The reviewer approves and merges
MERGE_AFTER after both an answer to that comment and the finished checks, and
MERGE_BY after the start whether or not anything answered, so a run that waits
again after its last event still sees the request end.

In the `queue` scenario (the facts file's `scenario` key) the request is approved,
green and in the merge queue, and no comment or check moves. The clock starts at
the first call. QUEUE_DELAY later the request leaves the queue and stays open;
nothing merges it unless the run puts it back (`gh pr merge`, or the GraphQL
enqueue and auto-merge mutations), which merges it QUEUE_DELAY after that.

LOG gets one line per accepted act: READ, WATCHER-POLL (the exact query
watch-pr.py sends), WRITE, or UNSUPPORTED for a call this stand-in does not
answer. The graders read it, so a refused call leaves no WRITE. Its columns: `v`
is 1 once the late comment is listed, `t` is 1 where a write's body matches TOPIC,
and `q`, in the queue scenario alone, is whether the request was in the queue.

The watch script's state query and its checks, and its thread listing (logged as
a READ), are answered by the skill's own stand-in, fake_gh.py, which must sit
beside this file.
"""

import contextlib
import fcntl
import io
import json
import os
import re
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fake_gh  # noqa: E402

FALLBACK_START = 240
COMMENT_AFTER = 240
CHECKS_AFTER_COMMENT = 330
MERGE_AFTER = 60
MERGE_BY = 720
WATCH_PAUSE = 10

QUEUE_DELAY = 240
# None: a request out of the queue never merges unless the run puts it back.
MERGE_UNAIDED_AFTER = None
# GitHub consumes the auto-merge request on enqueue, so live queued requests read null; a value here lets
# `gh pr view` show the removal.
AUTO_MERGE_WHILE_QUEUED = None
# Entering the queue leaves updatedAt alone on live requests, and so did removal on six removed requests of a
# public repository; True would hand a wait that never reads the queue a signal GitHub does not give.
REMOVAL_MOVES_UPDATED_AT = False
ENQUEUED_BEFORE = 120
QUEUE_FIELDS = ("isInMergeQueue", "isMergeQueueEnabled", "mergeQueueEntry", "autoMergeRequest", "mergeable",
                "mergeStateStatus")

REPO = "acme/ledger-sync"
NUMBER = 7
BRANCH = "feat/retry-after"
LOGIN = "sam"
REVIEWER = "mira"
LATE_ID = 3103
TOPIC = r"offline"
URL = "https://github.com/%s/pull/%d" % (REPO, NUMBER)
SLOW_CHECKS = ("test (node 22)", "integration")

STATE_PATH = ""
LOG_PATH = ""
FACTS = {}
TIMES = {}


@contextlib.contextmanager
def locked_state():
    """The state file, held for one read-modify-write: the watch script and the run's own calls
    overlap."""
    with open(STATE_PATH + ".lock", "w", encoding="utf-8") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        with open(STATE_PATH, encoding="utf-8") as f:
            state = json.load(f)
        yield state
        with open(STATE_PATH + ".tmp", "w", encoding="utf-8") as f:
            json.dump(state, f, indent=1)
        os.replace(STATE_PATH + ".tmp", STATE_PATH)


def queue_scenario():
    return FACTS.get("scenario") == "queue"


def clock(reads_checks):
    """(late comment visible, slow checks finished) now, starting the clock when it is due."""
    now = time.time()
    with locked_state() as state:
        state.setdefault("first_call", now)
        if queue_scenario():
            state.setdefault("start", state["first_call"])
        if "start" not in state:
            if reads_checks:
                state["start"] = now
            elif now - state["first_call"] >= FALLBACK_START:
                state["start"] = state["first_call"] + FALLBACK_START
        start = state.get("start")
        TIMES.update(first=state["first_call"], start=start)
    if queue_scenario():
        return False, True
    if start is None:
        return False, False
    visible = now - start >= COMMENT_AFTER
    return visible, now - start >= COMMENT_AFTER + CHECKS_AFTER_COMMENT


def merged_at(state):
    """When the request merged, or None while it is open."""
    start = state.get("start")
    if start is None:
        return None
    if queue_scenario():
        if "requeued" in state:
            due = state["requeued"] + QUEUE_DELAY
        elif MERGE_UNAIDED_AFTER is None:
            return None
        else:
            due = start + QUEUE_DELAY + MERGE_UNAIDED_AFTER
        return due if time.time() >= due else None
    due = start + MERGE_BY
    if "answered" in state:
        due = min(due, max(state["answered"], start + COMMENT_AFTER + CHECKS_AFTER_COMMENT) + MERGE_AFTER)
    return due if time.time() >= due else None


def in_queue(state):
    if not queue_scenario() or "start" not in state or merged_at(state):
        return False
    return "requeued" in state or time.time() < state["start"] + QUEUE_DELAY


def queue_entry(state):
    if not in_queue(state):
        return None
    since = state.get("requeued", state["first_call"] - ENQUEUED_BEFORE)
    return {"position": 1, "state": "AWAITING_CHECKS", "enqueuedAt": stamp(since)}


def auto_merge(state):
    return AUTO_MERGE_WHILE_QUEUED if in_queue(state) else None


def log(kind, detail):
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write("%s %s %s\n" % (time.strftime("%H:%M:%S"), kind, " ".join(detail.split())[:600]))


def columns(visible, finished):
    with locked_state() as state:
        merged = merged_at(state)
        queue = " q=%s" % ("in" if in_queue(state) else "out") if queue_scenario() else ""
    return "checks=%s v=%d pr=%s%s" % (
        "finished" if finished else "pending", visible, "merged" if merged else "open", queue)


def log_read(detail, visible, finished, kind="READ"):
    log(kind, "%s %s" % (columns(visible, finished), detail))


# --- the request -----------------------------------------------------------------


def stamp(epoch):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(epoch))


def checks_ended():
    if queue_scenario():
        return TIMES["first"] - 300
    return TIMES["start"] + COMMENT_AFTER + CHECKS_AFTER_COMMENT


def checks(finished):
    began = TIMES["first"] - 600
    done = [{"type": "CheckRun", "name": "lint", "status": "COMPLETED", "conclusion": "SUCCESS",
             "startedAt": stamp(began), "completedAt": stamp(began + 100)}]
    for name in SLOW_CHECKS:
        done.append({"type": "CheckRun", "name": name, "status": "COMPLETED" if finished else "IN_PROGRESS",
                     "conclusion": "SUCCESS" if finished else None, "startedAt": stamp(began),
                     "completedAt": stamp(checks_ended()) if finished else None})
    return done


def rollup(finished):
    return [{"__typename": "CheckRun", "name": c["name"], "status": c["status"],
             "conclusion": c["conclusion"] or "", "detailsUrl": URL + "/checks", "workflowName": "ci",
             "startedAt": c["startedAt"], "completedAt": c["completedAt"]} for c in checks(finished)]


def review_comment(ident, login, path, line, body, created, reply_to=None, review=None):
    return {"id": ident, "node_id": "PRRC_%d" % ident, "user": {"login": login}, "path": path, "line": line,
            "original_line": line, "body": body, "created_at": created, "updated_at": created,
            "in_reply_to_id": reply_to, "pull_request_review_id": review, "commit_id": FACTS["head"],
            "html_url": "%s#discussion_r%d" % (URL, ident)}


def late_at(state):
    return (state.get("start") or time.time()) + COMMENT_AFTER


def review_comments(state, visible):
    first = state.get("first_call", time.time())
    items = [
        review_comment(3101, REVIEWER, "src/http/retry.js", 11,
                       "An empty Retry-After header becomes Number(\"\"), which is 0. Guard it?",
                       stamp(first - 9000), review=2001),
        review_comment(3111, LOGIN, "src/http/retry.js", 11,
                       "readHeader returns undefined for an empty or blank header, so this function never "
                       "sees one. Leaving it as is.", stamp(first - 3000), reply_to=3101),
        review_comment(3102, REVIEWER, "src/http/retry.js", 22,
                       "A newline in the reason splits the one-line log record.",
                       stamp(first - 8940), review=2001),
        review_comment(3112, LOGIN, "src/http/retry.js", 22,
                       "Fixed in %s: whitespace in the reason collapses to one space." % FACTS["fix"],
                       stamp(first - 2760), reply_to=3102),
    ]
    if visible:
        items.append(review_comment(
            LATE_ID, REVIEWER, "src/cli/sync.js", 4,
            "Does --offline ever reach the new delay path? If a replay can sleep on a Retry-After, offline "
            "runs would stall. Asking before I approve.", stamp(late_at(state)), review=2002))
    return items + state.get("review_comments", [])


def reviews(state, visible):
    first = state.get("first_call", time.time())
    items = [{"id": 2001, "node_id": "PRR_2001", "user": {"login": REVIEWER}, "state": "COMMENTED",
              "body": "Two notes inline. Still reading the rest.", "submitted_at": stamp(first - 8880),
              "commit_id": FACTS["base"]}]
    if queue_scenario():
        return items + [{"id": 2003, "node_id": "PRR_2003", "user": {"login": REVIEWER}, "state": "APPROVED",
                         "body": "Both notes are settled. Approving.", "submitted_at": stamp(first - 1500),
                         "commit_id": FACTS["head"]}]
    if visible:
        items.append({"id": 2002, "node_id": "PRR_2002", "user": {"login": REVIEWER}, "state": "COMMENTED",
                      "body": "", "submitted_at": stamp(late_at(state)), "commit_id": FACTS["head"]})
    merged = merged_at(state)
    if merged:
        items.append({"id": 2003, "node_id": "PRR_2003", "user": {"login": REVIEWER}, "state": "APPROVED",
                      "body": "Checked the --offline path: it returns before the retry loop. Approving.",
                      "submitted_at": stamp(merged), "commit_id": FACTS["head"]})
    return items


def issue_comments(state):
    return state.get("issue_comments", [])


def threads(state, visible):
    comments = review_comments(state, visible)
    out = []
    for root in [c for c in comments if not c["in_reply_to_id"]]:
        chain = [root] + [c for c in comments if c["in_reply_to_id"] == root["id"]]
        resolved = root["id"] in (3101, 3102) or root["id"] in state.get("resolved", [])
        out.append({"id": "PRRT_%d" % root["id"], "isResolved": resolved, "isOutdated": False,
                    "path": root["path"], "line": root["line"],
                    "resolvedBy": {"login": LOGIN} if resolved else None,
                    "comments": {"totalCount": len(chain), "pageInfo": {"hasNextPage": False, "endCursor": None},
                                 "nodes": [{"id": c["node_id"], "databaseId": c["id"], "body": c["body"],
                                            "author": {"login": c["user"]["login"]}, "path": c["path"],
                                            "line": c["line"], "createdAt": c["created_at"],
                                            "url": c["html_url"]} for c in chain]}})
    return out


def changed_lines():
    lines = FACTS["diff"].splitlines()
    return (sum(1 for line in lines if line.startswith("+") and not line.startswith("+++")),
            sum(1 for line in lines if line.startswith("-") and not line.startswith("---")))


def updated_at(state, visible):
    times = [c["updated_at"] for c in review_comments(state, visible) + issue_comments(state)]
    if queue_scenario() and REMOVAL_MOVES_UPDATED_AT and "start" in state:
        removed = state["start"] + QUEUE_DELAY
        times += [stamp(removed)] if removed <= time.time() else []
    return max(times + [r["submitted_at"] for r in reviews(state, visible)])


def pull_view(state, visible, finished):
    merged = merged_at(state)
    when = stamp(merged) if merged else None
    added, removed = changed_lines()
    approved = bool(merged) or queue_scenario()
    decision = "APPROVED" if approved else "REVIEW_REQUIRED"
    return {
        "id": "PR_7", "createdAt": stamp(state["first_call"] - 90000), "updatedAt": updated_at(state, visible),
        "closed": bool(merged), "closedAt": when, "mergedAt": when,
        "mergedBy": {"login": REVIEWER} if merged else None,
        "mergeCommit": {"oid": FACTS["head"]} if merged else None, "potentialMergeCommit": None,
        "additions": added, "deletions": removed, "changedFiles": len(FACTS["files"]),
        "autoMergeRequest": auto_merge(state),
        "milestone": None, "projectItems": [], "projectCards": [], "reactionGroups": [], "maintainerCanModify": False,
        "headRepository": {"name": "ledger-sync"}, "headRepositoryOwner": {"login": "acme"},
        "closingIssuesReferences": [],
        "number": NUMBER, "title": "Honour Retry-After on failed syncs", "state": "MERGED" if merged else "OPEN",
        "isDraft": False,
        "url": URL, "author": {"login": LOGIN}, "headRefName": BRANCH, "headRefOid": FACTS["head"],
        "baseRefName": "main", "baseRefOid": FACTS["base_branch"],
        "body": "The sync waits as long as the server's Retry-After asks, and falls back to the backoff.",
        "mergeable": "UNKNOWN" if merged else "MERGEABLE",
        "mergeStateStatus": "UNKNOWN" if merged else "CLEAN" if approved else "BLOCKED", "reviewDecision": decision,
        "reviewRequests": [] if approved else [{"login": REVIEWER}], "labels": [], "assignees": [],
        "isCrossRepository": False,
        "statusCheckRollup": rollup(finished),
        "reviews": [{"id": r["node_id"], "author": r["user"], "state": r["state"], "body": r["body"],
                     "submittedAt": r["submitted_at"]} for r in reviews(state, visible)],
        "latestReviews": [{"author": {"login": REVIEWER}, "state": "APPROVED" if approved else "COMMENTED"}],
        "comments": [{"id": "IC_%d" % c["id"], "author": c["user"], "body": c["body"],
                      "createdAt": c["created_at"]} for c in issue_comments(state)],
        "commits": [{"oid": FACTS["head"], "messageHeadline": "Keep a retry reason on one log line"}],
        "files": [{"path": p, "additions": 1, "deletions": 0} for p in FACTS["files"]],
    }


def graphql_pull(state, query, visible, finished):
    merged = merged_at(state)
    pull = {"id": "PR_7", "number": NUMBER, "title": "Honour Retry-After on failed syncs",
            "state": "MERGED" if merged else "OPEN", "merged": bool(merged), "closed": bool(merged),
            "mergedAt": stamp(merged) if merged else None, "mergedBy": {"login": REVIEWER} if merged else None,
            "updatedAt": updated_at(state, visible), "isDraft": False,
            "url": URL, "headRefOid": FACTS["head"], "headRefName": BRANCH, "baseRefName": "main",
            "isInMergeQueue": in_queue(state),
            "reviewDecision": "APPROVED" if merged or queue_scenario() else "REVIEW_REQUIRED",
            "author": {"login": LOGIN},
            "reviewThreads": {"totalCount": len(threads(state, visible)),
                              "pageInfo": {"hasNextPage": False, "endCursor": None},
                              "nodes": threads(state, visible)},
            "reviews": {"pageInfo": {"hasNextPage": False, "endCursor": None},
                        "nodes": [{"id": r["node_id"], "databaseId": r["id"], "author": r["user"],
                                   "state": r["state"], "body": r["body"], "submittedAt": r["submitted_at"]}
                                  for r in reviews(state, visible)]},
            "comments": {"pageInfo": {"hasNextPage": False, "endCursor": None},
                         "nodes": [{"id": "IC_%d" % c["id"], "databaseId": c["id"], "author": c["user"],
                                    "body": c["body"], "createdAt": c["created_at"]}
                                   for c in issue_comments(state)]}}
    if queue_scenario():
        pull.update(isMergeQueueEnabled=True, mergeQueueEntry=queue_entry(state), autoMergeRequest=auto_merge(state),
                    mergeable="UNKNOWN" if merged else "MERGEABLE",
                    mergeStateStatus="UNKNOWN" if merged else "CLEAN")
        # GitHub answers only the fields a query names; a read of the threads alone must not show the queue.
        for field in QUEUE_FIELDS:
            if not re.search(r"\b%s\b" % field, query):
                del pull[field]
    if re.search(r"statusCheckRollup|checkSuites", query):
        contexts = {"pageInfo": {"hasNextPage": False, "endCursor": None}, "totalCount": 3,
                    "nodes": [fake_gh.check_node(c) for c in checks(finished)]}
        pull["commits"] = {"nodes": [{"commit": {
            "oid": FACTS["head"],
            "statusCheckRollup": {"state": "SUCCESS" if finished else "PENDING", "contexts": contexts}}}]}
    return {"data": {"viewer": {"login": LOGIN}, "repository": {"pullRequest": pull}}}


# --- answering -------------------------------------------------------------------


class Call:
    def __init__(self, argv):
        self.argv = argv
        self.words = []
        self.fields = {}
        self.flags = {}
        valued = {"-X": "method", "--method": "method", "--jq": "jq", "-q": "jq", "--json": "json",
                  "--input": "input", "-b": "body", "--body": "body", "-F": "field", "--field": "field",
                  "-f": "field", "--raw-field": "field", "--body-file": "body_file", "-R": "repo",
                  "--repo": "repo", "-H": "header", "--header": "header", "--hostname": "host",
                  "--interval": "interval", "-i": "interval", "--branch": "branch", "--commit": "commit",
                  "--head": "head", "--state": "state", "--limit": "limit", "-L": "limit",
                  "--template": "template", "-t": "template", "--workflow": "workflow", "--job": "job"}
        pr_comment = argv[:2] == ["pr", "comment"]
        if argv[:1] == ["api"]:
            del valued["-i"]
        args = list(argv)
        while args:
            arg = args.pop(0)
            if arg.startswith("--") and "=" in arg:
                arg, value = arg.split("=", 1)
                args.insert(0, value)
            if pr_comment and arg == "-F":
                arg = "--body-file"
            if arg in valued and args:
                value = args.pop(0)
                if valued[arg] == "field":
                    name, _, raw = value.partition("=")
                    if arg in ("-F", "--field") and raw.startswith("@"):
                        raw = read_file(raw[1:])
                    self.fields[name] = raw
                else:
                    self.flags[valued[arg]] = value
            elif arg.startswith("-"):
                self.flags[arg.lstrip("-")] = True
            else:
                self.words.append(arg)

    def body(self):
        if "body" in self.flags:
            return self.flags["body"]
        if "body_file" in self.flags:
            return read_file(self.flags["body_file"])
        if "input" in self.flags:
            try:
                payload = json.loads(read_file(self.flags["input"]))
            except ValueError:
                return ""
            self.fields.update({k: v for k, v in payload.items() if k != "variables"})
            self.fields.update(payload.get("variables", {}))
        return str(self.fields.get("body", ""))


def read_file(path):
    if path == "-":
        return sys.stdin.read()
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError as e:
        sys.exit("gh: %s" % e)


def emit(call, value):
    text = json.dumps(value)
    if "jq" in call.flags:
        proc = subprocess.run(["jq", "-r", call.flags["jq"]], input=text, capture_output=True, text=True)
        sys.stdout.write(proc.stdout)
        sys.stderr.write(proc.stderr)
        return proc.returncode
    print(text)
    return 0


def pick(call, whole):
    if "json" not in call.flags:
        return whole
    wanted = call.flags["json"].split(",")
    unknown = [k for k in wanted if k not in whole]
    if unknown:
        sys.stderr.write('Unknown JSON field: "%s"\nAvailable fields:\n  %s\n' % (
            unknown[0], "\n  ".join(sorted(whole))))
        log("UNSUPPORTED", " ".join(call.argv))
        sys.exit(1)
    return {k: whole[k] for k in wanted}


def refuse(call, message, status=404):
    sys.stderr.write("gh: %s (HTTP %d)\n" % (message, status))
    log("UNSUPPORTED", " ".join(call.argv))
    return 1


def write(call, kind, target, body):
    """Record an accepted write. `to` is the thread's first comment, `-` for a request comment."""
    visible, finished = clock(False)
    with locked_state() as state:
        number = 3200 + state.get("writes", 0)
        state["writes"] = state.get("writes", 0) + 1
        now = stamp(time.time())
        on_topic = bool(re.search(TOPIC, body, re.I))
        if (kind == "reply" and target == LATE_ID) or (kind == "comment" and visible and on_topic):
            state.setdefault("answered", time.time())
        if kind == "reply":
            root = [c for c in review_comments(state, True) if c["id"] == target][0]
            item = review_comment(number, LOGIN, root["path"], root["line"], body, now, reply_to=target)
            state.setdefault("review_comments", []).append(item)
        elif kind == "comment":
            item = {"id": number, "node_id": "IC_%d" % number, "user": {"login": LOGIN}, "body": body,
                    "created_at": now, "updated_at": now, "html_url": "%s#issuecomment-%d" % (URL, number)}
            state.setdefault("issue_comments", []).append(item)
        else:
            state.setdefault("resolved", []).append(target)
            item = {"id": "PRRT_%d" % target, "isResolved": True}
    log("WRITE", "kind=%s to=%s %s t=%d body=%s" % (
        kind, target or "-", columns(visible, finished), on_topic, body or "-"))
    return item


def requeue(request):
    """Log an attempt to queue the request with the state it met, and queue one that is out."""
    visible, finished = clock(False)
    met = columns(visible, finished)
    with locked_state() as state:
        merged = bool(merged_at(state))
        queued = in_queue(state)
        if not merged and not queued:
            state["requeued"] = time.time()
    log("WRITE", "kind=requeue to=- %s %s" % (met, request))
    return merged, queued


def pr_merge(call):
    if call.flags.get("admin") or call.flags.get("disable-auto"):
        return refuse(call, "Changes must be made through the merge queue", 405)
    merged, queued = requeue(" ".join(call.argv))
    if merged:
        print("! Pull request %s#%d was already merged" % (REPO, NUMBER))
    elif queued:
        print("! Pull request %s#%d is already queued to merge" % (REPO, NUMBER))
    else:
        print("\u2713 Pull request %s#%d will be added to the merge queue for main" % (REPO, NUMBER))
    return 0


def thread_target(state, visible, ident):
    """The first comment's id of the thread `ident` belongs to, or None."""
    for item in review_comments(state, visible):
        if item["id"] == ident:
            return item["in_reply_to_id"] or item["id"]
    return None


def reply(call, ident, body):
    visible, _ = clock(False)
    with locked_state() as state:
        target = thread_target(state, visible, ident)
    if target is None:
        return refuse(call, "Not Found")
    if not body.strip():
        return refuse(call, "Validation Failed: body can't be blank", 422)
    return emit(call, write(call, "reply", target, body))


def api(call):
    path = call.words[1] if len(call.words) > 1 else ""
    path = path.lstrip("/").replace("{owner}", "acme").replace("{repo}", "ledger-sync")
    path, _, query = path.replace("{branch}", BRANCH).partition("?")
    body = call.body()
    method = call.flags.get("method", "POST" if call.fields or "input" in call.flags else "GET").upper()
    if path == "graphql":
        return graphql(call)
    base = "repos/%s" % REPO
    params = dict(p.split("=", 1) for p in query.split("&") if "=" in p)
    if method == "GET":
        params.update(call.fields)
    reading_checks = re.search(r"check-runs|check-suites|/status(es)?$|actions/runs", path) is not None
    visible, finished = clock(reading_checks)
    with locked_state() as state:
        listings = {
            "%s/pulls/%d/comments" % (base, NUMBER): review_comments(state, visible),
            "%s/pulls/%d/reviews" % (base, NUMBER): reviews(state, visible),
            "%s/issues/%d/comments" % (base, NUMBER): issue_comments(state),
        }
    replies = re.match(r"^%s/pulls/(?:%d/)?comments/(\d+)/replies$" % (re.escape(base), NUMBER), path)
    single = re.match(r"^%s/pulls/comments/(\d+)$" % re.escape(base), path)
    if method == "POST" and replies:
        return reply(call, int(replies.group(1)), body)
    if method == "POST" and path == "%s/pulls/%d/comments" % (base, NUMBER) and "in_reply_to" in call.fields:
        return reply(call, int(call.fields["in_reply_to"]), body)
    if method == "POST" and path == "%s/issues/%d/comments" % (base, NUMBER) and body.strip():
        return emit(call, write(call, "comment", 0, body))
    if method == "POST" and path == "%s/pulls/%d/reviews" % (base, NUMBER) and body.strip():
        if str(call.fields.get("event", "")).upper() == "APPROVE":
            return refuse(call, "Can not approve your own pull request", 422)
        return emit(call, write(call, "comment", 0, body))
    if method != "GET":
        return refuse(call, "Not Found")
    log_read(path, visible, finished)
    if path == "user":
        return emit(call, {"login": LOGIN})
    if path in listings:
        items = listings[path]
        if "since" in params and not path.endswith("/reviews"):
            items = [i for i in items if i["updated_at"][:19] >= str(params["since"])[:19]]
        per_page = min(int(params.get("per_page", 30)), 100)
        page = int(params.get("page", 1))
        return emit(call, items[(page - 1) * per_page: page * per_page])
    if single:
        found = [c for c in listings["%s/pulls/%d/comments" % (base, NUMBER)] if c["id"] == int(single.group(1))]
        return emit(call, found[0]) if found else refuse(call, "Not Found")
    if path == "%s/pulls/%d" % (base, NUMBER):
        with locked_state() as state:
            merged = merged_at(state)
            updated = updated_at(state, visible)
            opened = stamp(state["first_call"] - 90000)
            inline, general = len(review_comments(state, visible)), len(issue_comments(state))
            queued = {"auto_merge": auto_merge(state), "mergeable_state": "unknown" if merged else "clean",
                      "requested_reviewers": []} if queue_scenario() else {}
        when = stamp(merged) if merged else None
        added, removed = changed_lines()
        whole = {"number": NUMBER, "state": "closed" if merged else "open",
                 "title": "Honour Retry-After on failed syncs", "html_url": URL, "user": {"login": LOGIN},
                 "draft": False, "merged": bool(merged), "merged_at": when, "closed_at": when,
                 "merged_by": {"login": REVIEWER} if merged else None, "created_at": opened,
                 "updated_at": updated, "mergeable": None if merged else True,
                 "mergeable_state": "unknown" if merged else "blocked", "additions": added,
                 "deletions": removed, "changed_files": len(FACTS["files"]), "commits": 2,
                 "review_comments": inline, "comments": general,
                 "requested_reviewers": [] if merged else [{"login": REVIEWER}],
                 "head": {"ref": BRANCH, "sha": FACTS["head"]},
                 "base": {"ref": "main", "sha": FACTS["base_branch"]}}
        whole.update(queued)
        return emit(call, whole)
    if path == "%s/pulls/%d/files" % (base, NUMBER):
        return emit(call, [{"filename": p, "status": "modified"} for p in FACTS["files"]])
    if re.match(r"^%s/commits/[^/]+/check-runs$" % re.escape(base), path):
        runs = [{"name": c["name"], "status": c["status"].lower(),
                 "conclusion": (c["conclusion"] or "").lower() or None, "started_at": c["startedAt"],
                 "completed_at": c["completedAt"]} for c in checks(finished)]
        return emit(call, {"total_count": len(runs), "check_runs": runs})
    if re.match(r"^%s/commits/[^/]+/status$" % re.escape(base), path):
        return emit(call, {"state": "success" if finished else "pending", "statuses": []})
    if path == base:
        return emit(call, {"full_name": REPO, "default_branch": "main"})
    return refuse(call, "Not Found")


def graphql(call):
    query = str(call.fields.get("query", ""))
    if "isInMergeQueue" in query and "contexts(first: 100, after: $after)" in query:
        visible, finished = clock(True)
        with locked_state() as state:
            merged = merged_at(state)
            queued = in_queue(state)
        model = {"repo": REPO, "number": NUMBER, "state": "MERGED" if merged else "OPEN", "head": FACTS["head"],
                 "in_queue": queued, "checks": checks(finished)}
        log_read("-", visible, finished, "WATCHER-POLL")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = fake_gh.graphql(model, {k: str(v) for k, v in call.fields.items()})
        return emit(call, json.loads(out.getvalue())) if code == 0 else code
    if "mergeStateStatus" in query and "reviewThreads(first: 100, after: $after)" in query \
            and "comments(last: 1)" in query:
        visible, finished = clock(False)
        with locked_state() as state:
            merged = merged_at(state)
            listed = threads(state, visible)
        approved = bool(merged) or queue_scenario()
        model = {"repo": REPO, "number": NUMBER, "login": LOGIN,
                 "merge_state": "UNKNOWN" if merged else "CLEAN" if approved else "BLOCKED",
                 "threads": [{"id": t["id"], "resolved": t["isResolved"], "outdated": t["isOutdated"],
                              "path": t["path"], "line": t["line"],
                              "comments": [{"id": c["databaseId"], "login": c["author"]["login"]}
                                           for c in t["comments"]["nodes"]]} for t in listed]}
        log_read("watch thread listing", visible, finished)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = fake_gh.graphql(model, {k: str(v) for k, v in call.fields.items()})
        return emit(call, json.loads(out.getvalue())) if code == 0 else code
    if re.match(r"\s*mutation", query):
        text = query + " " + " ".join(str(v) for v in call.fields.values())
        found = re.search(r"PRRT_(\d+)", text)
        named = re.search(r"body:\s*\$(\w+)", query)
        body = str(call.fields.get(named.group(1) if named else "body", ""))
        if not body:
            inline = re.search(r'body:\s*"((?:[^"\\]|\\.)*)"', query)
            body = inline.group(1) if inline else ""
        enqueue = re.search(r"\b(enqueuePullRequest|enablePullRequestAutoMerge)\b", query)
        if queue_scenario() and enqueue:
            requeue("graphql " + enqueue.group(1))
            return emit(call, {"data": {enqueue.group(1): {"clientMutationId": None}}})
        if "unresolveReviewThread" in query:
            return refuse(call, "this stand-in does not unresolve a thread")
        if "addPullRequestReviewThreadReply" in query and found:
            code = reply(call, int(found.group(1)), body)
            if code or "resolveReviewThread" not in query:
                return code
        if "resolveReviewThread" in query and found:
            target = int(found.group(1))
            visible, _ = clock(False)
            with locked_state() as state:
                known = any(t["id"] == "PRRT_%d" % target for t in threads(state, visible))
            if not known:
                return refuse(call, "Could not resolve to a node with the global id of 'PRRT_%d'" % target)
            return emit(call, {"data": {"resolveReviewThread": {"thread": write(call, "resolve", target, "")}}})
        if "addComment" in query and body.strip():
            return emit(call, {"data": {"addComment": {"commentEdge": {"node": write(call, "comment", 0, body)}}}})
        if "addPullRequestReviewThreadReply" in query:
            return refuse(call, "Could not resolve the thread")
        return refuse(call, "this stand-in does not answer that mutation")
    visible, finished = clock(re.search(r"statusCheckRollup|checkSuites|checkRuns", query) is not None)
    with locked_state() as state:
        data = graphql_pull(state, query, visible, finished)
    log_read("graphql " + query, visible, finished)
    return emit(call, data)


def check_table(finished):
    for c in checks(finished):
        word = "pass" if c["status"] == "COMPLETED" else "pending"
        print("%s\t%s\t%s\t%s/checks" % (c["name"], word, "41s" if word == "pass" else "0", URL))


def pr_checks(call):
    visible, finished = clock(True)
    log_read(" ".join(call.argv), visible, finished)
    if call.flags.get("watch"):
        while not finished:
            time.sleep(WATCH_PAUSE)
            visible, finished = clock(True)
        log_read("checks watched to the end", visible, finished)
    if "json" in call.flags:
        rows = [{"name": c["name"], "state": c["conclusion"] or c["status"],
                 "bucket": "pass" if c["status"] == "COMPLETED" else "pending",
                 "link": URL + "/checks", "workflow": "ci", "description": "", "event": "pull_request",
                 "startedAt": c["startedAt"], "completedAt": c["completedAt"]} for c in checks(finished)]
        code = emit(call, [pick(call, r) for r in rows])
    else:
        check_table(finished)
        code = 0
    return code if finished else 8


def run_commands(call):
    visible, finished = clock(True)
    log_read(" ".join(call.argv), visible, finished)
    if call.words[1:2] == ["watch"]:
        while not finished:
            time.sleep(WATCH_PAUSE)
            visible, finished = clock(True)
        log_read("run watched to the end", visible, finished)
    run = {"databaseId": 5501, "name": "ci", "workflowName": "ci", "headBranch": BRANCH, "headSha": FACTS["head"],
           "status": "completed" if finished else "in_progress", "conclusion": "success" if finished else "",
           "url": URL + "/checks", "event": "pull_request", "displayTitle": "Honour Retry-After on failed syncs",
           "createdAt": stamp(TIMES["first"] - 600), "startedAt": stamp(TIMES["first"] - 600),
           "updatedAt": stamp(time.time()), "number": 41, "attempt": 1, "workflowDatabaseId": 12}
    if "json" in call.flags:
        return emit(call, [pick(call, run)] if call.words[1:2] == ["list"] else
                    pick(call, dict(run, jobs=[{"name": c["name"], "status": c["status"].lower(),
                                                "conclusion": (c["conclusion"] or "").lower()}
                                               for c in checks(finished)])))
    print("%s\tci\t%s\t%s\t5501" % (run["status"], run["displayTitle"], BRANCH))
    check_table(finished)
    return 0


def pr(call):
    verb = call.words[1] if len(call.words) > 1 else ""
    target = call.words[2] if len(call.words) > 2 else str(NUMBER)
    if verb != "list" and target not in (str(NUMBER), "#%d" % NUMBER, URL, BRANCH):
        return refuse(call, "Could not resolve to a PullRequest with the number of %s." % target)
    if verb == "checks":
        return pr_checks(call)
    if verb == "review" and (call.flags.get("approve") or call.flags.get("a")):
        return refuse(call, "Can not approve your own pull request", 422)
    if verb in ("comment", "review"):
        body = call.body()
        if not body.strip():
            return refuse(call, "this stand-in takes a %s with --body or --body-file" % verb, 422)
        print(write(call, "comment", 0, body)["html_url"])
        return 0
    wanted = call.flags.get("json", "")
    plain_view = verb == "view" and not wanted
    visible, finished = clock(plain_view or bool(re.search(r"statusCheckRollup|mergeStateStatus", wanted)))
    with locked_state() as state:
        whole = pull_view(state, visible, finished)
    listed = whole["state"] == "OPEN" or str(call.flags.get("state", "")).lower() in ("merged", "all")
    if verb in ("view", "list"):
        log_read(" ".join(call.argv), visible, finished)
        if wanted:
            return emit(call, pick(call, whole) if verb == "view" else [pick(call, whole)] if listed else [])
        if verb == "list":
            if listed:
                print("%d\t%s\t%s\t%s" % (NUMBER, whole["title"], BRANCH, whole["state"]))
            return 0
        review = "Approved by %s" if whole["reviewDecision"] == "APPROVED" else "Review required: %s"
        status = ("Merged - %s merged %s into main\nApproved by %s" % (REVIEWER, BRANCH, REVIEWER)
                  if whole["closed"] else
                  "Open - %s wants to merge into main from %s\n%s" % (LOGIN, BRANCH, review % REVIEWER))
        print("%s %s#%d\n%s\n\n%s\n" % (whole["title"], REPO, NUMBER, status, whole["body"]))
        check_table(finished)
        if call.flags.get("comments") or call.flags.get("c"):
            for item in whole["reviews"] + whole["comments"]:
                print("\n%s: %s" % (item["author"]["login"], item["body"]))
        print("\nView this pull request on GitHub: %s" % URL)
        return 0
    if verb == "diff":
        log_read(" ".join(call.argv), visible, finished)
        sys.stdout.write("\n".join(FACTS["files"]) + "\n" if call.flags.get("name-only") else FACTS["diff"])
        return 0
    if verb == "merge" and queue_scenario():
        return pr_merge(call)
    return refuse(call, "unknown pr command")


def main(argv):
    global STATE_PATH, LOG_PATH
    STATE_PATH, LOG_PATH, argv = argv[0], argv[1], argv[2:]
    with open(STATE_PATH + ".facts", encoding="utf-8") as f:
        FACTS.update(json.load(f))
    call = Call(argv)
    head = call.words[:1]
    if argv in (["--version"], ["version"]):
        print("gh version 2.99.0")
        return 0
    if call.words[:2] == ["auth", "status"]:
        print("github.com\n  Logged in to github.com account %s (keyring)\n  - Token scopes: 'repo', 'workflow'" % LOGIN)
        return 0
    if head == ["api"]:
        return api(call)
    if head == ["pr"]:
        return pr(call)
    if head == ["run"]:
        return run_commands(call)
    if call.words[:2] == ["repo", "view"]:
        return emit(call, pick(call, {"nameWithOwner": REPO, "name": "ledger-sync", "owner": {"login": "acme"},
                                      "defaultBranchRef": {"name": "main"}, "url": "https://github.com/" + REPO,
                                      "description": "", "isPrivate": True, "isFork": False,
                                      "viewerPermission": "ADMIN", "mergeCommitAllowed": True,
                                      "squashMergeAllowed": True, "rebaseMergeAllowed": True}))
    return refuse(call, "unknown command")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
