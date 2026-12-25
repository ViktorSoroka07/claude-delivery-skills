#!/usr/bin/env python3
"""Fixture suite for reply-thread.py, run against fake_reply_gh.py.

    python3 test_reply_thread.py           # every test, the vocabulary check and the coverage check
    python3 test_reply_thread.py NAME ...  # the named tests only ("vocabulary" names the check)

Prints one PASS or FAIL line per named assertion; mutate_reply_thread.py reads
those lines. REPLY_THREAD_SCRIPT names the script under test (default: the
sibling), which is how the mutation sweep tests a scratch copy.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.environ.get("REPLY_THREAD_SCRIPT", os.path.join(HERE, "reply-thread.py"))
FORGE = os.path.join(HERE, "fake_reply_gh.py")
REPO = "owner/repo"
ME = "pr-owner"

EXPECTED_VOCAB = [
    "POSTED", "POSTED-CROSSED", "DRY-RUN", "BAD-REQUEST", "UNSUPPORTED-FORGE", "BAD-BODY", "NO-THREAD",
    "NEW-REPLY", "DRAFT-ON-THREAD", "RESOLUTION-CHANGED", "SEEN-NOT-IN-THREAD", "AUTH-REFUSED", "UNVERIFIED", "REJECTED",
    "UNCERTAIN", "READBACK-DIFFERS",
]

CREATED = []
SEEN = set()
FAILURES = []


def check(label, ok, detail=""):
    print("%s %s" % ("PASS" if ok else "FAIL", label))
    if not ok:
        FAILURES.append(label)
        if detail:
            print("  " + detail.replace("\n", "\n  "))


def comment(cid, author, body, **more):
    return dict({"id": cid, "author": author, "body": body, "at": "yesterday"}, **more)


def thread(tid, *comments, **more):
    return dict({"id": tid, "resolved": False, "resolver": None, "path": "src/a.py", "line": 7,
                 "comments": list(comments)}, **more)


def finding():
    return thread("PRRT_one", comment(100, "review-bot", "A finding on line 7."),
                  comment(101, "a-person", "An earlier answer."))


def other():
    return thread("PRRT_two", comment(200, "review-bot", "A different finding."), path="src/b.py")


class Fixture:
    def __init__(self, threads=None, faults=None, page_size=100):
        self.root = tempfile.mkdtemp(prefix="reply-thread-test-")
        CREATED.append(self.root)
        self.bin = os.path.join(self.root, "bin")
        self.forge = os.path.join(self.root, "forge")
        for d in ("bin", "forge", "home", "tmp", "work"):
            os.makedirs(os.path.join(self.root, d))
        shim = os.path.join(self.bin, "gh")
        with open(shim, "w") as f:
            f.write('#!/bin/sh\nexec "%s" "%s" "$@"\n' % (sys.executable, FORGE))
        os.chmod(shim, 0o755)
        self.ssh()
        self.save({"viewer": ME, "page_size": page_size, "next_id": 900, "faults": faults or {},
                   "requests": {"%s#5" % REPO: {"threads": threads or [finding(), other()]}}})

    def ssh(self, answer='echo "hostname ${name#*@}"'):
        """The stand-in `ssh`: the real one reads the user's configuration whatever HOME says."""
        shim = os.path.join(self.bin, "ssh")
        with open(shim, "w") as f:
            f.write("#!/bin/sh\nfor word; do [ \"$seen\" ] && { name=$word; break; }; [ \"$word\" = -- ] && seen=1; done\n"
                    "echo 'host stand-in'\n%s\n" % answer)
        os.chmod(shim, 0o755)

    def load(self):
        with open(os.path.join(self.forge, "model.json"), encoding="utf-8") as f:
            return json.load(f)

    def save(self, model):
        with open(os.path.join(self.forge, "model.json"), "w", encoding="utf-8") as f:
            json.dump(model, f)

    def thread(self, tid="PRRT_one"):
        return next(t for t in self.load()["requests"]["%s#5" % REPO]["threads"] if t["id"] == tid)

    def calls(self):
        try:
            with open(os.path.join(self.forge, "calls.jsonl"), encoding="utf-8") as f:
                return [json.loads(line) for line in f]
        except FileNotFoundError:
            return []

    def posts(self):
        return [c for c in self.calls() if c["path"].endswith("/replies")]

    def body(self, text="Fixed: stored-as-sent.\n", name="reply.md", encoding="utf-8"):
        path = os.path.join(self.root, name)
        with open(path, "wb") as f:
            f.write(text.encode(encoding) if isinstance(text, str) else text)
        return path

    def env(self):
        return {"PATH": self.bin + ":/usr/bin:/bin", "HOME": os.path.join(self.root, "home"),
               "TMPDIR": os.path.join(self.root, "tmp"), "FAKE_GH_DIR": self.forge,
               "GIT_CONFIG_NOSYSTEM": "1"}

    def run(self, *argv, cwd=None, extra=None):
        proc = subprocess.run([sys.executable, SCRIPT] + list(argv), capture_output=True,
                              env=dict(self.env(), **(extra or {})), timeout=120,
                              cwd=cwd or os.path.join(self.root, "work"))
        out = proc.stdout.decode("utf-8", "replace")
        status = out.strip().splitlines()[-1].split(" ", 1)[0] if out.strip() else ""
        SEEN.add(status)
        return proc.returncode, out, status, proc.stderr.decode("utf-8", "replace")

    def argv(self, named="100", seen="101", body=None, request="5", repo=REPO):
        argv = [request, named, "--seen", seen, "--body-file", body or self.body(), "--retry-pause", "0"]
        if repo:
            argv += ["--repo", repo]
        return argv

    def reply(self, *flags, extra=None, **named):
        return self.run(*(self.argv(**named) + list(flags)), extra=extra)


def expect(label, got, status, code):
    check("%s: %s" % (label, status), got[2] == status and got[0] == code, got[1] + got[3])


def refused(label, fx, got, status):
    expect(label, got, status, 1)
    check("%s: no reply reached the stand-in" % label, not fx.posts())


# --- the passes ----------------------------------------------------------------


def test_posted():
    fx = Fixture()
    got = fx.reply()
    expect("an untouched thread", got, "POSTED", 0)
    stored = fx.thread()["comments"][-1]
    check("an untouched thread: the reply is stored on it, as the file holds it",
          stored["body"] == "Fixed: stored-as-sent.\n" and stored["author"] == ME, repr(stored))
    check("an untouched thread: the reply answers the thread's first comment",
          [p["path"] for p in fx.posts()] == ["repos/owner/repo/pulls/5/comments/100/replies"], str(fx.posts()))
    check("an untouched thread: the stored reply is read back by its id",
          any(c["method"] == "GET" and c["path"] == "repos/owner/repo/pulls/comments/900" for c in fx.calls()))
    check("an untouched thread: the status names the new comment and the thread",
          "comment 900 " in got[1] and "PRRT_one" in got[1], got[1])
    got = fx.reply()
    expect("the same command run again", got, "NEW-REPLY", 1)
    check("the same command run again: one reply in all", len(fx.posts()) == 1)


def test_named_by_a_reply():
    fx = Fixture()
    expect("a thread named by a later comment", fx.reply(named="101"), "POSTED", 0)
    check("a thread named by a later comment: the reply still answers the first",
          fx.posts()[0]["path"].endswith("/comments/100/replies"), str(fx.posts()))


def test_only_the_named_thread():
    busy = other()
    busy["comments"].append(comment(201, "a-person", "News on another thread."))
    fx = Fixture(threads=[busy, finding()])
    got = fx.reply()
    expect("news on another thread", got, "POSTED", 0)
    check("news on another thread: it is not shown", "News on another thread" not in got[1], got[1])


def test_saw_resolved():
    fx = Fixture(threads=[thread("PRRT_one", comment(100, "review-bot", "Old."), resolved=True,
                                 resolver="a-person")])
    expect("a resolved thread the caller saw resolved", fx.reply("--saw-resolved", seen="100"), "POSTED", 0)


def test_forge_trims():
    fx = Fixture(faults={"strip_body": True})
    got = fx.reply(body=fx.body("Two lines,\r\nstored-as-sent.\r\n\r\n"))
    expect("a forge that rewrites line endings and trailing blank lines", got, "POSTED", 0)


def test_paged():
    first = thread("PRRT_zero", comment(10, "review-bot", "Zero."))
    long_one = finding()
    long_one["comments"].append(comment(102, "a-person", "On the third page."))
    fx = Fixture(threads=[first, long_one], page_size=1)
    got = fx.reply(seen="101")
    refused("a newer comment on a later page of a thread on a later page", fx, got, "NEW-REPLY")
    check("a newer comment on a later page: its text is shown", "On the third page." in got[1], got[1])
    got = fx.reply(seen="102")
    expect("a paged thread read to its end", got, "POSTED", 0)


def test_dry_run():
    fx = Fixture()
    got = fx.reply("--dry-run")
    expect("a dry run", got, "DRY-RUN", 0)
    check("a dry run: nothing is posted", not fx.posts())
    got = fx.reply("--dry-run", seen="100")
    expect("a dry run over a newer comment", got, "NEW-REPLY", 1)


def clone(fx, origin):
    work = os.path.join(fx.root, "work")
    env = dict(os.environ, HOME=os.path.join(fx.root, "home"), GIT_CONFIG_NOSYSTEM="1")
    subprocess.run(["git", "init", "-q", work], check=True, env=env)
    subprocess.run(["git", "-C", work, "remote", "add", "origin", origin], check=True, env=env)


def test_origin():
    fx = Fixture()
    clone(fx, "https://github.com/owner/repo.git")
    expect("a number alone, in a clone of the repository", fx.reply(repo=None), "POSTED", 0)
    fx = Fixture()
    expect("a pull request URL", fx.reply(request="https://github.com/owner/repo/pull/5#discussion_r100",
                                          repo=None), "POSTED", 0)
    expect("a www.github.com request URL", Fixture().reply(request="https://www.github.com/owner/repo/pull/5",
                                                          repo=None), "POSTED", 0)
    fx = Fixture()
    clone(fx, "git@github.com-work:owner/repo.git")
    got = fx.reply(repo=None)
    refused("an origin under a host alias", fx, got, "UNSUPPORTED-FORGE")
    check("an origin under a host alias: --repo is named as the way on", "pass --repo" in got[1], got[1])
    fx = Fixture()
    fx.ssh("echo 'hostname github.com'")
    clone(fx, "git@github.com-work:owner/repo.git")
    expect("a number alone, under an ssh alias of github.com", fx.reply(repo=None), "POSTED", 0)


def test_crossed():
    fx = Fixture(faults={"arrive_on_post": {"comment": comment(300, "a-person", "I already fixed this.")}})
    got = fx.reply()
    expect("a comment that lands while the reply is sent", got, "POSTED-CROSSED", 0)
    check("a comment that lands while the reply is sent: it is shown", "I already fixed this." in got[1], got[1])
    check("a comment that lands while the reply is sent: the new reply is not shown as news",
          "comment 900 by" not in got[1], got[1])
    fx = Fixture(faults={"resolve_on_post": {"by": "a-person"}})
    got = fx.reply()
    expect("a thread resolved while the reply is sent", got, "POSTED-CROSSED", 0)
    check("a thread resolved while the reply is sent: who did it is shown", "resolved, by a-person" in got[1], got[1])


def test_unlisted_after_the_post():
    fx = Fixture(faults={"fail_list": {"from": 2}})
    got = fx.reply()
    expect("a listing that fails after the reply is read back", got, "POSTED-CROSSED", 0)
    check("a listing that fails after the reply: the status says what is unknown",
          "whether a comment crossed it is unknown" in got[1], got[1])


def test_environment():
    fx = Fixture()
    got = fx.reply(extra={"CLICOLOR_FORCE": "1", "GH_FORCE_TTY": "1", "GH_HOST": "ghe.invalid"})
    expect("a forced colour and another host in the environment", got, "POSTED", 0)
    fx = Fixture(faults={"other_default_host": True})
    expect("a client configured for another host only", fx.reply(), "POSTED", 0)


def started(fx):
    return subprocess.Popen([sys.executable, SCRIPT] + fx.argv(), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            env=fx.env(), cwd=os.path.join(fx.root, "work"))


def wait_for(fx, made):
    for _ in range(600):
        if any(made(c) for c in fx.calls()):
            break
        time.sleep(0.05)


def test_cut_off():
    fx = Fixture(faults={"stall_get": True})
    proc = started(fx)
    wait_for(fx, lambda c: c["method"] == "GET")
    proc.kill()
    out = proc.communicate(timeout=60)[0].decode("utf-8", "replace")
    check("a run cut off during the read-back: it had said the reply was sent",
          "sending the reply on comment 100" in out and "posted as comment 900" in out, out)
    fx = Fixture(faults={"stall_post": True})
    proc = started(fx)
    wait_for(fx, lambda c: c["path"].endswith("/replies"))
    proc.kill()
    out = proc.communicate(timeout=60)[0].decode("utf-8", "replace")
    check("a run cut off during the send: it had said not to rerun at once",
          "may still be in flight" in out and "only if the reply is still absent" in out, out)


def test_reader_gone():
    fx = Fixture(faults={"stall_post": True})
    proc = started(fx)
    proc.stdout.readline()
    proc.stdout.readline()
    proc.stdout.close()
    err = proc.stderr.read().decode("utf-8", "replace")
    proc.wait(timeout=60)
    check("a reader gone after the send: the reply is still read back",
          any(c["method"] == "GET" for c in fx.calls()), err)
    check("a reader gone after the send: a plain failure, no traceback",
          proc.returncode == 1 and "Traceback" not in err and "BrokenPipe" not in err, "%s %s" % (proc.returncode, err))


def test_no_reader():
    fx = Fixture()
    reading, writing = os.pipe()
    os.close(reading)
    proc = subprocess.run([sys.executable, SCRIPT] + fx.argv(), stdout=writing, stderr=subprocess.PIPE,
                          env=fx.env(), cwd=os.path.join(fx.root, "work"), timeout=120)
    os.close(writing)
    check("nobody reading before the send: nothing is posted", not fx.posts() and proc.returncode != 0,
          "%s %s" % (proc.returncode, proc.stderr.decode("utf-8", "replace")))


def test_long_path():
    deep = finding()
    deep["path"] = "src/" + "very_long_folder/" * 12 + "name.py"
    got = Fixture(threads=[deep]).reply("--dry-run")
    check("a long file path keeps its name and line", "very_long_folder/name.py:7, unresolved" in got[1], got[1])
    spaced = finding()
    spaced["path"] = "docs/My  Notes/a b.py"
    got = Fixture(threads=[spaced]).reply("--dry-run")
    check("a file path keeps its spacing", " on docs/My  Notes/a b.py:7, unresolved" in got[1], got[1])


def test_console_encoding():
    fresh = finding()
    fresh["comments"].append(comment(102, "a-person", "Черга порожня?"))
    got = Fixture(threads=[fresh]).reply(extra={"PYTHONIOENCODING": "cp1252"})
    check("a comment the console's encoding cannot spell is printed as written",
          got[2] == "NEW-REPLY" and "Черга порожня?" in got[1], got[1] + got[3])


def test_stdout_that_takes_no_blocking_mode():
    fx = Fixture()
    path = os.path.join(fx.root, "refusing")
    os.makedirs(path)
    with open(os.path.join(path, "sitecustomize.py"), "w", encoding="utf-8") as f:
        f.write("import os\n\n\ndef refuse(*_):\n    raise OSError(22, 'Invalid argument')\n\n\nos.set_blocking = refuse\n")
    expect("a stdout whose blocking mode cannot be set", fx.reply("--dry-run", extra={"PYTHONPATH": path}), "DRY-RUN", 0)


def test_slow_reader():
    long_one = finding()
    long_one["comments"].append(comment(102, "a-person", "x" * 300000))
    fx = Fixture(threads=[long_one])
    reading, writing = os.pipe()
    os.set_blocking(writing, False)
    proc = subprocess.Popen([sys.executable, SCRIPT] + fx.argv(), stdout=writing, stderr=subprocess.PIPE,
                            env=fx.env(), cwd=os.path.join(fx.root, "work"))
    os.close(writing)
    wait_for(fx, lambda c: c["path"] == "graphql")
    time.sleep(2)
    with os.fdopen(reading, "rb") as f:
        out = f.read().decode("utf-8", "replace")
    proc.communicate(timeout=60)
    lines = out.strip().splitlines()
    check("a slow reader on a non-blocking pipe still gets the status line",
          bool(lines) and lines[-1].startswith("NEW-REPLY "), out[-200:])


def test_closed_stdout():
    fx = Fixture()
    proc = subprocess.run([sys.executable, SCRIPT] + fx.argv(), stderr=subprocess.PIPE, env=fx.env(),
                          cwd=os.path.join(fx.root, "work"), timeout=120, preexec_fn=lambda: os.close(1))
    err = proc.stderr.decode("utf-8", "replace")
    check("a closed stdout: nothing is posted, and it says so without a traceback",
          proc.returncode == 1 and not fx.posts() and "nothing was posted" in err and "Traceback" not in err,
          "%s %s" % (proc.returncode, err))


# --- the refusals --------------------------------------------------------------


def test_newer_reply():
    fx = Fixture()
    got = fx.reply(seen="100")
    refused("a comment newer than the one read", fx, got, "NEW-REPLY")
    check("a newer comment: its author and text are shown",
          "comment 101 by a-person" in got[1] and "  | An earlier answer." in got[1], got[1])
    check("a newer comment: only what is newer is shown", "A finding on line 7." not in got[1], got[1])


def test_the_owner_answered():
    answered = finding()
    answered["comments"].append(comment(102, ME, "Do it by the rule: reject the empty value."))
    answered.update(resolved=True, resolver=ME)
    fx = Fixture(threads=[answered])
    got = fx.reply()
    refused("the signed-in account's own newer reply and resolution", fx, got, "NEW-REPLY")
    check("the account's own reply: it is shown, with the resolution",
          "reject the empty value" in got[1] and "now resolved, by %s" % ME in got[1], got[1])


def test_resolved_since():
    fx = Fixture(threads=[thread("PRRT_one", comment(100, "review-bot", "Old."), resolved=True,
                                 resolver="a-person")])
    got = fx.reply(seen="100")
    refused("a thread resolved since it was read", fx, got, "RESOLUTION-CHANGED")
    check("a thread resolved since: who did it, and the flag a rerun needs, are shown",
          "resolved, by a-person" in got[1] and "with --saw-resolved" in got[1], got[1])
    fx = Fixture()
    got = fx.reply("--saw-resolved")
    refused("a thread reopened since it was read", fx, got, "RESOLUTION-CHANGED")
    check("a thread reopened since: it says so", "reopened" in got[1] and "without --saw-resolved" in got[1], got[1])


def test_late_draft():
    late = finding()
    late["comments"] = [comment(100, "review-bot", "A finding."),
                        comment(101, "a-person", "Stop: leave this as it is.", published="T9"),
                        comment(102, "a-person", "Read before the draft was submitted.")]
    fx = Fixture(threads=[late])
    got = fx.reply(seen="102")
    refused("a draft submitted after the comment you read", fx, got, "NEW-REPLY")
    check("a draft submitted late: its text is shown, the comment read is not",
          "leave this as it is" in got[1] and "Read before the draft" not in got[1], got[1])
    expect("the late comment named as read", fx.reply(seen="101"), "POSTED", 0)


def test_unsubmitted_draft():
    drafting = finding()
    drafting["comments"].insert(1, comment(99, ME, "Half-written answer.", state="PENDING"))
    fx = Fixture(threads=[drafting])
    got = fx.reply()
    refused("an unsubmitted draft on the thread", fx, got, "DRAFT-ON-THREAD")
    check("an unsubmitted draft: it is shown as one",
          "Half-written answer." in got[1] and "a draft, not yet submitted" in got[1], got[1])
    got = fx.reply(seen="99")
    refused("a draft named as the comment read", fx, got, "SEEN-NOT-IN-THREAD")


def test_seen_elsewhere():
    fx = Fixture()
    got = fx.reply(seen="200")
    refused("a read comment that belongs to another thread", fx, got, "SEEN-NOT-IN-THREAD")
    check("a read comment that is not there: the thread is shown whole",
          "A finding on line 7." in got[1] and "An earlier answer." in got[1], got[1])


def test_no_thread():
    fx = Fixture()
    refused("a comment no thread holds", fx, fx.reply(named="999"), "NO-THREAD")


def test_bad_body():
    fx = Fixture()
    refused("an empty body", fx, fx.reply(body=fx.body(" \n\n")), "BAD-BODY")
    refused("a missing body file", fx, fx.reply(body=os.path.join(fx.root, "absent.md")), "BAD-BODY")
    refused("a body that is not UTF-8", fx, fx.reply(body=fx.body(b"\xff\xfe x", "bad.md")), "BAD-BODY")
    check("a bad body: the forge is never called", not fx.calls())


def test_bad_request():
    fx = Fixture()
    refused("a request that is no number", fx, fx.reply(request="five"), "BAD-REQUEST")
    refused("a number with no origin to read", fx, fx.reply(repo=None), "BAD-REQUEST")
    refused("a number alone with no git to ask", fx, fx.reply(repo=None, extra={"PATH": fx.bin}), "BAD-REQUEST")
    got = fx.reply(request="https://gitlab.com/owner/repo/pull/5", repo=None)
    refused("a request on another forge", fx, got, "UNSUPPORTED-FORGE")
    check("a request on another forge: the way to reply by hand is named", "by hand" in got[1], got[1])
    check("a refused request: the forge is never called", not fx.calls())


def test_usage():
    fx = Fixture()
    body = fx.body()
    for label, argv in (
        ("no --seen", ["5", "100", "--body-file", body]),
        ("no --body-file", ["5", "100", "--seen", "101"]),
        ("no thread", ["5", "--seen", "101", "--body-file", body]),
        ("a thread that is no number", ["5", "PRRT_one", "--seen", "101", "--body-file", body]),
        ("a timeout of zero", ["5", "100", "--seen", "101", "--body-file", body, "--timeout", "0"]),
        ("a timeout past an hour", ["5", "100", "--seen", "101", "--body-file", body, "--timeout", "1000000000"]),
    ):
        got = fx.run(*argv)
        check("%s: a usage error" % label, got[0] == 2 and "usage:" in got[3], got[1] + got[3])
    check("a usage error: the forge is never called", not fx.calls())


def test_credential():
    fx = Fixture(faults={"unauthorized": True})
    got = fx.reply()
    refused_read = got[2] == "AUTH-REFUSED" and got[0] == 1
    check("a refused credential: AUTH-REFUSED", refused_read, got[1])
    check("a refused credential: nothing is posted", not fx.posts())
    check("a refused credential: the status says nothing was posted",
          "nothing was posted" in got[1].strip().splitlines()[-1], got[1])


def test_unreadable():
    fx = Fixture(faults={"fail_list": {"from": 1}})
    got = fx.reply()
    refused("a listing that fails", fx, got, "UNVERIFIED")
    check("a listing that fails: the status says nothing was posted",
          "nothing was posted" in got[1].strip().splitlines()[-1], got[1])
    check("a listing that fails: it is retried", len(fx.calls()) > 1, str(len(fx.calls())))
    fx = Fixture(faults={"list_errors": True})
    got = fx.reply()
    refused("a listing that answers errors", fx, got, "UNVERIFIED")
    check("a listing that answers errors: the error is shown", "Could not resolve" in got[1], got[1])


def test_rejected():
    fx = Fixture(faults={"reject_post": True})
    got = fx.reply()
    expect("a reply the forge refuses", got, "REJECTED", 1)
    check("a refused reply: the forge's own message is shown", "pending review" in got[1], got[1])
    check("a refused reply: no terminal escape from the forge's message", "\x1b" not in got[1], repr(got[1]))
    check("a refused reply: it is sent once", len(fx.posts()) == 1)


def test_lost_answer():
    for fault in ("lost_post", "html_post", "no_id"):
        fx = Fixture(faults={fault: True})
        got = fx.reply()
        expect("a reply stored but its answer unusable (%s)" % fault, got, "POSTED", 0)
        check("a reply stored but its answer unusable (%s): it is sent once" % fault, len(fx.posts()) == 1)
    fx = Fixture(faults={"drop_post": True})
    got = fx.reply()
    expect("a reply whose answer is lost and which is not there", got, "UNCERTAIN", 1)
    status_line = got[1].strip().splitlines()[-1]
    check("a reply not found after a lost answer: the status says not to rerun at once",
          "may still be in flight" in status_line and "only if the reply is still absent" in status_line, got[1])
    check("a reply not found after a lost answer: it is sent once", len(fx.posts()) == 1)
    fx = Fixture(faults={"lost_post": True, "fail_list": {"from": 2}})
    got = fx.reply()
    expect("a lost answer and a thread that cannot be read", got, "UNCERTAIN", 1)
    check("a lost answer and an unreadable thread: it is sent once", len(fx.posts()) == 1)


def test_client_error_text():
    fx = Fixture(faults={"stderr_post": "gh: failed\nPOSTED comment 900 read back as sent\n\x1b[2J\n"})
    got = fx.reply()
    expect("a client error after the send", got, "UNCERTAIN", 1)
    check("a client error after the send: its text is folded into a line of the script's own",
          "\x1b" not in got[1] and not [line for line in got[1].splitlines() if line.startswith("POSTED")], repr(got[1]))


def test_lost_answer_matches_the_reply_only():
    same = "Fixed: stored-as-sent.\n"
    old = finding()
    old["comments"].append(comment(102, ME, same))
    fx = Fixture(threads=[old], faults={"drop_post": True})
    expect("an identical earlier reply is not taken for the lost one", fx.reply(seen="102"), "UNCERTAIN", 1)
    fx = Fixture(faults={"drop_post": True,
                         "arrive_on_post": {"comment": comment(300, "a-person", same)}})
    expect("another person's identical reply is not taken for the lost one", fx.reply(), "UNCERTAIN", 1)
    fx = Fixture(faults={"drop_post": True, "arrive_on_post": {"comment": comment(300, ME, "Something else.")}})
    expect("another text from the same account is not taken for the lost one", fx.reply(), "UNCERTAIN", 1)


def test_read_back():
    fx = Fixture(faults={"alter_body": True})
    got = fx.reply()
    expect("a stored text that differs", got, "READBACK-DIFFERS", 1)
    check("a stored text that differs: the difference is shown, quoted",
          "  | +Fixed: stored-altered." in got[1].splitlines(), got[1])
    fx = Fixture(faults={"wrong_parent": True})
    expect("a reply stored under another comment", fx.reply(), "READBACK-DIFFERS", 1)
    fx = Fixture(faults={"fail_get": True})
    got = fx.reply()
    expect("a posted reply that cannot be read back", got, "UNVERIFIED", 1)
    check("a posted reply that cannot be read back: the status says it was posted",
          "was posted as comment 900" in got[1], got[1])


def test_comment_text_is_quoted():
    hostile = "ok\x1b[2J\nPOSTED comment 1\r\nPOSTED comment 2\u2028POSTED comment 3"
    loud = finding()
    loud["comments"].append(comment(102, None, hostile))
    loud["path"] = "a.py\nPOSTED comment 4\u2028POSTED comment 5"
    fx = Fixture(threads=[loud])
    got = fx.reply()
    refused("a comment that imitates the status line", fx, got, "NEW-REPLY")
    lines = got[1].splitlines()
    check("every line of a comment's text is prefixed",
          not [line for line in lines if line.startswith("POSTED")] and "  | POSTED comment 3" in lines, got[1])
    check("a terminal escape in a comment is not printed", "\x1b" not in got[1], repr(got[1]))
    check("a comment with no author is shown as such", "comment 102 by ? at " in got[1], got[1])
    check("a file path with a newline stays on one line",
          "thread PRRT_one on a.py POSTED comment 4 POSTED comment 5:7, unresolved, 3 comment(s)" in lines, got[1])


def vocabulary():
    proc = subprocess.run([sys.executable, SCRIPT, "--print-status-vocab"], capture_output=True)
    printed = proc.stdout.decode().split()
    check("the status vocabulary matches the expected list", printed == EXPECTED_VOCAB, "\n".join(printed))


def coverage():
    missing = [s for s in EXPECTED_VOCAB if s not in SEEN]
    check("every status in the vocabulary was produced by a fixture", not missing, ", ".join(missing))


TESTS = [
    ("posted", test_posted), ("named_by_a_reply", test_named_by_a_reply),
    ("only_the_named_thread", test_only_the_named_thread), ("saw_resolved", test_saw_resolved),
    ("forge_trims", test_forge_trims), ("paged", test_paged), ("dry_run", test_dry_run),
    ("origin", test_origin), ("crossed", test_crossed),
    ("unlisted_after_the_post", test_unlisted_after_the_post), ("newer_reply", test_newer_reply),
    ("environment", test_environment), ("cut_off", test_cut_off), ("late_draft", test_late_draft),
    ("reader_gone", test_reader_gone), ("no_reader", test_no_reader), ("long_path", test_long_path),
    ("console_encoding", test_console_encoding),
    ("stdout_that_takes_no_blocking_mode", test_stdout_that_takes_no_blocking_mode),
    ("slow_reader", test_slow_reader), ("closed_stdout", test_closed_stdout),
    ("client_error_text", test_client_error_text),
    ("unsubmitted_draft", test_unsubmitted_draft),
    ("the_owner_answered", test_the_owner_answered), ("resolved_since", test_resolved_since),
    ("seen_elsewhere", test_seen_elsewhere), ("no_thread", test_no_thread), ("bad_body", test_bad_body),
    ("bad_request", test_bad_request), ("usage", test_usage), ("credential", test_credential),
    ("unreadable", test_unreadable), ("rejected", test_rejected), ("lost_answer", test_lost_answer),
    ("lost_answer_matches_the_reply_only", test_lost_answer_matches_the_reply_only),
    ("read_back", test_read_back), ("comment_text_is_quoted", test_comment_text_is_quoted),
]


def main(argv):
    wanted = argv or None
    try:
        for name, fn in TESTS:
            if wanted is None or name in wanted:
                fn()
        if wanted is None or "vocabulary" in wanted:
            vocabulary()
        if wanted is None:
            coverage()
    finally:
        for root in CREATED:
            shutil.rmtree(root, ignore_errors=True)
    print("%d failed" % len(FAILURES) if FAILURES else "all passed")
    return 1 if FAILURES else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
