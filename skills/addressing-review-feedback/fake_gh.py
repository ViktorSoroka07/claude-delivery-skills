#!/usr/bin/env python3
"""A GitHub stand-in for watch-pr.py's suite, installed on PATH as `gh`.

Every call's argument list is appended to calls.jsonl before it is handled. A
call past the host and argument checks loads the request model from
$FAKE_FORGE_DIR/model.json, answers the way `gh api` does for the forms the
script uses, and, unless `other_default_host` refuses it, saves the model. The
model moves on its own clock: each GraphQL read of the request's state is one
tick, and every timeline entry whose `at` has been reached is applied before
that read is answered, so a fixture says what the forge looks like at the third poll and the script cannot
outrun it. A timeline entry has `set` (top-level keys replaced) and `append`
({list name: item}).

The stand-in interprets what it is sent and never echoes: it refuses flags and
paths `gh api` refuses, honours `per_page` up to 100 as GitHub does, pages the
check rollup by cursor, and answers a GraphQL query only if it names every field
the answer carries. A query naming `reviewThreads` is the thread listing: it
reads no tick, pages the model's `threads` by the query's own `first:`, gives
each thread the first or last N of its comments as its `comments(...)` asks, and answers the
model's `merge_state` and `login` as the merge state and the viewer. Faults: `fail_reads` (a list; each entry fails `count` calls, with an
optional `message`, once `after` polls have finished), `stall` (a call that passes the host
and argument checks, `other_default_host` and `unauthenticated` sleeps `seconds` first),
`unauthenticated`, `no_user`, `threads_null` (the thread listing answers a null request),
`before_threads` ({list name: item}, appended once just before the first thread listing is answered)
and `other_default_host` (the client's configuration knows another
host only, so a call with no GH_HOST goes there and fails). A GH_HOST other than github.com fails every call, and a forced colour (CLICOLOR_FORCE, or
GH_FORCE_TTY with NO_COLOR unset) colours the JSON.
"""

import json
import os
import re
import sys
import time

QUERY_FIELDS = ("state", "headRefOid", "isInMergeQueue", "statusCheckRollup", "contexts",
                "pageInfo", "hasNextPage", "endCursor", "__typename", "CheckRun", "StatusContext",
                "name", "status", "conclusion", "context", "$after")
THREAD_FIELDS = ("viewer", "login", "mergeStateStatus", "reviewThreads", "pageInfo", "hasNextPage",
                 "endCursor", "isResolved", "isOutdated", "path", "line", "originalLine", "comments",
                 "totalCount", "fullDatabaseId", "author", "$after")
ROLLUP_PAGE = 100
REST = {"pulls/%d/comments": "review_comments", "pulls/%d/reviews": "reviews",
        "issues/%d/comments": "issue_comments"}


def model_path():
    return os.path.join(os.environ["FAKE_FORGE_DIR"], "model.json")


def load():
    with open(model_path(), encoding="utf-8") as f:
        return json.load(f)


def save(model):
    tmp = model_path() + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(model, f, indent=1)
    os.replace(tmp, model_path())


def log(argv):
    with open(os.path.join(os.environ["FAKE_FORGE_DIR"], "calls.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps(argv) + "\n")


def fail(message, status=None):
    sys.stderr.write("gh: %s%s\n" % (message, " (HTTP %d)" % status if status else ""))
    return 1


def same_repo(model, owner, name):
    return [owner.lower(), name.lower()] == model["repo"].lower().split("/")


def tick(model):
    model["ticks"] = model.get("ticks", 0) + 1
    for entry in model.get("timeline", []):
        if entry["at"] <= model["ticks"] and not entry.get("applied"):
            entry["applied"] = True
            model.update(entry.get("set", {}))
            for key, item in entry.get("append", {}).items():
                model.setdefault(key, []).append(item)


def read_fault(model):
    """A scripted server error: each entry of `fail_reads` fails `count` calls once `after` polls
    have finished."""
    for fault in model.get("faults", {}).get("fail_reads", []):
        if fault["count"] > 0 and model.get("ticks", 0) >= fault.get("after", 0):
            fault["count"] -= 1
            return fault["status"], fault.get("message")
    return None


def check_node(check):
    if check["type"] == "CheckRun":
        return {"__typename": "CheckRun", "name": check["name"], "status": check["status"],
                "conclusion": check.get("conclusion")}
    return {"__typename": "StatusContext", "context": check["context"], "state": check["state"]}


def thread_node(thread, end, size):
    comments = thread["comments"][-size:] if end == "last" else thread["comments"][:size]
    comments = comments if size else []
    return {"id": thread["id"], "isResolved": thread["resolved"], "isOutdated": thread.get("outdated", False),
            "path": thread["path"], "line": thread.get("line"), "originalLine": thread.get("original_line"),
            "comments": {"totalCount": len(thread["comments"]), "nodes": [
                {"fullDatabaseId": str(c["id"]), "author": {"login": c["login"]} if c["login"] else None}
                for c in comments]}}


def threads(model, query, fields):
    """The viewer, the merge state and one page of review threads; the page size and the number of
    comments per thread are read from the query, as GitHub reads them."""
    for needed in THREAD_FIELDS:
        if needed not in query:
            return fail("Field '%s' doesn't exist on the query" % needed)
    first = re.search(r"reviewThreads\(first: (\d+)", query)
    some = re.search(r"comments\((first|last): (\d+)\)", query)
    if not first or not some:
        return fail("reviewThreads and comments each need first: or last: in this stand-in")
    landing = model.get("faults", {}).pop("before_threads", None)
    if landing:
        for key, item in landing.items():
            model.setdefault(key, []).append(item)
    if model.get("faults", {}).get("threads_null"):
        emit({"data": {"viewer": {"login": model["login"]}, "repository": {"pullRequest": None}}})
        return 0
    size = min(int(first.group(1)), 100)
    after = int(fields["after"]) if fields.get("after") else 0
    every = model.get("threads", [])
    page = every[after:after + size]
    more = after + size < len(every)
    pull = {"mergeStateStatus": model["merge_state"], "reviewThreads": {
        "pageInfo": {"hasNextPage": more, "endCursor": str(after + size) if page else None},
        "nodes": [thread_node(t, some.group(1), int(some.group(2))) for t in page]}}
    emit({"data": {"viewer": {"login": model["login"]}, "repository": {"pullRequest": pull}}})
    return 0


def graphql(model, fields):
    query = fields.get("query", "")
    if not same_repo(model, fields.get("owner", ""), fields.get("name", "")) or \
            fields.get("number") != str(model["number"]):
        return fail("Could not resolve to a PullRequest with the number of %s." % fields.get("number"))
    if "reviewThreads" in query:
        return threads(model, query, fields)
    for needed in QUERY_FIELDS:
        if needed not in query:
            return fail("Field '%s' doesn't exist on the query" % needed)
    after = int(fields["after"]) if fields.get("after") else 0
    if not fields.get("after"):
        tick(model)
    checks = model.get("checks", [])
    page = checks[after:after + ROLLUP_PAGE]
    rollup = None
    if checks:
        more = after + ROLLUP_PAGE < len(checks)
        rollup = {"contexts": {"pageInfo": {"hasNextPage": more, "endCursor": str(after + ROLLUP_PAGE)},
                               "nodes": [check_node(c) for c in page]}}
    pull = {"state": model["state"], "headRefOid": model["head"], "isInMergeQueue": model["in_queue"],
            "commits": {"nodes": [{"commit": {"statusCheckRollup": rollup}}]}}
    emit({"data": {"repository": {"pullRequest": pull}}})
    return 0


def render(kind, item):
    out = {"id": item["id"], "user": {"login": item["login"]}, "body": item.get("body", "")}
    if kind == "review_comments":
        out.update(path=item["path"], line=item.get("line"), in_reply_to_id=item.get("in_reply_to_id"))
    if kind == "reviews":
        out["state"] = item["state"]
    return out


def rest(model, path):
    route, _, query = path.partition("?")
    params = dict(p.split("=", 1) for p in query.split("&") if "=" in p)
    prefix = "repos/%s/" % model["repo"]
    route = re.sub("^" + re.escape(prefix), prefix, route, flags=re.I)
    if route == "user":
        if model.get("faults", {}).get("no_user"):
            return fail("Resource not accessible by integration", 403)
        emit({"login": model["login"]})
        return 0
    if not route.startswith(prefix):
        return fail("Not Found", 404)
    for template, kind in REST.items():
        if route[len(prefix):] == template % model["number"]:
            per_page = min(int(params.get("per_page", "30")), 100)
            page = int(params.get("page", "1"))
            items = [render(kind, i) for i in model.get(kind, [])]
            emit(items[(page - 1) * per_page: page * per_page])
            return 0
    return fail("Not Found", 404)


def forced_colour():
    env = os.environ
    return bool(env.get("CLICOLOR_FORCE") or (env.get("GH_FORCE_TTY") and not env.get("NO_COLOR")))


def emit(data):
    text = json.dumps(data)
    sys.stdout.write("\x1b[1;38m%s\x1b[m" % text if forced_colour() else text)


def main(argv):
    log(argv)
    host = os.environ.get("GH_HOST")
    if host and host != "github.com":
        sys.stderr.write("error connecting to %s\n" % host)
        return 1
    if not argv or argv[0] != "api":
        sys.stderr.write("unknown command %r for \"gh\"\n" % (argv[0] if argv else ""))
        return 1
    method = None
    fields = {}
    path = None
    args = argv[1:]
    i = 0
    while i < len(args):
        arg = args[i]
        if arg in ("-X", "--method", "-f", "--raw-field", "-F", "--field", "--input"):
            if i + 1 >= len(args):
                sys.stderr.write("flag needs an argument: %s\n" % arg)
                return 1
            i += 1
            if arg in ("-X", "--method"):
                method = args[i].upper()
            elif arg != "--input":
                name, _, value = args[i].partition("=")
                fields[name] = value
        elif arg.startswith("-"):
            sys.stderr.write("unknown flag: %s\n" % arg)
            return 1
        elif path is None:
            path = arg
        else:
            sys.stderr.write("accepts 1 arg(s), received %d\n" % len(args))
            return 1
        i += 1
    if path is None:
        sys.stderr.write("accepts 1 arg(s), received 0\n")
        return 1
    model = load()
    if model.get("faults", {}).get("other_default_host") and not host:
        sys.stderr.write("error connecting to ghe.invalid\n")
        return 1
    try:
        if model.get("faults", {}).get("unauthenticated"):
            return fail("Bad credentials", 401)
        stall = model.get("faults", {}).get("stall")
        if stall:
            save(model)
            time.sleep(stall["seconds"])
        failed = read_fault(model)
        if failed:
            status, message = failed
            return fail(message or ("Bad Gateway" if status == 502 else "Error"), status)
        if path == "graphql":
            return graphql(model, fields)
        if method not in (None, "GET"):
            return fail("the stand-in serves reads only", 405)
        if re.match(r"^graphql", path):
            return fail("Not Found", 404)
        return rest(model, path)
    finally:
        save(model)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
