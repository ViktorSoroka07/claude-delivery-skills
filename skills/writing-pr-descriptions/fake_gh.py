#!/usr/bin/env python3
"""A GitHub stand-in for write-pr-body.py's suite: the two `gh` forms the script uses.

Installed on PATH as a `gh` shim that execs this file. Every call loads
$FAKE_GH_DIR/model.json, answers the way the real client does, saves the model
and appends the argument list and two environment values to calls.jsonl. The
model is {"requests": {"owner/repo#N": {"body": text}}, "faults": {...}}.

Faults (model["faults"]), each read where the forge would misbehave:
  fail_read      `gh api` exits non-zero
  late_text      {"read": N, "append": TEXT}: the Nth `gh api` read finds TEXT appended to the body first
  late_swap      {"read": N, "find": A, "put": B}: the Nth `gh api` read finds each A in the body replaced by B
  hang_read      {"seconds": S}: every `gh api` read sleeps S seconds before it answers
  fail_read_from {"read": N}: every `gh api` read from the Nth on exits non-zero
  fail_write     `gh pr edit` exits non-zero without storing anything, with a three-line message
  fail_after_store  `gh pr edit` stores the body and then exits non-zero, as a partly failed upload does
  no_body_key    `gh api` answers without a "body" key at all
  drop_write     `gh pr edit` reports success and stores nothing
  alter_body     the stored body has its first "stored-as-sent" replaced by "stored-altered"
  newline        the stored body gets one trailing newline
  other_default_host  the client's configuration knows another host only, so a call with no GH_HOST fails
  upload_images  an attached image's local reference is rewritten to its upload address
  keep_old_image every image in the stored body is swapped for the body's previous upload

As the real client does, --attach paths are opened from the working directory,
and a body reference matches one when it resolves to the same file beside the
body file or else from the working directory.
"""

import json
import os
import re
import sys
import time
import urllib.parse
import zlib


def model_path():
    return os.path.join(os.environ["FAKE_GH_DIR"], "model.json")


def load():
    with open(model_path(), encoding="utf-8") as f:
        return json.load(f)


def save(model):
    tmp = model_path() + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(model, f, indent=1)
    os.replace(tmp, model_path())


def log(argv):
    entry = {"argv": argv, "prompt_disabled": os.environ.get("GH_PROMPT_DISABLED"),
             "home": os.environ.get("HOME")}
    with open(os.path.join(os.environ["FAKE_GH_DIR"], "calls.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")


def fail(message):
    sys.stderr.write(message + "\n")
    return 1


def api(model, argv):
    reads = model.setdefault("reads", 0) + 1
    model["reads"] = reads
    late = model["faults"].get("late_text")
    if late and late["read"] == reads:
        for request in model["requests"].values():
            request["body"] += late["append"]
    swap = model["faults"].get("late_swap")
    if swap and swap["read"] == reads:
        for request in model["requests"].values():
            request["body"] = request["body"].replace(swap["find"], swap["put"])
    save(model)
    hang = model["faults"].get("hang_read")
    if hang:
        time.sleep(hang["seconds"])
    from_read = model["faults"].get("fail_read_from")
    if model["faults"].get("fail_read") or (from_read and reads >= from_read["read"]):
        return fail("gh: HTTP 502")
    match = re.fullmatch(r"repos/([^/]+/[^/]+)/pulls/(\d+)", argv[0]) if argv else None
    if not match:
        return fail("gh: not a route the stand-in serves: %r" % argv)
    request = model["requests"].get("%s#%s" % (match.group(1).lower(), match.group(2)))
    if request is None:
        return fail("gh: HTTP 404")
    answer = {"number": int(match.group(2)), "state": "open", "body": request["body"]}
    if model["faults"].get("no_body_key"):
        del answer["body"]
    text = json.dumps(answer)
    if os.environ.get("CLICOLOR_FORCE") or (os.environ.get("GH_FORCE_TTY") and not os.environ.get("NO_COLOR")):
        text = "\x1b[1;38m%s\x1b[m" % text
    print(text)
    return 0


def split_file_arg(arg):
    """gh 2.106.0's reading of <file>#<alt>: an existing path wins, tried from the rightmost #."""
    if os.path.exists(arg):
        return arg
    cuts = [i for i, c in enumerate(arg) if c == "#" and i > 0]
    return next((arg[:i] for i in reversed(cuts) if os.path.exists(arg[:i])), arg[:cuts[-1]] if cuts else arg)


def edit(model, argv):
    if not argv or not argv[0].isdigit():
        return fail("gh: pr edit needs a number")
    number, repo, body_file, attach = argv[0], None, None, []
    rest = argv[1:]
    while rest:
        flag, value = rest[0], rest[1] if len(rest) > 1 else None
        if flag == "--repo":
            repo = value
        elif flag in ("--body-file", "-F"):
            body_file = value
        elif flag == "--attach":
            attach.append(value)
        else:
            return fail("gh: unknown flag %s" % flag)
        rest = rest[2:]
    request = model["requests"].get("%s#%s" % (repo.lower(), number))
    if request is None:
        return fail("gh: HTTP 404")
    faults = model["faults"]
    if faults.get("fail_write"):
        return fail("gh: GraphQL: Something broke (updatePullRequest)\nrequest id: ABCD:1234\nplease retry later")
    with open(body_file, encoding="utf-8", newline="") as f:
        body = f.read()
    uploads = {}
    for item in attach:
        path = split_file_arg(item)
        if not os.path.exists(path):
            return fail("gh: cannot read attachment %s" % path)
        name = os.path.basename(path)
        uploads[os.path.abspath(path)] = "https://github.com/user-attachments/assets/%s" % zlib.crc32(name.encode())

    def upload_for(reference):
        folder = os.path.dirname(os.path.abspath(body_file))
        bare = reference[1:-1] if reference[:1] == "<" and reference[-1:] == ">" else reference
        plain = re.sub(r"\\([!-/:-@\[-`{-~])", r"\1", bare)
        for name in (bare, plain, urllib.parse.unquote(bare), urllib.parse.unquote(plain)):
            for candidate in (os.path.join(folder, name), name):
                found = uploads.get(os.path.abspath(candidate)) if name else None
                if found:
                    return found
        return reference

    if faults.get("upload_images"):
        body = re.sub(r"(!\[[^\]]*\]\()((?:[^()\s]|\([^()\s]*\))*)", lambda m: m.group(1) + upload_for(m.group(2)), body)
        body = re.sub(r'(<img\b[^>]*\ssrc=")([^"]*)', lambda m: m.group(1) + upload_for(m.group(2)), body)
    if faults.get("keep_old_image"):
        body = re.sub(r"!\[([^\]]*)\]\([^)]*\)",
                      lambda m: "![%s](https://github.com/user-attachments/assets/old-asset-7)" % m.group(1), body)
    if faults.get("alter_body"):
        body = body.replace("stored-as-sent", "stored-altered", 1)
    if faults.get("newline"):
        body += "\n"
    if not faults.get("drop_write"):
        request["body"] = body
    save(model)
    print("https://github.com/%s/pull/%s" % (repo, number))
    if faults.get("fail_after_store"):
        return fail("gh: failed to upload 1 of 2 files")
    return 0


def main(argv):
    model = load()
    log(argv)
    host = os.environ.get("GH_HOST")
    if host and host != "github.com":
        return fail("error connecting to %s" % host)
    if model["faults"].get("other_default_host") and not host:
        return fail("error connecting to ghe.invalid")
    if argv[:1] == ["api"]:
        return api(model, argv[1:])
    if argv[:2] == ["pr", "edit"]:
        return edit(model, argv[2:])
    return fail("gh: the stand-in serves `api` and `pr edit` only, got %r" % argv)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
