#!/usr/bin/env python3
"""Fixture suite for watch-pr.py, run against fake_gh.py.

    python3 test_watch_pr.py           # every test, and the vocabulary check
    python3 test_watch_pr.py NAME ...  # the named tests only ("vocabulary" names the check)

Prints one PASS or FAIL line per named assertion; mutate.py reads those lines.
$WATCH_PR_SCRIPT names the copy of the script to test, which is how mutate.py
runs a mutant without touching the real file.
"""

import concurrent.futures
import json
import os
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import types

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.environ.get("WATCH_PR_SCRIPT") or os.path.join(HERE, "watch-pr.py")
STATE_COMMAND = os.path.join(os.path.dirname(SCRIPT), "pr-state.py")
FORGE = os.path.join(HERE, "fake_gh.py")

EXPECTED_EXITS = [
    "CLOSED", "HEAD-MOVED", "DEQUEUED", "CHECK-FAILED", "COMMENT", "ACTIONABLE-AT-START", "CHECKS-DONE", "TIMEOUT",
    "UNREADABLE", "UNSUPPORTED-FORGE", "BAD-REQUEST", "STATE-UNREADABLE", "DETACHED",
]

HOSTILE_GIT_CONFIG = """\
[color]
\tui = always
[core]
\tquotePath = true
[url "ssh://git@github.com/"]
\tinsteadOf = https://github.com/
"""

H1 = "1" * 40
H2 = "2" * 40
CREATED = []

# The script under a wall clock that is the model's `clock`: a state read alone moves it, so ages are literals.
CLOCKED = """\
import json, runpy, sys, time
model, sys.argv = sys.argv[1], sys.argv[2:]
def clock():
    with open(model, encoding="utf-8") as f:
        return json.load(f)["clock"]
time.time = clock
runpy.run_path(sys.argv[0], run_name="__main__")
"""


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


# --- model helpers -------------------------------------------------------------


def detach_shapes():
    """(label, shell text) for each way a run is left with nobody to hear it, given the run's words and
    its output file; a wrapper this machine lacks is left out."""
    shapes = [("a run detached at its start", lambda cmd, out: "( %s > %s 2>&1 & )" % (cmd, out)),
              ("a run left behind when its call returned", lambda cmd, out: "%s > %s 2>&1 & sleep 1" % (cmd, out)),
              ("a run detached behind nohup", lambda cmd, out: "( nohup %s > %s 2>&1 & )" % (cmd, out)),
              ("a run detached behind sh -c",
               lambda cmd, out: "( sh -c %s & )" % shlex.quote("%s > %s 2>&1; echo" % (cmd, out)))]
    limit = shutil.which("timeout") or shutil.which("gtimeout")
    if limit:
        shapes.append(("a run detached behind a time limit",
                       lambda cmd, out: "( %s 20 %s > %s 2>&1 & )" % (shlex.quote(limit), cmd, out)))
    return shapes


def read_when(path, ready, patience=15):
    """The file's text once `ready` accepts it, or whatever it holds when patience runs out."""
    deadline = time.monotonic() + patience
    text = ""
    while time.monotonic() < deadline:
        try:
            with open(path, encoding="utf-8") as f:
                text = f.read()
        except OSError:
            text = ""
        if ready(text):
            break
        time.sleep(0.1)
    return text


def run_check(name, status="COMPLETED", conclusion="SUCCESS"):
    return {"type": "CheckRun", "name": name, "status": status,
            "conclusion": None if status != "COMPLETED" else conclusion}


def pending(name):
    return run_check(name, status="IN_PROGRESS")


def failed(name):
    return run_check(name, conclusion="FAILURE")


def status_context(name, state):
    return {"type": "StatusContext", "context": name, "state": state}


def review_comment(ident, login, body, path="src/app.py", line=3, reply=None):
    return {"id": ident, "login": login, "body": body, "path": path, "line": line, "in_reply_to_id": reply}


def review(ident, login, state, body=""):
    return {"id": ident, "login": login, "state": state, "body": body}


def request_comment(ident, login, body):
    return {"id": ident, "login": login, "body": body}


def thread(ident, *comments, resolved=False, outdated=False, line=3, original_line=None):
    """A review thread; each comment is (id, login), oldest first, and a login of None is a deleted account."""
    return {"id": ident, "resolved": resolved, "outdated": outdated, "path": "src/app.py", "line": line,
            "original_line": original_line, "comments": [{"id": i, "login": who} for i, who in comments]}


def at(tick, set=None, append=None):
    return {"at": tick, "set": set or {}, "append": append or {}}


def default_model():
    return {
        "repo": "acme/tickets", "number": 42, "login": "author", "state": "OPEN", "head": H1,
        "in_queue": False, "merge_state": "CLEAN", "checks": [run_check("lint"), run_check("tests")],
        "review_comments": [], "reviews": [], "issue_comments": [], "threads": [], "timeline": [], "faults": {},
    }


# --- fixtures ------------------------------------------------------------------


class Run:
    def __init__(self, proc, elapsed, fx):
        self.out = proc.stdout.decode("utf-8", "replace")
        self.err = proc.stderr.decode("utf-8", "replace")
        self.rc = proc.returncode
        self.elapsed = elapsed
        self.fx = fx
        lines = [line for line in self.out.splitlines() if line.strip()]
        self.last = lines[-1] if lines else ""
        self.exit = self.last.split()[1] if self.last.startswith("EXIT ") else None

    def polls(self):
        return self.fx.model().get("ticks", 0)


class Fixture:
    def __init__(self, **overrides):
        self.root = tempfile.mkdtemp(prefix="watch-pr-test-")
        CREATED.append(self.root)
        for d in ("bin", "forge", "state", "home", "work"):
            os.makedirs(os.path.join(self.root, d))
        python = shlex.quote(sys.executable)
        write(os.path.join(self.root, "bin", "gh"),
              "#!/bin/sh\nexec %s %s \"$@\"\n" % (python, shlex.quote(FORGE)))
        os.chmod(os.path.join(self.root, "bin", "gh"), 0o755)
        self.ssh()
        write(os.path.join(self.root, "hostile.gitconfig"), HOSTILE_GIT_CONFIG)
        model = default_model()
        model.update(overrides)
        self.save(model)
        self.clocked = "clock" in overrides
        write(os.path.join(self.root, "clocked.py"), CLOCKED)
        self.state_file = os.path.join(self.root, "state", "delivery-skills", "watch-pr", "acme__tickets__42.json")
        self.extra = {}

    def ssh(self, answer='echo "hostname ${name#*@}"'):
        """The stand-in `ssh`, which every fixture has: the real one reads the user's configuration whatever
        HOME says. `answer` is shell run with the destination in $name, after the two lines real `ssh -G`
        prints above the host name; by default the name stands for itself."""
        path = os.path.join(self.root, "bin", "ssh")
        log = shlex.quote(os.path.join(self.root, "ssh.log"))
        write(path, "#!/bin/sh\nprintf '%%s\\n' \"$*\" >> %s\n"
                    "for word; do [ \"$seen\" ] && { name=$word; break; }; [ \"$word\" = -- ] && seen=1; done\n"
                    "echo 'host stand-in'\necho 'user stand-in'\n%s\n" % (log, answer))
        os.chmod(path, 0o755)

    def ssh_calls(self):
        try:
            with open(os.path.join(self.root, "ssh.log"), encoding="utf-8") as f:
                return f.read().splitlines()
        except OSError:
            return []

    def env(self):
        keep = {k: v for k, v in os.environ.items() if k in ("PATH", "LANG", "LC_ALL", "TMPDIR")}
        keep.update(
            PATH=os.path.join(self.root, "bin") + os.pathsep + os.environ.get("PATH", ""),
            HOME=os.path.join(self.root, "home"), XDG_STATE_HOME=os.path.join(self.root, "state"),
            FAKE_FORGE_DIR=os.path.join(self.root, "forge"),
            GIT_CONFIG_GLOBAL=os.path.join(self.root, "hostile.gitconfig"), GIT_CONFIG_NOSYSTEM="1")
        keep.update(self.extra)
        return keep

    def model(self):
        with open(os.path.join(self.root, "forge", "model.json"), encoding="utf-8") as f:
            return json.load(f)

    def save(self, model):
        write(os.path.join(self.root, "forge", "model.json"), json.dumps(model))

    def edit(self, change):
        model = self.model()
        change(model)
        self.save(model)

    def calls(self):
        try:
            with open(os.path.join(self.root, "forge", "calls.jsonl"), encoding="utf-8") as f:
                return [json.loads(line) for line in f if line.strip()]
        except OSError:
            return []

    def argv(self, request, extra, repo="acme/tickets", me="author"):
        base = ["--interval", "0.05", "--retry-pause", "0", "--timeout", "30" if self.clocked else "10"]
        if repo:
            base += ["--repo", repo]
        if me:
            base += ["--self", me]
        script = [SCRIPT]
        if self.clocked:
            script = [os.path.join(self.root, "clocked.py"), os.path.join(self.root, "forge", "model.json"), SCRIPT]
        return [sys.executable] + script + [request] + base + list(extra)

    def run(self, *extra, request="42", cwd=None, repo="acme/tickets", me="author", timeout=60):
        started = time.monotonic()
        try:
            proc = subprocess.run(self.argv(request, extra, repo, me), capture_output=True, env=self.env(),
                                  cwd=cwd or os.path.join(self.root, "work"), timeout=timeout)
        except subprocess.TimeoutExpired as e:  # a script that outlives its own bound reads as a failed run
            proc = types.SimpleNamespace(stdout=e.stdout or b"", stderr=e.stderr or b"", returncode=-9)
        return Run(proc, time.monotonic() - started, self)

    def state(self, *extra, request="42", repo="acme/tickets", cwd=None):
        """The state command's run: (exit status, the parsed object or None, stderr)."""
        argv = [sys.executable, STATE_COMMAND, request, "--retry-pause", "0"] + (["--repo", repo] if repo else [])
        proc = subprocess.run(argv + list(extra), capture_output=True, env=self.env(),
                              cwd=cwd or os.path.join(self.root, "work"), timeout=60)
        out = proc.stdout.decode("utf-8", "replace")
        try:
            parsed = json.loads(out) if out.strip() else None
        except ValueError:
            parsed = out
        return proc.returncode, parsed, proc.stderr.decode("utf-8", "replace")


class Results:
    def __init__(self, name):
        self.name = name
        self.rows = []
        self.covered = set()

    def check(self, label, ok, detail=""):
        self.rows.append((label, bool(ok), detail))

    def eq(self, label, got, want):
        self.check(label, got == want, "wanted %r, got %r" % (want, got))

    def exit(self, label, run, want):
        self.covered.add(want)
        self.check(label, run.exit == want, "wanted EXIT %s, got %r | out: %s | err: %s" % (
            want, run.exit, run.out[-500:], run.err[-300:]))


TESTS = []


def test(fn):
    TESTS.append(fn)
    return fn


def run_test(fn):
    results = Results(fn.__name__)
    try:
        fn(results)
    except Exception as e:  # a crashing test reports as a failure of that test, not of the run
        results.check("%s ran to the end" % fn.__name__, False, "%s: %s" % (type(e).__name__, e))
    return results


QUIET = ("--timeout", "0.5")
ONCE = ("--timeout", "0")
UNSETTLED = ("NOTE the last poll showed the request open and out of the merge queue: a removal, or a merge the forge "
             "does not show yet; run this same watch again without --reset, which settles it once the request has been "
             "out for 30 seconds")


def saved_since(fx):
    with open(fx.state_file, encoding="utf-8") as f:
        return json.load(f).get("removal_since")


def set_since(fx, value):
    with open(fx.state_file, encoding="utf-8") as f:
        st = json.load(f)
    st["removal_since"] = value
    write(fx.state_file, json.dumps(st))


def backdate(fx, seconds=31):
    """Makes a saved suspicion older; a state without one is left without one."""
    if saved_since(fx) is not None:
        set_since(fx, saved_since(fx) - seconds)


def unsettled(run):
    return UNSETTLED in run.out.splitlines()[:-1]


# --- the comment exit ----------------------------------------------------------


@test
def comment_on_each_surface(r):
    seen = dict(review_comments=[review_comment(1, "bob", "old inline")],
                reviews=[review(2, "bob", "COMMENTED", "old review")],
                issue_comments=[request_comment(3, "bot", "old note")])
    cases = (
        ("an inline review comment", {"review_comments": review_comment(11, "alice", "please rename x")},
         "please rename x"),
        ("a request-level comment", {"issue_comments": request_comment(12, "carol", "what about docs?")},
         "what about docs?"),
        ("a review with a body", {"reviews": review(13, "dave", "CHANGES_REQUESTED", "needs a test")},
         "needs a test"),
    )
    for label, append, text in cases:
        fx = Fixture(timeline=[at(3, append=append)], **seen)
        run = fx.run()
        r.exit("%s by another author ends the wait" % label, run, "COMMENT")
        r.check("%s: the exit names the comment's author and text" % label,
                text in run.out and list(append.values())[0]["login"] in run.out, run.out)
        r.check("%s: nothing already on the request is reported" % label,
                not any(t in run.out for t in ("old inline", "old review", "old note")), run.out)
        r.eq("%s: the wait ended on the poll that showed it" % label, run.polls(), 3)
        r.eq("%s: the exit status is 0" % label, run.rc, 0)
    fx = Fixture(timeline=[at(3, append={"review_comments": review_comment(14, "alice", "reply", reply=1)})],
                 **seen)
    run = fx.run()
    r.check("a reply in an existing thread names the comment it answers", "reply to 1" in run.out, run.out)


@test
def own_and_empty_reviews_do_not_end_the_wait(r):
    fx = Fixture(timeline=[
        at(2, append={"review_comments": review_comment(20, "author", "my own reply")}),
        at(2, append={"issue_comments": request_comment(21, "author", "my own note")}),
        at(3, append={"reviews": review(22, "dave", "PENDING", "")}),
        at(3, append={"reviews": review(23, "dave", "COMMENTED", "")}),
        at(5, append={"reviews": review(24, "erin", "APPROVED", "")}),
    ])
    run = fx.run()
    r.exit("only a review by another author that says something ends the wait", run, "COMMENT")
    r.eq("the author's own comments, a pending review and an empty comment review were passed over",
         run.polls(), 5)
    r.check("an approval with no body is reported as a review by its author",
            "review 24 by erin, APPROVED" in run.out, run.out)
    r.check("the session's own comments are not reported", "my own" not in run.out, run.out)


@test
def self_is_read_from_the_forge(r):
    fx = Fixture(timeline=[at(2, append={"review_comments": review_comment(30, "author", "mine")}),
                           at(4, append={"review_comments": review_comment(31, "alice", "theirs")})])
    run = fx.run(me=None)
    r.exit("with no --self the signed-in user is read from the forge", run, "COMMENT")
    r.eq("the signed-in user's own comment did not end the wait", run.polls(), 4)
    fx = Fixture(faults={"no_user": True})
    run = fx.run(me=None)
    r.exit("a token that cannot read the user stops the watch UNREADABLE", run, "UNREADABLE")
    r.check("the refusal says to pass --self", "--self" in run.out, run.out)


# --- the check exits -----------------------------------------------------------


@test
def check_failed(r):
    fx = Fixture(checks=[pending("lint"), pending("tests")], timeline=[at(3, set={
        "checks": [failed("lint"), pending("tests")]})])
    run = fx.run()
    r.exit("a check failing during the wait ends it", run, "CHECK-FAILED")
    r.check("the exit names the failed check and not the passing one",
            "check failed: lint" in run.out and "tests" not in run.out.replace("EXIT", ""), run.out)
    r.eq("the wait ended on the poll that showed the failure", run.polls(), 3)

    fx = Fixture(checks=[failed("lint"), run_check("tests")])
    run = fx.run()
    r.exit("a check already failed when the watch starts ends it at once", run, "CHECK-FAILED")
    r.eq("a failure at the baseline is reported on the first poll", run.polls(), 1)

    fx = Fixture(checks=[failed("windows"), run_check("tests")],
                 timeline=[at(3, append={"issue_comments": request_comment(40, "bob", "hi")})])
    run = fx.run("--ignore-check", "windows")
    r.exit("a failure named by --ignore-check does not end the wait", run, "COMMENT")
    r.eq("the ignored failure was passed over on every poll", run.polls(), 3)

    fx = Fixture(checks=[status_context("ci/legacy", "PENDING")],
                 timeline=[at(2, set={"checks": [status_context("ci/legacy", "ERROR")]})])
    run = fx.run()
    r.exit("a commit status in error counts as a failed check", run, "CHECK-FAILED")

    fx = Fixture(checks=[pending("lint")], timeline=[at(2, set={
        "checks": [run_check("lint", conclusion="CANCELLED")]})])
    run = fx.run()
    r.exit("a cancelled check is not a failure", run, "CHECKS-DONE")


@test
def check_failure_is_reported_once_per_failure(r):
    fx = Fixture(checks=[pending("lint")], timeline=[at(2, set={"checks": [failed("lint")]})])
    first = fx.run()
    r.exit("the first failure ends the wait", first, "CHECK-FAILED")
    again = fx.run(*QUIET)
    r.exit("a restart does not report the failure it already reported", again, "TIMEOUT")
    fx.edit(lambda m: m.update(checks=[run_check("lint")], timeline=m["timeline"] + [
        at(m["ticks"] + 3, set={"checks": [failed("lint")]})]))
    third = fx.run()
    r.exit("a check that recovered and fails again is reported again", third, "CHECK-FAILED")

    fx = Fixture(checks=[failed("lint")])
    fx.run()
    fx.edit(lambda m: m.update(head=H2))
    run = fx.run()
    r.exit("a failure on a new head is reported though the old head's failure of the same name was",
           run, "CHECK-FAILED")


@test
def a_push_starts_a_new_round(r):
    fx = Fixture(checks=[pending("lint"), run_check("tests")],
                 timeline=[at(2, append={"issue_comments": request_comment(80, "bob", "x")})])
    r.exit("the round before the push ends on a comment", fx.run(), "COMMENT")
    fx.edit(lambda m: m.update(head=H2, checks=[run_check("lint"), run_check("tests")]))
    run = fx.run("--timeout", "1.5")
    r.exit("the all-done trap holds across a push: a new head already all done is not a finish", run, "TIMEOUT")

    fx = Fixture(in_queue=True, timeline=[at(2, append={"issue_comments": request_comment(81, "bob", "x")})])
    r.exit("the round before the push ends on a comment while queued", fx.run(), "COMMENT")
    fx.edit(lambda m: m.update(head=H2, in_queue=False))
    run = fx.run(*QUIET)
    r.exit("a push after the request was queued is not reported as a removal", run, "TIMEOUT")
    r.check("a push after the request was queued raises no suspicion", "nothing happened" in run.out, run.out)


@test
def comment_outside_the_console_encoding(r):
    fx = Fixture(timeline=[at(2, append={"issue_comments": request_comment(12, "carol", "Черга порожня?")})])
    fx.extra = {"PYTHONIOENCODING": "cp1252"}
    run = fx.run()
    r.exit("a comment the console's encoding cannot spell ends the wait", run, "COMMENT")
    r.check("a comment the console's encoding cannot spell is printed as written", "Черга порожня?" in run.out,
            run.out + run.err)


@test
def checks_done(r):
    fx = Fixture(checks=[pending("lint"), pending("tests")], timeline=[
        at(2, set={"checks": [run_check("lint"), pending("tests")]}),
        at(4, set={"checks": [run_check("lint"), run_check("tests")]})])
    run = fx.run()
    r.exit("every check finishing during the wait ends it", run, "CHECKS-DONE")
    r.eq("it waited for the slowest check, not the first", run.polls(), 4)

    fx = Fixture()
    run = fx.run("--timeout", "3")
    r.exit("an all-done state already true at the baseline does not end the wait", run, "TIMEOUT")
    r.check("the all-done baseline was polled more than once", run.polls() >= 2, run.polls())

    fx = Fixture(checks=[], timeline=[at(2, set={"checks": [pending("lint")]}),
                                     at(4, set={"checks": [run_check("lint")]})])
    run = fx.run()
    r.exit("checks that register after the baseline and then finish end the wait", run, "CHECKS-DONE")
    r.eq("the empty baseline did not end the wait", run.polls(), 4)

    fx = Fixture(timeline=[at(3, set={"checks": [pending("lint"), run_check("tests")]}),
                           at(5, set={"checks": [run_check("lint"), run_check("tests")]})])
    run = fx.run()
    r.exit("a rerun that starts after an all-done baseline ends the wait when it finishes", run,
           "CHECKS-DONE")
    r.eq("the all-done baseline stayed quiet until the rerun finished", run.polls(), 5)

    fx = Fixture(checks=[pending("lint"), pending("tests")],
                 timeline=[at(2, set={"checks": [failed("lint"), run_check("tests")]})])
    run = fx.run()
    r.exit("a failure and the last check finishing in one poll end the wait as the failure", run,
           "CHECK-FAILED")
    r.check("the finish is printed beside the failure",
            "new CHECKS-DONE" in run.out and "new CHECK-FAILED" in run.out, run.out)

    fx = Fixture(checks=[pending("lint")], timeline=[at(2, set={"checks": [run_check("lint")]})])
    fx.run()
    run = fx.run(*QUIET)
    r.exit("a restart does not report the finish it already reported", run, "TIMEOUT")


# --- what already waits at the start ------------------------------------------


def predating(*more, **overrides):
    """A request whose thread T1 holds alice's comment 1 and bob's reply 2, both there before the wait."""
    return Fixture(review_comments=[review_comment(1, "alice", "rename x"), review_comment(2, "bob", "and y", reply=1)],
                   threads=[thread("T1", (1, "alice"), (2, "bob"))] + list(more), **overrides)


def thread_listings(fx):
    return [c for c in fx.calls() if c[1] == "graphql" and "reviewThreads" in " ".join(c)]


@test
def threads_that_predate_the_wait(r):
    fx = predating()
    run = fx.run()
    r.exit("threads that predate the wait end it at once", run, "ACTIONABLE-AT-START")
    r.eq("the thread is reported on the first poll", run.polls(), 1)
    r.check("the exit names the thread's place, its last comment and that comment's author",
            "unresolved review thread on src/app.py:3, last comment 2 by bob" in run.out, run.out)
    r.eq("the start exit is exit status 0", run.rc, 0)
    again = fx.run(*QUIET)
    r.exit("a restart does not report a thread it already reported", again, "TIMEOUT")
    r.eq("the threads are read on the first poll only", len(thread_listings(fx)), 2)
    reset = fx.run("--reset")
    r.exit("--reset reports the thread again", reset, "ACTIONABLE-AT-START")

    fx = predating(timeline=[at(3, append={"issue_comments": request_comment(40, "carol", "and docs?")})])
    fx.run()
    fx.edit(lambda m: m["threads"][0]["comments"].append({"id": 7, "login": "author"}))
    run = fx.run()
    r.exit("a thread the session answered after it was reported stays quiet", run, "COMMENT")
    r.eq("the answered thread did not end the wait before the comment came", run.polls(), 3)

    fx = Fixture(timeline=[at(2, append={"review_comments": review_comment(5, "bob", "one more")})])
    fx.edit(lambda m: m["timeline"].append(at(2, append={"threads": thread("T5", (5, "bob"))})))
    first = fx.run()
    r.exit("a comment arriving during the wait ends it as a comment", first, "COMMENT")
    run = fx.run()
    r.exit("a comment the last wait reported and nobody answered ends the next wait at once", run,
           "ACTIONABLE-AT-START")
    r.check("the next wait names that thread", "last comment 5 by bob" in run.out, run.out)

    fx = Fixture(review_comments=[review_comment(1, "alice", "rename x"), review_comment(2, "author", "done")],
                 threads=[thread("T1", (1, "alice"), (2, "author"))])
    fx.edit(lambda m: m["faults"].update(before_threads={"review_comments": review_comment(9, "bob", "racing")}))
    fx.edit(lambda m: m.update(threads=[thread("T1", (1, "alice"), (2, "author"), (9, "bob"))]))
    run = fx.run()
    r.exit("a reply landing between the comment listing and the thread listing ends the wait as a comment", run,
           "COMMENT")
    r.check("the racing reply is reported on the poll after the baseline", "racing" in run.out and run.polls() == 2,
            (run.polls(), run.out))

    fx = predating()
    fx.run()
    fx.edit(lambda m: (m["review_comments"].append(review_comment(9, "bob", "between runs", reply=1)),
                       m["threads"][0]["comments"].append({"id": 9, "login": "bob"})))
    run = fx.run()
    r.exit("a reply that arrived between runs ends the wait as a comment", run, "COMMENT")
    r.check("a comment that arrived between runs is reported as a comment, not again as waiting",
            "new ACTIONABLE-AT-START" not in run.out and "between runs" in run.out, run.out)


@test
def threads_that_do_not_wait_on_the_session(r):
    cases = (
        ("a resolved thread does not end the wait", thread("T2", (3, "bob"), resolved=True), "author"),
        ("a thread the session answered last does not end the wait", thread("T2", (3, "bob"), (4, "author")),
         "author"),
        ("the session's last comment in another letter case does not end the wait",
         thread("T2", (3, "bob"), (4, "Author")), "author"),
        ("an app's own last comment, spelled without [bot], does not end the wait",
         thread("T2", (3, "bob"), (4, "helper")), "helper[bot]"),
    )
    for label, item, me in cases:
        fx = Fixture(review_comments=[review_comment(3, "bob", "x"), review_comment(4, "someone", "y", reply=3)],
                     threads=[item])
        r.exit(label, fx.run(*QUIET, me=me), "TIMEOUT")
    fx = Fixture(review_comments=[review_comment(3, "bob", "x"), review_comment(4, "author", "y", reply=3)],
                 threads=[thread("T2", (3, "bob"), (4, "author"))])
    r.exit("with no --self, the signed-in user's last comment does not end the wait", fx.run(*QUIET, me=None),
           "TIMEOUT")
    fx = predating(state="MERGED")
    run = fx.run()
    r.exit("a request closed at the start ends the wait as closed though a thread waits", run, "CLOSED")
    r.check("the waiting thread is printed beside the close", "new ACTIONABLE-AT-START" in run.out, run.out)
    fx = predating(faults={"threads_null": True})
    run = fx.run()
    r.exit("a thread listing that answers no request stops the watch", run, "UNREADABLE")
    r.eq("a thread listing that answers no request stops the watch at the first poll", len(thread_listings(fx)), 1)


@test
def a_blocked_merge_with_nothing_running(r):
    fx = Fixture(merge_state="BLOCKED")
    run = fx.run()
    r.exit("a blocked merge with every check finished ends the wait at once", run, "ACTIONABLE-AT-START")
    r.check("the exit says the merge is blocked at the head and nothing runs",
            "the merge is BLOCKED at %s with every check finished" % H1[:12] in run.out, run.out)
    again = fx.run(*QUIET)
    r.exit("a restart on the same head does not report the blocked merge again", again, "TIMEOUT")
    fx.edit(lambda m: m.update(head=H2))
    pushed = fx.run()
    r.exit("a blocked merge on a new head is reported once more", pushed, "ACTIONABLE-AT-START")
    for label, overrides in (
            ("a blocked merge with a check pending does not end the wait",
             dict(merge_state="BLOCKED", checks=[pending("lint"), run_check("tests")])),
            ("a blocked merge before any check registered does not end the wait",
             dict(merge_state="BLOCKED", checks=[])),
            ("a clean merge with every check finished does not end the wait", dict(merge_state="CLEAN"))):
        r.exit(label, Fixture(**overrides).run(*QUIET), "TIMEOUT")


@test
def state_files_from_before_the_start_exit(r):
    old = {"schema": 1, "repo": "acme/tickets", "request": 42, "head": H1, "queued_seen": False, "armed": False,
           "failed": [], "seen": {"review_comments": [1, 2], "reviews": [], "issue_comments": []}}
    fx = predating()
    write(fx.state_file, json.dumps(old))
    run = fx.run()
    r.exit("a state file written before the start exit resumes and reports what waits", run,
           "ACTIONABLE-AT-START")
    r.check("it resumed rather than starting over", run.out.startswith("RESUMED"), run.out)
    fx = predating(issue_comments=[request_comment(50, "carol", "between runs")])
    write(fx.state_file, json.dumps(old))
    run = fx.run()
    r.exit("a new comment and a waiting thread in one poll end the wait as the comment", run, "COMMENT")
    r.check("the waiting thread is printed beside the comment", "new ACTIONABLE-AT-START" in run.out, run.out)
    fx = Fixture()
    write(fx.state_file, json.dumps(dict(old, blocked_head=7)))
    r.exit("a state file holding a number where the blocked head belongs is refused", fx.run(),
           "STATE-UNREADABLE")
    fx = Fixture()
    write(fx.state_file, json.dumps(dict(old, start_reported=[3])))
    r.exit("a state file holding a number where a reported thread belongs is refused", fx.run(),
           "STATE-UNREADABLE")


# --- the request exits ---------------------------------------------------------


@test
def head_moved(r):
    fx = Fixture(timeline=[at(3, set={"head": H2, "checks": [failed("lint")]})])
    run = fx.run()
    r.exit("the head moving ends the wait", run, "HEAD-MOVED")
    r.check("the exit names the old and the new head", H1[:12] in run.out and H2[:12] in run.out, run.out)
    r.check("checks of the new head are not reported as this round's", "check failed" not in run.out, run.out)
    r.eq("the wait ended on the poll that showed the move", run.polls(), 3)
    fx.edit(lambda m: m.update(timeline=[]))
    again = fx.run("--ignore-check", "lint", *QUIET)
    r.exit("a restart on the new head is a new round and does not report the move again", again, "TIMEOUT")
    r.check("the restart says it took the new head as this round's push",
            "this round's push" in again.out, again.out)
    third = fx.run(*QUIET)
    r.exit("a new round reports a check already failing on its head", third, "CHECK-FAILED")


@test
def request_closed(r):
    close_out = "EXIT CLOSED merged; its close-out is due now: call the Skill tool with landing-merged-work"
    for state, word in (("MERGED", "merged"), ("CLOSED", "closed")):
        fx = Fixture(timeline=[at(3, set={"state": state})])
        run = fx.run()
        r.exit("the request being %s ends the wait" % word, run, "CLOSED")
        r.check("the %s exit says which" % word, "is %s" % word in run.out, run.out)
        r.eq("the %s wait ended on the poll that showed it" % word, run.polls(), 3)
        if state == "MERGED":
            r.eq("the merged exit names the close-out skill on its last line", run.last, close_out)
        else:
            r.eq("a request closed unmerged names no close-out", run.last, "EXIT CLOSED")
    fx = Fixture(state="CLOSED")
    run = fx.run()
    r.exit("a request already closed at the baseline ends the wait at once", run, "CLOSED")
    r.eq("a request closed at the baseline is reported on the first poll", run.polls(), 1)
    fx = Fixture(timeline=[at(2, set={"state": "MERGED"}, append={"issue_comments": request_comment(50, "bob", "x")})])
    run = fx.run()
    r.exit("a close and a comment in one poll end the wait as the close", run, "CLOSED")
    r.check("the comment is printed beside the close", "new COMMENT" in run.out, run.out)
    r.eq("a merge and a comment in one poll still end on the close-out", run.last, close_out)


@test
def removal_from_the_merge_queue(r):
    out = {"in_queue": False}
    fx = Fixture(in_queue=True, clock=1000, timeline=[
        at(3, set=dict(out, clock=1010)), at(4, set={"clock": 1039}), at(5, set={"clock": 1040})])
    run = fx.run()
    r.exit("a removal from the merge queue ends the wait though state and head did not move", run,
           "DEQUEUED")
    r.check("the removal exit is the only event", "new CLOSED" not in run.out and "new HEAD-MOVED" not in run.out,
            run.out)
    r.eq("the removal ended the wait on the first poll 30 seconds after the one that showed it", run.polls(), 6)
    r.check("the removal says how long ago the request was first seen out",
            "new DEQUEUED: removed from the merge queue; the request is still open at %s, first seen out 30 seconds "
            "ago" % H1[:12] in run.out.splitlines(), run.out)
    r.check("a confirmed removal is not called unsettled", not unsettled(run), run.out)
    fx = Fixture(clock=1000, timeline=[
        at(2, set={"in_queue": True}), at(4, set=out), at(5, set={"clock": 1030})])
    run = fx.run()
    r.exit("a request that entered the queue during the wait and left it ends the wait", run, "DEQUEUED")
    r.eq("it ended once the request had left, not when it entered", run.polls(), 6)
    fx = Fixture()
    run = fx.run(*QUIET)
    r.exit("a request never in the queue is not reported as removed from it", run, "TIMEOUT")
    r.check("a request never in the queue raises no suspicion", "nothing happened" in run.out, run.out)
    fx = Fixture(in_queue=True, timeline=[at(3, set={"in_queue": False, "state": "MERGED"})])
    run = fx.run()
    r.exit("a request that leaves the queue by merging ends the wait as closed", run, "CLOSED")
    r.check("a merge is not also reported as a removal", "new DEQUEUED" not in run.out, run.out)
    fx = Fixture(in_queue=True, clock=1000, timeline=[at(2, set=out), at(3, set={"clock": 1030})])
    r.exit("a removal is reported before the restart", fx.run(), "DEQUEUED")
    run = fx.run(*QUIET)
    r.exit("a restart does not report the removal it already reported", run, "TIMEOUT")
    r.check("a reported removal is not left unsettled", not unsettled(run), run.out)


@test
def a_removal_reported_late_says_how_long_ago(r):
    out = {"in_queue": False}
    for age, words in ((119, "119 seconds"), (120, "2 minutes"), (179, "2 minutes"), (172800, "2880 minutes")):
        fx = Fixture(in_queue=True, clock=1000, timeline=[at(2, set=out), at(4, set={"state": "MERGED"})])
        fx.run(*ONCE)
        fx.run(*ONCE)
        fx.edit(lambda m, now=1000 + age: m.update(clock=now))
        run = fx.run()
        r.exit("a removal first seen %d seconds earlier is reported on the next poll" % age, run, "DEQUEUED")
        r.check("a removal %d seconds old reads as %s" % (age, words),
                any(line.endswith(", first seen out %s ago" % words) for line in run.out.splitlines()), run.out)

    fx = Fixture(in_queue=True, clock=1000, checks=[pending("lint")], timeline=[
        at(2, set=dict(out, checks=[failed("lint")])), at(4, set={"state": "MERGED"})])
    r.exit("a check that fails as the request is removed ends the wait", fx.run(), "CHECK-FAILED")
    fx.edit(lambda m: m.update(head=H2, checks=[pending("lint")], clock=1240))
    run = fx.run()
    r.exit("the rerun after a push reports the removal while the new checks are pending", run, "DEQUEUED")
    r.check("the rerun's removal line says it is minutes old",
            "new DEQUEUED: removed from the merge queue; the request is still open at %s, first seen out 4 minutes "
            "ago" % H2[:12] in run.out.splitlines(), run.out)


@test
def a_merge_shown_late_is_not_a_removal(r):
    out = {"in_queue": False}
    for state, word in (("MERGED", "merge"), ("CLOSED", "close")):
        fx = Fixture(in_queue=True, clock=1000, timeline=[
            at(2, set=out), at(3, set={"clock": 1060}), at(4, set={"state": state})])
        run = fx.run()
        r.exit("a %s the forge shows late ends the wait as closed" % word, run, "CLOSED")
        r.check("a %s shown late is not also reported as a removal" % word, "new DEQUEUED" not in run.out, run.out)
        r.eq("the late %s ended the wait on the poll that showed it" % word, run.polls(), 4)
    fx = Fixture(in_queue=True, clock=1000, timeline=[
        at(2, set=out), at(3, set={"clock": 1003}), at(5, set={"state": "MERGED"})])
    r.exit("polls 3 seconds apart inside one merge report no removal", fx.run(), "CLOSED")
    fx = Fixture(in_queue=True, clock=1000, timeline=[
        at(2, set=dict(out, clock=1100)), at(3, set={"clock": 1200}), at(4, set={"state": "MERGED"})])
    run = fx.run()
    r.exit("a slow read does not count toward the 30 seconds", run, "CLOSED")
    r.check("slow reads alone confirm no removal", "new DEQUEUED" not in run.out, run.out)


@test
def a_return_to_the_queue_clears_a_suspected_removal(r):
    out = {"in_queue": False}
    fx = Fixture(in_queue=True, clock=1000, timeline=[
        at(2, set=out), at(3, set={"in_queue": True, "clock": 1060}), at(5, set=out), at(6, set={"clock": 1090})])
    run = fx.run()
    r.exit("a request back in the queue and then removed ends the wait", run, "DEQUEUED")
    r.eq("the return to the queue cleared the first suspicion", run.polls(), 7)

    fx = Fixture(in_queue=True, timeline=[at(2, set=out)])
    fx.run(*ONCE)
    fx.run(*ONCE)
    backdate(fx)
    fx.edit(lambda m: m.update(in_queue=True))
    run = fx.run(*ONCE)
    r.exit("a request queued again between runs is not reported as removed", run, "TIMEOUT")
    r.check("a return to the queue leaves nothing unsettled", saved_since(fx) is None and not unsettled(run),
            run.out)


@test
def a_suspected_removal_outlives_its_run(r):
    out = {"in_queue": False}
    fx = Fixture(in_queue=True, timeline=[at(2, set=out)])
    r.check("a time bound with the request queued says nothing happened", "nothing happened" in fx.run(*ONCE).out)
    run = fx.run(*ONCE)
    r.exit("a time bound on the poll that first shows the removal is a timeout", run, "TIMEOUT")
    r.eq("a timeout with the removal unsettled ends with status 0", run.rc, 0)
    r.check("that timeout says the removal is unsettled, not that nothing happened",
            unsettled(run) and "nothing happened" not in run.out, run.out)
    since = saved_since(fx)
    run = fx.run(*ONCE)
    r.exit("a run started again at once does not report the removal", run, "TIMEOUT")
    r.check("a poll too soon leaves the suspicion's start as it was",
            since is not None and saved_since(fx) == since, "%r then %r" % (since, saved_since(fx)))
    backdate(fx)
    run = fx.run()
    r.exit("a later run reports the removal once it is 30 seconds old", run, "DEQUEUED")
    r.eq("the old suspicion was settled on that run's first poll", run.polls(), 4)
    r.check("a settled removal is cleared from the state", saved_since(fx) is None)

    for state, word in (("MERGED", "merge"), ("CLOSED", "close")):
        fx = Fixture(in_queue=True, timeline=[
            at(2, set=out, append={"issue_comments": request_comment(70, "bob", "x")}), at(4, set={"state": state})])
        run = fx.run()
        r.exit("a comment on the poll that first shows the removal ends the wait, before a %s" % word, run,
               "COMMENT")
        r.check("the comment's exit says the removal is unsettled, before a %s" % word, unsettled(run), run.out)
        r.exit("a rerun at once after the note reports no removal, before a %s" % word, fx.run(*ONCE), "TIMEOUT")
        backdate(fx)
        run = fx.run()
        r.exit("the %s a later run finds ends it as closed" % word, run, "CLOSED")
        r.check("that %s is not also reported as a removal" % word,
                "new DEQUEUED" not in run.out and saved_since(fx) is None, run.out)

    for label, checks, shown, extra, want in (
            ("a comment", [run_check("lint")], [run_check("lint")],
             {"issue_comments": request_comment(71, "bob", "x")}, "COMMENT"),
            ("a check that failed", [pending("lint")], [failed("lint")], {}, "CHECK-FAILED"),
            ("checks that finished", [pending("lint")], [run_check("lint")], {}, "CHECKS-DONE")):
        fx = Fixture(in_queue=True, checks=checks, timeline=[at(2, set=dict(out, checks=shown), append=extra)])
        run = fx.run()
        r.exit("%s on the poll that first shows the removal ends the wait at once" % label, run, want)
        r.eq("%s with the removal: the wait ended on that poll" % label, run.polls(), 2)
        r.check("%s with the removal: the exit says the removal is unsettled" % label,
                unsettled(run) and "new DEQUEUED" not in run.out, run.out)
        backdate(fx)
        run = fx.run()
        r.exit("%s with the removal: a later run reports the removal" % label, run, "DEQUEUED")
        r.eq("%s with the removal: on its first poll" % label, run.polls(), 3)

    fx = Fixture(in_queue=True, timeline=[at(2, set=out)])
    fx.run(*ONCE)
    fx.edit(lambda m: m.update(merge_state="BLOCKED"))
    run = fx.run(*ONCE)
    r.exit("what already waited ends a rerun on the poll that first shows the removal", run, "ACTIONABLE-AT-START")
    r.check("what already waited, with the removal: the exit says the removal is unsettled", unsettled(run), run.out)
    backdate(fx)
    r.exit("the removal suspected beside what already waited is reported later", fx.run(), "DEQUEUED")


@test
def a_suspected_removal_outlives_a_push(r):
    out = {"in_queue": False}
    fx = Fixture(in_queue=True, timeline=[at(2, set=dict(out, head=H2))])
    run = fx.run()
    r.exit("a head move on the poll that first shows the removal ends the wait", run, "HEAD-MOVED")
    r.check("the head move's exit says the removal is unsettled", unsettled(run), run.out)
    run = fx.run(*ONCE)
    r.check("the new head's first run still holds the removal unsettled", unsettled(run), run.out)
    backdate(fx)
    run = fx.run()
    r.exit("a removal seen with the head move is reported by a later run", run, "DEQUEUED")

    fx = Fixture(in_queue=True, timeline=[at(2, set=out, append={"issue_comments": request_comment(72, "bob", "x")})])
    fx.run()
    fx.edit(lambda m: m.update(head=H2))
    backdate(fx)
    run = fx.run()
    r.exit("a suspicion raised before a push is reported after it", run, "DEQUEUED")

    fx = Fixture(in_queue=True, clock=1000, timeline=[
        at(2, set=out), at(3, set={"clock": 1030}), at(4, set={"head": H2})])
    run = fx.run()
    r.exit("a head move on the confirming poll ends the wait as the move", run, "HEAD-MOVED")
    r.check("a head move does not hide the removal confirmed on the same poll", "new DEQUEUED" in run.out, run.out)
    r.check("a removal listed beside a head move names the new head",
            "the request is still open at %s," % H2[:12] in run.out, run.out)


@test
def an_unreadable_poll_keeps_a_suspected_removal(r):
    out = {"in_queue": False}
    comment = {"issue_comments": request_comment(73, "bob", "x")}
    fx = Fixture(in_queue=True, timeline=[at(2, set=out), at(4, append=comment)],
                 faults={"fail_reads": [{"after": 3, "count": 3, "status": 502}]})
    run = fx.run()
    r.exit("a comment after an unread poll ends the wait", run, "COMMENT")
    r.check("one poll between the two was not read", "poll failed (1 of" in run.err, run.err)
    r.check("a poll that could not be read leaves the removal unsettled", unsettled(run), run.out)

    fx = Fixture(in_queue=True, timeline=[at(2, set=out)],
                 faults={"fail_reads": [{"after": 3, "count": 1000, "status": 502}]})
    r.exit("a forge gone unreadable after the removal shows ends the wait", fx.run("--max-failures", "2"),
           "UNREADABLE")
    fx.edit(lambda m: m["faults"].clear())
    backdate(fx)
    r.exit("the removal suspected before the forge went unreadable is reported later", fx.run(), "DEQUEUED")


@test
def a_suspicion_ahead_of_the_clock_starts_again(r):
    fx = Fixture(in_queue=True, timeline=[at(2, set={"in_queue": False})])
    fx.run(*ONCE)
    fx.run(*ONCE)
    ahead = time.time() + 3600
    set_since(fx, ahead)
    run = fx.run(*ONCE)
    r.exit("a start ahead of the clock reports no removal", run, "TIMEOUT")
    since = saved_since(fx)
    r.check("a start ahead of the clock begins again at the present", since is not None and since < ahead - 1800,
            "%r, was %r" % (since, ahead))
    backdate(fx)
    r.exit("the restarted suspicion is reported once it is old enough", fx.run(), "DEQUEUED")

    fx = Fixture(in_queue=True, clock=1000, timeline=[at(2, set={"in_queue": False}), at(3, set={"clock": 995})])
    fx.run(*ONCE)
    fx.run(*ONCE)
    fx.edit(lambda m: m.update(clock=990))
    fx.run(*ONCE)
    r.eq("a clock set back 10 seconds starts the suspicion again after that poll's read", saved_since(fx), 995)


@test
def state_files_from_before_the_suspicion(r):
    old = {"schema": 1, "repo": "acme/tickets", "request": 42, "head": H1, "queued_seen": True, "armed": False,
           "failed": [], "seen": {"review_comments": [], "reviews": [], "issue_comments": []}}
    fx = Fixture()
    write(fx.state_file, json.dumps(old))
    fx.run(*ONCE)
    backdate(fx)
    run = fx.run()
    r.exit("a state file without the suspicion resumes and reports the removal", run, "DEQUEUED")
    r.eq("it reports the removal on the later run's first poll", run.polls(), 2)
    for held in (True, "yes", 7):
        fx = Fixture()
        write(fx.state_file, json.dumps(dict(old, queued_seen=False, removal_suspected=held)))
        r.exit("an unused removal_suspected of %r is passed over" % held, fx.run(*ONCE), "TIMEOUT")
    fx = Fixture()
    write(fx.state_file, json.dumps(dict(old, removal_since=None)))
    r.exit("a state file holding a null start resumes", fx.run(*ONCE), "TIMEOUT")
    for label, held in (("a word", "yes"), ("a bool", True), ("a NaN", float("nan")), ("infinity", float("inf")),
                        ("a number past any clock", 10 ** 400)):
        fx = Fixture()
        write(fx.state_file, json.dumps(dict(old, removal_since=held)))
        r.exit("a state file holding %s where the start belongs is refused" % label, fx.run(*ONCE),
               "STATE-UNREADABLE")


@test
def finished_checks_name_the_wait_for_the_merge(r):
    onward = ("EXIT CHECKS-DONE not merged yet; to wait for the merge, run this same watch again without --reset: it "
              "ends on the merge and on a removal from the merge queue while it runs, which a loop on the merged state "
              "sleeps through")
    pending = [run_check("lint"), run_check("tests", "IN_PROGRESS", None)]
    done = [run_check("lint"), run_check("tests")]
    red = [run_check("lint", "COMPLETED", "FAILURE"), run_check("tests")]

    fx = Fixture(checks=pending, clock=1000, timeline=[at(3, set={"checks": done, "in_queue": True}),
                                                       at(5, set={"in_queue": False}), at(6, set={"clock": 1030})])
    run = fx.run()
    r.eq("checks that finished green name the wait for the merge on the last line", run.last, onward)
    again = fx.run()
    r.exit("the same watch run again ends on the removal from the queue", again, "DEQUEUED")
    r.eq("a removal names no wait for the merge", again.last, "EXIT DEQUEUED")

    fx = Fixture(checks=pending, timeline=[at(2, set={"checks": done}), at(4, set={"state": "MERGED"})])
    r.eq("a request not in the queue at that poll is told too", fx.run().last, onward)
    r.exit("the same watch run again ends on the merge", fx.run(), "CLOSED")

    red_pending = [red[0], pending[1]]
    fx = Fixture(checks=red_pending, timeline=[at(3, set={"checks": red})])
    fx.run()
    r.eq("checks that finished with a failure name no wait for the merge", fx.run().last, "EXIT CHECKS-DONE")
    fx = Fixture(checks=red_pending, timeline=[at(3, set={"checks": red})])
    r.eq("a failure passed over by --ignore-check does not hide the line",
         fx.run("--ignore-check", "lint").last, onward)
    fx = Fixture(checks=pending, timeline=[at(2, set={"checks": done},
                                              append={"issue_comments": request_comment(60, "bob", "x")})])
    r.eq("a comment in the same poll keeps its bare exit", fx.run().last, "EXIT COMMENT")


# --- the time bound, restarts and state ----------------------------------------


@test
def time_bound(r):
    fx = Fixture()
    run = fx.run("--timeout", "3")
    r.exit("nothing happening ends the wait at the time bound", run, "TIMEOUT")
    r.eq("the time bound is a clean exit", run.rc, 0)
    r.check("the wait lasted the bound and no longer", 2.9 <= run.elapsed < 7.5, run.elapsed)
    r.check("the request was polled more than once", run.polls() >= 2, run.polls())
    slow = fx.run("--interval", "40", "--timeout", "4")
    r.check("the last sleep is cut to the time bound", slow.exit == "TIMEOUT" and slow.elapsed < 20,
            (slow.exit, slow.elapsed))
    r.check("the first line says what was baselined",
            run.out.startswith("WATCHING acme/tickets#42 head=%s" % H1[:12]), run.out)


@test
def a_restart_continues(r):
    fx = Fixture(review_comments=[review_comment(1, "bob", "first batch")],
                 timeline=[at(2, append={"review_comments": review_comment(2, "alice", "second batch")})])
    first = fx.run()
    r.exit("the first run ends on the comment that arrived", first, "COMMENT")
    r.check("the run records what it has seen under the state folder", os.path.exists(fx.state_file),
            fx.state_file)
    r.eq("the script writes nothing under the home folder (macOS's stock python makes Library itself)",
         [e for e in os.listdir(os.path.join(fx.root, "home")) if e != "Library"], [])
    fx.edit(lambda m: m["issue_comments"].append(request_comment(9, "carol", "arrived between runs")))
    second = fx.run()
    r.exit("the restart reports what arrived while no watch ran", second, "COMMENT")
    r.check("the restart reports only that", "arrived between runs" in second.out
            and "second batch" not in second.out and "first batch" not in second.out, second.out)
    r.check("the restart says it resumed", second.out.startswith("RESUMED"), second.out)
    third = fx.run(*QUIET)
    r.exit("a restart after both reports has nothing new", third, "TIMEOUT")

    fx = Fixture()
    proc = subprocess.Popen(fx.argv("42", ["--timeout", "30"]), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            env=fx.env(), cwd=os.path.join(fx.root, "work"))
    deadline = time.monotonic() + 15
    while not os.path.exists(fx.state_file) and time.monotonic() < deadline:
        time.sleep(0.05)
    proc.send_signal(signal.SIGTERM)
    proc.wait(timeout=10)
    fx.edit(lambda m: m["review_comments"].append(review_comment(77, "alice", "landed while killed")))
    run = fx.run()
    r.exit("a watch killed mid-wait loses nothing that landed before its restart", run, "COMMENT")
    r.check("the killed watch's baseline was kept: only the new comment is reported",
            "landed while killed" in run.out and run.out.count("new COMMENT") == 1, run.out)


@test
def state_file_trouble(r):
    fx = Fixture()
    write(fx.state_file, "{not json")
    run = fx.run()
    r.exit("a state file that is not this watch's stops the run", run, "STATE-UNREADABLE")
    r.eq("a refused state file is exit status 2", run.rc, 2)
    r.eq("a refused state file makes no call to the forge", fx.calls(), [])
    write(fx.state_file, json.dumps({"schema": 1, "repo": "other/repo", "request": 42, "head": H1,
                                     "queued_seen": False, "armed": False, "failed": [],
                                     "seen": {"review_comments": [], "reviews": [], "issue_comments": []}}))
    run = fx.run()
    r.exit("a state file of another repository stops the run", run, "STATE-UNREADABLE")
    run = fx.run("--reset", *QUIET)
    r.exit("--reset discards the state file and takes a new baseline", run, "TIMEOUT")
    r.check("the state file is rewritten as this watch's", json.load(open(fx.state_file))["repo"] == "acme/tickets")


@test
def pagination(r):
    many = [review_comment(i, "bob", "old %d" % i) for i in range(1, 131)]
    fx = Fixture(review_comments=many,
                 timeline=[at(2, append={"review_comments": review_comment(999, "alice", "the new one")})])
    run = fx.run()
    r.exit("a baseline of more than a page does not report its second page", run, "COMMENT")
    r.check("only the comment that arrived is reported", run.out.count("new COMMENT") == 1
            and "the new one" in run.out, run.out)
    r.eq("it did not end before the comment arrived", run.polls(), 2)
    checks = [run_check("job-%03d" % i) for i in range(150)]
    checks[140] = pending("job-140")
    done = [run_check("job-%03d" % i) for i in range(150)]
    fx = Fixture(checks=checks, timeline=[at(3, set={"checks": done})])
    run = fx.run()
    r.exit("a pending check on the second page of the rollup arms the all-done exit", run, "CHECKS-DONE")
    r.eq("and its finishing ended the wait", run.polls(), 3)
    fx = Fixture(checks=[run_check("job-%03d" % i) for i in range(149)] + [failed("job-149")])
    run = fx.run()
    r.exit("a failure on the second page of the rollup is seen", run, "CHECK-FAILED")


@test
def unreadable_forge(r):
    fx = Fixture(faults={"fail_reads": [{"count": 1000, "status": 502}]})
    run = fx.run("--max-failures", "2")
    r.exit("a forge that never answers stops the watch UNREADABLE", run, "UNREADABLE")
    r.eq("an unreadable forge is exit status 1", run.rc, 1)
    r.check("the stop says what the forge said", "502" in run.out, run.out)
    r.eq("each failed poll was retried three times", len(fx.calls()), 6)

    fx = Fixture(faults={"fail_reads": [{"count": 4, "status": 502}]},
                 timeline=[at(2, append={"issue_comments": request_comment(60, "bob", "after the outage")})])
    run = fx.run()
    r.exit("a forge that fails for a poll and recovers does not end the watch", run, "COMMENT")
    r.check("the comment that arrived during the outage is reported", "after the outage" in run.out, run.out)

    fx = Fixture(faults={"fail_reads": [{"count": 3, "status": 502}, {"after": 2, "count": 3, "status": 502}]},
                 timeline=[at(4, append={"issue_comments": request_comment(61, "bob", "between outages")})])
    run = fx.run("--max-failures", "2")
    r.exit("two failed polls with a good one between them do not stop the watch", run, "COMMENT")

    fx = Fixture(faults={"unauthenticated": True})
    run = fx.run()
    r.exit("a refused credential stops the watch at the first poll", run, "UNREADABLE")
    r.eq("a refused credential is not retried", len(fx.calls()), 1)

    fx = Fixture()
    run = fx.run("--repo", "acme/missing")
    r.exit("a repository the forge cannot resolve stops the watch at the first poll", run, "UNREADABLE")
    r.check("a repository the forge cannot resolve is not polled again", len(fx.calls()) <= 3, fx.calls())


# --- the request, the forge, the shape of the calls ----------------------------


def with_origin(fx, url):
    work = os.path.join(fx.root, "work")
    env = dict(fx.env())
    subprocess.run(["git", "init", "-q", work], check=True, capture_output=True, env=env)
    subprocess.run(["git", "-C", work, "remote", "add", "--", "origin", url], check=True, capture_output=True,
                   env=env)
    return work


@test
def request_forms(r):
    for url in ("https://github.com/acme/tickets.git", "https://github.com/acme/tickets",
                "https://GitHub.com/acme/tickets.git",
                "git@github.com:acme/tickets.git", "ssh://git@github.com/acme/tickets.git"):
        fx = Fixture(timeline=[at(2, append={"issue_comments": request_comment(70, "bob", "found it")})])
        run = fx.run(repo=None, cwd=with_origin(fx, url))
        r.exit("the repository is read from origin spelled %s" % url, run, "COMMENT")
    fx = Fixture(timeline=[at(2, append={"issue_comments": request_comment(71, "bob", "by url")})])
    run = fx.run(request="https://github.com/acme/tickets/pull/42?x=1", repo=None)
    r.exit("a pull request URL names the repository and the number", run, "COMMENT")
    for url in ("https://gitlab.com/acme/tickets.git", "https://github.com.evil.example/acme/tickets"):
        fx = Fixture()
        run = fx.run(repo=None, cwd=with_origin(fx, url))
        r.exit("an origin that is not github.com is refused: %s" % url, run, "UNSUPPORTED-FORGE")
        r.eq("a refused forge is exit status 2: %s" % url, run.rc, 2)
        r.eq("a refused forge makes no call: %s" % url, fx.calls(), [])
    fx = Fixture()
    run = fx.run(request="https://gitlab.com/acme/tickets/pull/42", repo=None)
    r.exit("a URL on another host is refused", run, "UNSUPPORTED-FORGE")
    for bad in ("forty-two", "42x", ""):
        fx = Fixture()
        r.exit("a request that is no number or URL is refused: %r" % bad, fx.run(request=bad), "BAD-REQUEST")
    fx = Fixture()
    r.exit("--repo that is not OWNER/NAME is refused", fx.run("--repo", "acme"), "BAD-REQUEST")
    r.eq("a refused request makes no call", fx.calls(), [])
    fx = Fixture()
    r.exit("no origin and no --repo is refused", fx.run(repo=None), "BAD-REQUEST")


def answering(host):
    return "echo 'hostname %s'" % host


def news():
    return Fixture(timeline=[at(2, append={"issue_comments": request_comment(72, "bob", "found it")})])


@test
def an_ssh_alias_origin(r):
    for url in ("gh-alias:acme/tickets.git", "git@gh-alias:acme/tickets", "gh_alias.x:/acme/tickets",
                "ssh://git@gh-alias/acme/tickets.git", "ssh://gh-alias:22/acme/tickets"):
        fx = news()
        fx.ssh(answering("github.com"))
        r.exit("an ssh alias of github.com is watched: %s" % url, fx.run(repo=None, cwd=with_origin(fx, url)),
               "COMMENT")
    for url, asked in (("ssh://git@gh-alias:443/acme/tickets", "-G -p 443 -- git@gh-alias git-upload-pack"),
                       ("gh-alias:acme/tickets", "-G -- gh-alias git-upload-pack")):
        fx = news()
        fx.ssh(answering("github.com"))
        fx.run(repo=None, cwd=with_origin(fx, url))
        r.eq("ssh is asked with the user, port and a command as git sends them: %s" % url, fx.ssh_calls(), [asked])
    for host in ("ssh.github.com", "GitHub.com"):
        fx = news()
        fx.ssh(answering(host))
        r.exit("an alias that ssh resolves to %s is watched" % host,
               fx.run(repo=None, cwd=with_origin(fx, "gh-alias:acme/tickets")), "COMMENT")
    fx = news()
    r.exit("GitHub's address for ssh on port 443 is watched",
           fx.run(repo=None, cwd=with_origin(fx, "ssh://git@ssh.github.com:443/acme/tickets.git")), "COMMENT")
    fx = Fixture()
    fx.ssh(answering("github.com"))
    rc, got, err = fx.state(repo=None, cwd=with_origin(fx, "gh-alias:acme/tickets"))
    r.check("the state command reads through an ssh alias", rc == 0 and isinstance(got, dict), (rc, got, err))


@test
def an_ssh_name_for_another_host(r):
    for label, answer in (("another host", answering("ghe.invalid")),
                          ("a lookalike host", answering("github.com.evil.example")),
                          ("no host", "exit 255")):
        fx = Fixture()
        fx.ssh(answer)
        run = fx.run(repo=None, cwd=with_origin(fx, "git@gh-alias:acme/tickets"))
        r.exit("an alias ssh resolves to %s is refused" % label, run, "UNSUPPORTED-FORGE")
        r.eq("an alias ssh resolves to %s: exit status 2, no forge call" % label, (run.rc, fx.calls()), (2, []))
        r.check("an alias ssh resolves to %s: the URL and --repo are named as the way on" % label,
                "pass its URL or --repo OWNER/NAME" in run.last + run.out, run.out)


@test
def what_ssh_is_not_asked(r):
    for url in ("git@-bad:acme/tickets", "-bad:acme/tickets", "-bad@gh-alias:acme/tickets",
                "ssh://-bad/acme/tickets", "gh;alias:acme/tickets", "$(alias):acme/tickets"):
        fx = Fixture()
        fx.ssh(answering("github.com"))
        run = fx.run(repo=None, cwd=with_origin(fx, url))
        r.exit("a name ssh could read as more than a name is refused: %s" % url, run, "UNSUPPORTED-FORGE")
        r.eq("a name ssh could read as more than a name is not passed to it: %s" % url, fx.ssh_calls(), [])
    for url in ("https://gh-alias/tickets", "git://gh-alias/tickets", "gh-alias::acme/tickets", "https://gitlab.com/acme/tickets.git",
                "git@github.com:acme/tickets.git", "ssh://git@github.com/acme/tickets"):
        fx = news()
        fx.ssh(answering("github.com"))
        fx.run(*QUIET, repo=None, cwd=with_origin(fx, url))
        r.eq("an address that needs no lookup does not reach ssh: %s" % url, fx.ssh_calls(), [])


@test
def an_ssh_that_cannot_answer(r):
    fx = Fixture()
    os.remove(os.path.join(fx.root, "bin", "ssh"))
    os.symlink(shutil.which("git"), os.path.join(fx.root, "bin", "git"))
    fx.extra["PATH"] = os.path.join(fx.root, "bin")
    run = fx.run(repo=None, cwd=with_origin(fx, "gh-alias:acme/tickets"))
    r.exit("an alias with no ssh to ask is refused", run, "UNSUPPORTED-FORGE")
    fx = Fixture()
    fx.ssh("sleep 20")
    run = fx.run(repo=None, cwd=with_origin(fx, "gh-alias:acme/tickets"))
    r.exit("an ssh that hangs is refused", run, "UNSUPPORTED-FORGE")
    r.check("an ssh that hangs, or leaves a child behind, is given up on", run.elapsed < 15, run.elapsed)


@test
def reads_only(r):
    fx = Fixture(in_queue=True, review_comments=[review_comment(1, "bob", "x")],
                 timeline=[at(3, append={"review_comments": review_comment(2, "alice", "y")})])
    fx.run()
    calls = fx.calls()
    flags = {a for call in calls for a in call if a.startswith("-")}
    r.check("every call is a `gh api` call", all(c[0] == "api" for c in calls), calls)
    r.check("no call names a method, a body file or a mutation",
            not (flags & {"-X", "--method", "--input"}) and not any("mutation" in " ".join(c) for c in calls),
            flags)
    r.check("the only POST-style call is the GraphQL read", all(
        c[1] == "graphql" or c[1] == "user" or c[1].startswith("repos/acme/tickets/") for c in calls), calls)
    r.check("the surfaces are read at 100 an item", all("per_page=100" in c[1] for c in calls
                                                       if c[1].startswith("repos/")), calls)


@test
def stand_in(r):
    fx = Fixture(review_comments=[review_comment(i, "bob", "x") for i in range(1, 151)],
                 timeline=[at(2, set={"head": H2})])

    def gh(*args):
        return subprocess.run(["gh"] + list(args), capture_output=True, env=fx.env())

    page = json.loads(gh("api", "repos/acme/tickets/pulls/42/comments?per_page=1000&page=1").stdout)
    r.eq("the stand-in caps a page at a hundred as GitHub does", len(page), 100)
    page = json.loads(gh("api", "repos/acme/tickets/pulls/42/comments?per_page=100&page=2").stdout)
    r.eq("the stand-in's second page holds the rest", len(page), 50)
    r.eq("the stand-in refuses a flag gh refuses", gh("api", "--bogus", "user").returncode, 1)
    r.eq("the stand-in refuses a method it does not serve", gh("api", "-X", "POST", "user").returncode, 1)
    short = gh("api", "graphql", "-f", "query=query { x }", "-f", "owner=acme", "-f", "name=tickets",
               "-F", "number=42")
    r.check("the stand-in refuses a query that does not name the fields it answers with",
            short.returncode == 1 and b"doesn't exist" in short.stderr, short.stderr)
    r.eq("no timeline entry is applied before a state read", fx.model()["head"], H1)


@test
def the_callers_colour_and_host_do_not_reach_gh(r):
    for label, name, value in (("a forced colour", "CLICOLOR_FORCE", "1"), ("a forced terminal", "GH_FORCE_TTY", "1"),
                               ("another host", "GH_HOST", "ghe.invalid")):
        fx = Fixture(timeline=[at(2, set={"head": H2})])
        fx.extra[name] = value
        run = fx.run(request="https://github.com/acme/tickets/pull/42", repo=None)
        r.exit("%s in the environment: the request is read" % label, run, "HEAD-MOVED")
    fx = Fixture()
    fx.extra["GH_HOST"] = "ghe.invalid"
    run = fx.run()
    r.exit("another host in the environment, a number with --repo: refused", run, "UNSUPPORTED-FORGE")
    r.eq("a number under another host is exit status 2", run.rc, 2)
    r.eq("a number under another host makes no call", fx.calls(), [])
    r.check("the refusal says where GH_HOST sends gh and how to go on",
            "GH_HOST sends gh to 'ghe.invalid'; only github.com is covered: if the request is on github.com, "
            "unset GH_HOST or pass its URL" in run.out, run.out)
    fx = Fixture(timeline=[at(2, set={"head": H2})])
    fx.extra["GH_HOST"] = "ghe.invalid"
    run = fx.run(repo=None, cwd=with_origin(fx, "git@github.com:acme/tickets.git"))
    r.exit("another host in the environment, a number through origin: the request is read", run, "HEAD-MOVED")
    fx = Fixture(timeline=[at(2, set={"head": H2})])
    fx.extra["GH_HOST"] = "GitHub.com"
    r.exit("GH_HOST naming github.com, a number with --repo: the request is read", fx.run(), "HEAD-MOVED")
    fx = Fixture(timeline=[at(2, set={"head": H2})], faults={"other_default_host": True})
    r.exit("a client configured for another host only: the request is read", fx.run(), "HEAD-MOVED")


# --- found by a reader who did not write the script ----------------------------


@test
def an_unread_end_is_not_a_quiet_one(r):
    fx = Fixture(faults={"fail_reads": [{"count": 1000, "status": 502}]})
    run = fx.run("--timeout", "0.5", "--interval", "0.2", "--max-failures", "100")
    r.exit("a time bound reached with the last poll unread is UNREADABLE, not a quiet TIMEOUT", run,
           "UNREADABLE")
    r.eq("a time bound reached with the last poll unread is exit status 1", run.rc, 1)
    fx = Fixture(faults={"fail_reads": [{"after": 2, "count": 1000, "status": 502}]},
                 timeline=[at(3, append={"issue_comments": request_comment(90, "bob", "never read")})])
    run = fx.run("--timeout", "3", "--interval", "0.3", "--max-failures", "100")
    r.exit("an outage over the last polls of the wait does not read as nothing happening", run,
           "UNREADABLE")
    fx = Fixture(faults={"stall": {"seconds": 8}})
    run = fx.run("--timeout", "0.5", "--max-failures", "100")
    r.exit("a gh that hangs ends the wait unreadable", run, "UNREADABLE")
    r.check("a hung gh does not carry the wait far past its time bound", run.elapsed < 2.4, run.elapsed)


@test
def the_last_line_is_one_exit_line(r):
    message = "Server Error (HTTP 500)\nrequest id abc123\n\tmore detail"
    fx = Fixture(faults={"fail_reads": [{"count": 1000, "status": 500, "message": message}]})
    run = fx.run("--max-failures", "1")
    r.exit("an error that spans lines still ends on one EXIT line", run, "UNREADABLE")
    r.check("the whole error is on that line", "request id abc123 more detail" in run.last, run.last)
    fx = Fixture(timeline=[at(2, append={"issue_comments": request_comment(91, "bob", "a \x1b[2J b\x07c")})])
    run = fx.run()
    r.exit("a comment with control characters ends the wait", run, "COMMENT")
    r.check("control characters in a comment body do not reach the output",
            "\x1b" not in run.out and "\x07" not in run.out and "a [2J b c" in run.out, run.out)


@test
def a_run_started_where_its_end_wakes_nobody(r):
    # `( watch-pr.py ... & )` inside a shell call that returns at once: the run outlives the call, its
    # parent becomes the system's first process, and its exit reaches no session.
    r.covered.add("DETACHED")
    if os.name != "posix":
        r.check("cannot be staged off POSIX: no process is handed to a first process there", True)
        return
    fx = Fixture()
    probe = os.path.join(fx.root, "ppid")
    subprocess.run(["sh", "-c", "( %s -c 'import os, time; time.sleep(0.5); print(os.getppid())' > %s & )"
                    % (shlex.quote(sys.executable), shlex.quote(probe))], check=True)
    if read_when(probe, lambda text: text.strip()).strip() != "1":
        r.check("cannot be staged here: a detached process is not handed to process 1", True)
        return
    for label, shape in detach_shapes():
        fx = Fixture()
        out = os.path.join(fx.root, "detached.out")
        subprocess.run(["sh", "-c", shape(shlex.join(fx.argv("42", [])), shlex.quote(out))],
                       check=True, env=fx.env(), cwd=os.path.join(fx.root, "work"))
        text = read_when(out, lambda text: "EXIT " in text)
        lines = [line for line in text.splitlines() if line.strip()]
        r.check("%s ends on DETACHED" % label, lines and lines[-1].startswith("EXIT DETACHED"), text)
        r.check("%s is told how to start it instead" % label, "background" in text, text)
        if "sleep" not in shape("", ""):
            r.eq("%s asks the forge nothing" % label, fx.calls(), [])
    run = fx.run(*QUIET)
    r.exit("a run whose starter stays to hear it is not detached", run, "TIMEOUT")
    out = os.path.join(fx.root, "waited.out")
    subprocess.run(["sh", "-c", "%s > %s 2>&1 & wait" % (shlex.join(fx.argv("42", list(QUIET))), shlex.quote(out))],
                   check=True, env=fx.env(), cwd=os.path.join(fx.root, "work"), timeout=60)
    text = read_when(out, lambda text: "EXIT " in text)
    r.check("a run its shell waits on with `& wait` is not detached", "EXIT TIMEOUT" in text, text)


@test
def arguments_are_checked_before_the_first_read(r):
    for flags in (("--interval", "0"), ("--interval", "-1"), ("--timeout", "nan"), ("--timeout", "inf"),
                  ("--timeout", "-5"), ("--interval", "nan")):
        fx = Fixture()
        run = fx.run(*flags, timeout=8)
        r.exit("%s %s is refused" % flags, run, "BAD-REQUEST")
        r.eq("%s %s is refused before any call" % flags, fx.calls(), [])
    fx = Fixture()
    sealed = os.path.join(fx.root, "home", "sealed")
    os.makedirs(sealed)
    os.chmod(sealed, 0o555)
    run = fx.run("--state", os.path.join(sealed, "state.json"))
    os.chmod(sealed, 0o755)
    r.exit("a state file that cannot be written stops the run", run, "STATE-UNREADABLE")
    r.check("the stop says it could not write", "cannot be written" in run.out, run.out)
    fx = Fixture()
    write(fx.state_file, json.dumps({"schema": 1, "repo": "acme/tickets", "request": 42, "head": H1,
                                     "queued_seen": False, "armed": False, "failed": [],
                                     "seen": {"review_comments": ["x"], "reviews": [], "issue_comments": []}}))
    run = fx.run()
    r.exit("a state file holding a string where an id belongs is refused", run, "STATE-UNREADABLE")


@test
def identities_ignore_letter_case(r):
    fx = Fixture(timeline=[at(2, append={"issue_comments": request_comment(92, "Author", "my own reply")}),
                           at(4, append={"issue_comments": request_comment(93, "bob", "theirs")})])
    run = fx.run()
    r.exit("the session's own comment in another letter case does not end the wait", run, "COMMENT")
    r.eq("the session's own comments are matched by login whatever the case", run.polls(), 4)
    fx = Fixture(timeline=[at(2, append={"issue_comments": request_comment(94, "bob", "x")})])
    fx.run()
    state_dir = os.path.dirname(fx.state_file)
    run = fx.run("--repo", "Acme/Tickets", *QUIET)
    r.check("a repository named in another letter case resumes the same watch", run.out.startswith("RESUMED"),
            run.out)
    other = Fixture()
    other.run("--repo", "Acme/Tickets", *QUIET)
    r.eq("a state file is named in lower case whatever the repository's spelling",
         os.listdir(os.path.dirname(other.state_file)), ["acme__tickets__42.json"])
    r.eq("a repository named in another letter case keeps one state file", len(os.listdir(state_dir)), 1)
    fx = Fixture(timeline=[at(2, append={"issue_comments": request_comment(95, "bob", "by url")})])
    run = fx.run(request="https://GitHub.com/acme/tickets/pull/42", repo=None)
    r.exit("a github.com URL in another letter case is read", run, "COMMENT")


@test
def the_resume_line_counts_what_was_seen(r):
    fx = Fixture(timeline=[at(2, append={"issue_comments": request_comment(96, "bob", "first")})])
    fx.run()
    fx.edit(lambda m: m["issue_comments"].append(request_comment(97, "bob", "second")))
    run = fx.run()
    r.exit("a comment that arrived between runs ends the resumed wait", run, "COMMENT")
    r.check("the resume line counts the ids it had seen, not the ids on the request",
            "RESUMED" in run.out and "1 request comments already seen" in run.out, run.out)


@test
def an_unreported_event_is_reported_on_restart(r):
    fx = Fixture(timeline=[at(3, append={"issue_comments": request_comment(98, "bob", "landed while the pipe was broken")})])
    proc = subprocess.Popen(fx.argv("42", []), stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=fx.env(),
                            cwd=os.path.join(fx.root, "work"))
    proc.stdout.readline()
    proc.stdout.close()
    proc.wait(timeout=30)
    proc.stderr.close()
    run = fx.run()
    r.exit("an event whose report could not be written is reported again on the restart", run, "COMMENT")
    r.check("the restart names it", "landed while the pipe was broken" in run.out, run.out)


@test
def a_forbidden_read_is_retried_like_any_other(r):
    fx = Fixture(faults={"fail_reads": [{"count": 2, "status": 403}]},
                 timeline=[at(2, append={"issue_comments": request_comment(99, "bob", "after the 403")})])
    run = fx.run()
    r.exit("a 403 that passes does not stop the watch", run, "COMMENT")


@test
def checks_that_vanish_or_share_a_name(r):
    fx = Fixture(checks=[pending("lint")], timeline=[
        at(2, set={"checks": []}),
        at(4, append={"issue_comments": request_comment(100, "bob", "x")})])
    run = fx.run()
    r.exit("a pending check that vanishes from the rollup is not a finish", run, "COMMENT")
    r.eq("it ended on the comment, not on the check list emptying", run.polls(), 4)
    fx = Fixture(checks=[pending("build"), pending("build")],
                 timeline=[at(2, set={"checks": [failed("build"), pending("build")]})])
    first = fx.run()
    r.exit("one of two checks of the same name failing ends the wait", first, "CHECK-FAILED")
    fx.edit(lambda m: m["timeline"].append(at(m["ticks"] + 2, set={"checks": [failed("build"), failed("build")]})))
    second = fx.run()
    r.check("a second check of the same name failing is reported after the first was",
            second.exit == "CHECK-FAILED" and "check failed: build (2 of that name)" in second.out, second.out)


# --- the state command ---------------------------------------------------------


@test
def the_state_command(r):
    fx = Fixture(merge_state="BLOCKED", in_queue=True,
                 checks=[pending("lint"), failed("tests"), run_check("build"), status_context("ci/legacy", "PENDING")],
                 threads=[thread("T1", (1, "alice"), (2, "bob")),
                          thread("T2", (3, "bob"), resolved=True),
                          thread("T3", (4, "carol"), outdated=True, line=None, original_line=7)])
    rc, got, err = fx.state()
    r.eq("the state command exits 0 with the state printed", rc, 0)
    if not isinstance(got, dict):
        r.check("the state command prints one JSON object", False, got)
        return
    r.eq("the request's own state is read", (got["repo"], got["number"], got["state"], got["head"], got["in_merge_queue"]),
         ("acme/tickets", 42, "OPEN", H1, True))
    r.eq("the viewer's login is read", got["viewer"], "author")
    r.eq("the merge state is read", got["merge_state"], "BLOCKED")
    r.eq("the checks are sorted into pending, failed and done",
         got["checks"], {"pending": ["lint", "ci/legacy"], "failed": ["tests"], "done": ["build"]})
    r.eq("a thread carries its resolution, place, count and last comment", got["threads"][0],
         {"id": "T1", "resolved": False, "outdated": False, "path": "src/app.py", "line": 3, "comments": 2,
          "last_comment": {"id": 2, "author": "bob"}})
    r.eq("resolution is read", [t["resolved"] for t in got["threads"]], [False, True, False])
    r.eq("an outdated thread's line falls back to where it was written", got["threads"][2]["line"], 7)
    r.eq("the state command writes nothing to stderr", err, "")
    fx = Fixture(threads=[thread("T4", (5, None))])
    rc, got, err = fx.state()
    r.check("a last comment by a deleted account has no author",
            rc == 0 and got["threads"][0]["last_comment"] == {"id": 5, "author": None}, (rc, got, err))


@test
def the_state_command_pages(r):
    many = [thread("T%03d" % i, (i, "bob")) for i in range(1, 131)]
    checks = [run_check("job-%03d" % i) for i in range(150)]
    checks[140] = pending("job-140")
    fx = Fixture(threads=many, checks=checks)
    rc, got, _ = fx.state()
    r.eq("a thread on the second page of the listing is read", [t["id"] for t in got["threads"]][-2:],
         ["T129", "T130"])
    r.eq("every thread is read once", len(got["threads"]), 130)
    r.eq("a pending check on the second page of the rollup is read", got["checks"]["pending"], ["job-140"])
    listing = [c for c in fx.calls() if c[1] == "graphql" and "reviewThreads" in " ".join(c)]
    r.eq("the thread listing is read a page at a time", len(listing), 2)


@test
def the_state_command_refuses_and_fails(r):
    for label, kwargs, want in (("a request that is no number or URL", {"request": "forty-two"}, "BAD-REQUEST"),
                                ("a URL on another host", {"request": "https://gitlab.com/acme/tickets/pull/42",
                                                           "repo": None}, "UNSUPPORTED-FORGE")):
        fx = Fixture()
        rc, got, err = fx.state(**kwargs)
        r.check("the state command refuses %s before any read" % label,
                rc == 2 and got is None and err.startswith(want + " ") and fx.calls() == [], (rc, got, err))
    fx = Fixture()
    fx.extra["GH_HOST"] = "ghe.invalid"
    rc, got, err = fx.state()
    r.check("the state command refuses a number with --repo under another host",
            rc == 2 and err.startswith("UNSUPPORTED-FORGE ") and fx.calls() == [], (rc, err))
    fx = Fixture(faults={"unauthenticated": True})
    rc, got, err = fx.state()
    r.check("a refused credential: the state command exits 1 and prints no object",
            rc == 1 and got is None and err.startswith("UNREADABLE "), (rc, got, err))
    fx = Fixture(faults={"threads_null": True})
    rc, got, err = fx.state()
    r.check("a thread listing that answers no request is unreadable at once",
            rc == 1 and err.startswith("UNREADABLE the review threads of acme/tickets#42 could not be read"),
            (rc, err))
    fx = Fixture(faults={"fail_reads": [{"count": 2, "status": 502}]})
    rc, got, _ = fx.state()
    r.check("a read that fails and recovers still prints the state", rc == 0 and isinstance(got, dict), (rc, got))
    calls = fx.calls()
    r.check("the state command only reads", all(c[0] == "api" and c[1] == "graphql" for c in calls)
            and not any("mutation" in " ".join(c) for c in calls), calls)


@test
def a_run_started_with_stdout_closed(r):
    if os.name != "posix":
        r.check("cannot be staged off POSIX: there is no shell to close stdout with", True)
        return
    fx = Fixture()
    proc = subprocess.run(["sh", "-c", 'exec "$@" >&-', "sh"] + fx.argv("42", QUIET), stderr=subprocess.PIPE,
                          env=fx.env(), cwd=os.path.join(fx.root, "work"), timeout=60)
    err = proc.stderr.decode("utf-8", "replace")
    r.check("a closed stdout: the watch runs to its bound with exit 0, without a traceback",
            proc.returncode == 0 and fx.calls() and "Traceback" not in err, "%s %s" % (proc.returncode, err))


# --- the vocabulary ------------------------------------------------------------


def vocabulary_check(covered, every_test_ran):
    results = Results("vocabulary")
    proc = subprocess.run([sys.executable, SCRIPT, "--print-exit-vocab"], capture_output=True)
    printed = proc.stdout.decode().split()
    results.eq("the exit vocabulary matches the expected list", printed, EXPECTED_EXITS)
    if not every_test_ran:
        return results
    uncovered = set(EXPECTED_EXITS) - covered
    results.check("every exit has a fixture", not uncovered, "without a fixture: %s" % sorted(uncovered))
    return results


def main(names):
    unknown = sorted(set(names) - {fn.__name__ for fn in TESTS} - {"vocabulary"})
    if unknown:
        print("unknown test: %s" % ", ".join(unknown))
        return 2
    passed = failed_rows = 0
    covered = set()
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        outcomes = list(pool.map(run_test, [fn for fn in TESTS if not names or fn.__name__ in names]))
    if not names or "vocabulary" in names:
        outcomes.append(vocabulary_check(set().union(*(o.covered for o in outcomes)), not names))
    for outcome in outcomes:
        print(outcome.name)
        covered |= outcome.covered
        for label, ok, detail in outcome.rows:
            if ok:
                passed += 1
                print("  PASS %s" % label)
            else:
                failed_rows += 1
                print("  FAIL %s" % label)
                if detail:
                    print("       %s" % str(detail)[:700])
    print("%d passed, %d failed" % (passed, failed_rows))
    for root in CREATED:
        shutil.rmtree(root, ignore_errors=True)
    return 1 if failed_rows else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
