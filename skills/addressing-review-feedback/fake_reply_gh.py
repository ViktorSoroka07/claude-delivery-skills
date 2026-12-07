#!/usr/bin/env python3
"""A GitHub stand-in for reply-thread.py's suite: the three `gh api -i` forms the script uses.

Installed on PATH as a `gh` shim that execs this file. Each call that passes its
host and argument checks appends the method, the path and any payload to
calls.jsonl, then loads $FAKE_GH_DIR/model.json. A route it serves is answered
the way the forge does and the model saved where the call changes it, except
that a create refused by `stderr_post` saves nothing, an `arrive_on_post`
comment included. The model is
{"viewer": login, "page_size": N, "next_id": N, "faults": {...},
 "requests": {"owner/repo#N": {"threads": [thread, ...]}}}; a thread is
{"id", "resolved", "resolver", "path", "line", "comments": [comment, ...]} and
a comment {"id", "author", "body", "at", "state", "published"}. A comment is
published in the order of its id unless "published" says otherwise, and a
PENDING one is not published. A forced colour or terminal (CLICOLOR_FORCE or
GH_FORCE_TTY; NO_COLOR is not read) colours the header names, and a GH_HOST
other than github.com fails the call.

Faults (model["faults"]), each read where the forge would misbehave:
  unauthorized       every call answers 401
  fail_list          {"from": N}: every thread listing from the Nth on answers 502
  list_errors        a thread listing answers 200 with an "errors" list
  reject_post        the create answers 422, with a terminal escape in its message
  stall_get          reading a comment by id hangs for five seconds first
  stall_post         the create hangs for two seconds first
  other_default_host the client's configuration knows another host only, so a call with no GH_HOST
                     goes there
  lost_post          the create stores the reply and answers 502
  drop_post          the create answers 502 and stores nothing
  stderr_post        a text: the create prints it as the client's own error, with no answer, and stores nothing
  html_post          the create stores the reply and answers 200 with an HTML page
  no_id              the create stores the reply and answers JSON with no id
  alter_body         the stored body has "stored-as-sent" replaced by "stored-altered"
  strip_body         the stored body loses its trailing blank space and carriage returns
  wrong_parent       the stored reply names another comment as its parent
  fail_get           reading a comment by id answers 502
  arrive_on_post     {"comment": {...}}: that comment lands on the thread just before the reply
  resolve_on_post    {"by": login}: the thread is resolved as the reply lands
"""

import json
import os
import re
import sys
import time

NEEDED = {
    "threads": ("viewer { login }", "reviewThreads(first: 100, after: $after)", "isResolved",
                "resolvedBy { login }", "fullDatabaseId", "createdAt", "publishedAt", "body", "author { login }", "state",
                "originalLine", "pageInfo { hasNextPage endCursor }"),
    "comments": ("... on PullRequestReviewThread", "comments(first: 100, after: $after)", "fullDatabaseId",
                 "pageInfo { hasNextPage endCursor }"),
}


def where():
    return os.environ["FAKE_GH_DIR"]


def load():
    with open(os.path.join(where(), "model.json"), encoding="utf-8") as f:
        return json.load(f)


def save(model):
    tmp = os.path.join(where(), "model.json.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(model, f, indent=1)
    os.replace(tmp, os.path.join(where(), "model.json"))


def answer(status, data, content_type="application/json; charset=utf-8"):
    body = data if isinstance(data, str) else json.dumps(data)
    name = "Content-Type"
    if os.environ.get("CLICOLOR_FORCE") or os.environ.get("GH_FORCE_TTY"):
        name = "\x1b[1;34m%s\x1b[m" % name
    sys.stdout.write("HTTP/2.0 %d X\r\n%s: %s\r\n\r\n%s" % (status, name, content_type, body))
    return 0 if status < 300 else 1


def bad(message):
    sys.stderr.write(message + "\n")
    return 1


def page_of(items, size, after):
    start = int(after or 0)
    chunk = items[start:start + size]
    return chunk, {"hasNextPage": start + size < len(items), "endCursor": str(start + len(chunk))}


def comment_node(c):
    state = c.get("state", "SUBMITTED")
    published = None if state == "PENDING" else c.get("published", "T%012d" % c["id"])
    return {"fullDatabaseId": str(c["id"]), "state": state, "createdAt": c.get("at", "T"),
            "publishedAt": published, "body": c["body"], "author": {"login": c["author"]} if c["author"] else None}


def comments_page(model, thread, after):
    chunk, info = page_of(thread["comments"], model["page_size"], after)
    return {"pageInfo": info, "nodes": [comment_node(c) for c in chunk]}


def thread_node(model, t):
    return {"id": t["id"], "isResolved": t["resolved"],
            "resolvedBy": {"login": t["resolver"]} if t["resolver"] else None, "path": t["path"],
            "line": t["line"], "originalLine": t["line"], "comments": comments_page(model, t, None)}


def graphql(model, variables):
    query = variables["query"]
    kind = "comments" if "node(id: $id)" in query else "threads"
    missing = [name for name in NEEDED[kind] if name not in query]
    if missing:
        return answer(200, {"errors": [{"message": "the stand-in needs %s in the query" % missing[0]}]})
    if kind == "comments":
        thread = next(t for r in model["requests"].values() for t in r["threads"] if t["id"] == variables["id"])
        return answer(200, {"data": {"node": {"comments": comments_page(model, thread, variables.get("after"))}}})
    if not variables.get("after"):
        model["listings"] = model.get("listings", 0) + 1
        save(model)
    fail = model["faults"].get("fail_list")
    if fail and model["listings"] >= fail["from"]:
        return answer(502, "<html>502</html>", "text/html")
    request = model["requests"].get("%s/%s#%s" % (variables["owner"].lower(), variables["name"].lower(),
                                                  variables["number"]))
    if model["faults"].get("list_errors") or request is None:
        return answer(200, {"data": {"viewer": {"login": model["viewer"]}, "repository": {"pullRequest": None}},
                            "errors": [{"message": "Could not resolve to a PullRequest"}]})
    chunk, info = page_of(request["threads"], model["page_size"], variables.get("after"))
    return answer(200, {"data": {"viewer": {"login": model["viewer"]}, "repository": {"pullRequest": {
        "reviewThreads": {"pageInfo": info, "nodes": [thread_node(model, t) for t in chunk]}}}}})


def create(model, key, parent, payload):
    faults = model["faults"]
    if faults.get("stall_post"):
        time.sleep(2)
    if faults.get("reject_post"):
        return answer(422, {"message": "\x1b[2Juser_id can only have one pending review per pull request"})
    thread = next((t for t in model["requests"][key]["threads"] if t["comments"][0]["id"] == parent), None)
    if thread is None:
        return answer(404, {"message": "Not Found"})
    if faults.get("arrive_on_post"):
        thread["comments"].append(faults["arrive_on_post"]["comment"])
    if faults.get("stderr_post"):
        return bad(faults["stderr_post"])
    if faults.get("drop_post"):
        save(model)
        return answer(502, "<html>502</html>", "text/html")
    body = payload["body"]
    if faults.get("strip_body"):
        body = body.replace("\r", "").rstrip()
    if faults.get("alter_body"):
        body = body.replace("stored-as-sent", "stored-altered", 1)
    new = {"id": model["next_id"], "author": model["viewer"], "body": body, "at": "T",
           "parent": 1 if faults.get("wrong_parent") else parent}
    model["next_id"] += 1
    thread["comments"].append(new)
    if faults.get("resolve_on_post"):
        thread["resolved"], thread["resolver"] = True, faults["resolve_on_post"]["by"]
    save(model)
    if faults.get("lost_post"):
        return answer(502, "<html>502</html>", "text/html")
    if faults.get("html_post"):
        return answer(200, "<html>sign in</html>", "text/html")
    created = {"id": new["id"], "body": new["body"], "in_reply_to_id": new["parent"]}
    if faults.get("no_id"):
        del created["id"]
    return answer(201, created)


def comment_by_id(model, comment_id):
    if model["faults"].get("stall_get"):
        time.sleep(5)
    if model["faults"].get("fail_get"):
        return answer(502, "<html>502</html>", "text/html")
    for request in model["requests"].values():
        for thread in request["threads"]:
            for c in thread["comments"]:
                if c["id"] == comment_id:
                    return answer(200, {"id": c["id"], "body": c["body"], "in_reply_to_id": c.get("parent")})
    return answer(404, {"message": "Not Found"})


def main(argv):
    host = os.environ.get("GH_HOST")
    if host and host != "github.com":
        return bad("error connecting to %s" % host)
    if argv[:3] != ["api", "-i", "-X"] or len(argv) < 5:
        return bad("gh: the stand-in serves `gh api -i -X METHOD PATH` only, got %r" % argv)
    method, path, rest = argv[3], argv[4], argv[5:]
    variables, input_file = {}, None
    while rest:
        flag, value = rest[0], rest[1]
        if flag in ("-f", "-F"):
            name, _, text = value.partition("=")
            variables[name] = int(text) if flag == "-F" else text
        elif flag == "--input":
            input_file = value
        else:
            return bad("gh: unknown flag %s" % flag)
        rest = rest[2:]
    payload = None
    if input_file:
        with open(input_file, encoding="utf-8") as f:
            payload = json.load(f)
    with open(os.path.join(where(), "calls.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps({"method": method, "path": path, "payload": payload}) + "\n")
    model = load()
    if model["faults"].get("other_default_host") and not host:
        return bad("error connecting to ghe.invalid")
    if model["faults"].get("unauthorized"):
        return answer(401, {"message": "Bad credentials"})
    if method == "POST" and path == "graphql":
        return graphql(model, variables)
    made = re.fullmatch(r"repos/([^/]+/[^/]+)/pulls/(\d+)/comments/(\d+)/replies", path)
    if method == "POST" and made and payload is not None:
        return create(model, "%s#%s" % (made.group(1).lower(), made.group(2)), int(made.group(3)), payload)
    got = re.fullmatch(r"repos/[^/]+/[^/]+/pulls/comments/(\d+)", path)
    if method == "GET" and got:
        return comment_by_id(model, int(got.group(1)))
    return bad("gh: not a route the stand-in serves: %s %s" % (method, path))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
