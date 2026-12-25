#!/usr/bin/env python3
"""Fixture suite for wait-delegate.py: one fixture per exit, each played as a timeline.

    python3 test_wait_delegate.py           # every test, and the vocabulary check
    python3 test_wait_delegate.py NAME ...  # the named tests only ("vocabulary" names the check)

A fixture is a simulated delegate: files for its log, its screen, its state and its
report, and a timeline of (seconds, action) pairs a thread plays against them while
the script waits. The rows are shapes of waits recorded in kept coordinator sessions,
each named for the failure it would have been: a question that only ever reached a
log, a report written where nobody looked, a pane that went idle unseen. The suite
times things, so a row that fails under machine load is run again alone before it is
believed.

Prints one PASS or FAIL line per assertion. $WAIT_DELEGATE_SCRIPT names the copy of
the script to test.
"""

import concurrent.futures
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.environ.get("WAIT_DELEGATE_SCRIPT") or os.path.join(HERE, "wait-delegate.py")

EXPECTED_EXITS = [
    "REPORT", "QUESTION", "STATUS", "COUNT", "IDLE", "NEVER-BUSY", "GONE", "SILENT", "TIMEOUT",
    "UNREADABLE", "DETACHED", "BAD-USAGE",
]
INTERVAL = "0.1"
CREATED = []
WORKING = "* Working (esc to interrupt)"
INPUT_BOX = "> "


def write(path, text, mode="w"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, mode, encoding="utf-8", newline="") as f:
        f.write(text)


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


class Results:
    def __init__(self, name):
        self.name = name
        self.rows = []
        self.covered = set()

    def check(self, label, ok, detail=""):
        self.rows.append((label, bool(ok), detail))

    def eq(self, label, got, want):
        self.rows.append((label, got == want, "got %r, wanted %r" % (got, want)))

    def exit(self, label, run, name, code=0):
        self.covered.add(name)
        self.check(label, run.exit == name and run.rc == code,
                   "exit %r status %r\n%s%s" % (run.exit, run.rc, run.out, run.err))


class Child:
    """A delegate on disk, moved by a timeline while the script waits on it."""

    def __init__(self):
        self.root = tempfile.mkdtemp(prefix="wait-delegate-test-")
        CREATED.append(self.root)
        self.log = os.path.join(self.root, "task.log")
        self.screen = os.path.join(self.root, "screen.txt")
        self.status = os.path.join(self.root, "status.txt")
        self.count = os.path.join(self.root, "count.txt")
        self.report = os.path.join(self.root, "briefed", "report.md")
        self.reads = os.path.join(self.root, "reads.txt")
        self.timeline = []

    def at(self, seconds, action):
        """Play `action` that many seconds after the script has read its baselines; at 0, it is the
        state the script starts from."""
        if seconds <= 0:
            action()
        else:
            self.timeline.append((seconds, action))
        return self

    def append_log(self, seconds, text):
        return self.at(seconds, lambda: write(self.log, text, "a"))

    def show(self, seconds, text):
        return self.at(seconds, lambda: write(self.screen, text))

    def set_status(self, seconds, text):
        return self.at(seconds, lambda: write(self.status, text))

    def set_count(self, seconds, text):
        return self.at(seconds, lambda: write(self.count, text))

    def drop_screen(self, seconds):
        return self.at(seconds, lambda: os.remove(self.screen))

    def screen_cmd(self):
        return "echo x >> '%s'; cat '%s'" % (self.reads, self.screen)

    def status_cmd(self):
        return "cat '%s'" % self.status

    def count_cmd(self):
        return "cat '%s'" % self.count

    def run(self, *args, patience=25, env=None):
        """Start the script, play the timeline from the moment it reports its baselines read (a start
        slowed by machine load would otherwise move the timeline past the events), and collect it. The
        error stream joins the output: a reader that took the first line holds the rest of the pipe's
        buffer, which a second pipe's collector would not see."""
        proc = subprocess.Popen([sys.executable, SCRIPT, "--interval", INTERVAL] + list(args),
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env)
        watchdog = threading.Timer(patience, proc.kill)
        watchdog.start()
        first = proc.stdout.readline()
        start = time.monotonic()
        stop = threading.Event()

        def play():
            for seconds, action in sorted(self.timeline, key=lambda pair: pair[0]):
                if stop.wait(max(0, start + seconds - time.monotonic())):
                    return
                action()

        player = threading.Thread(target=play)
        player.start()
        try:
            rest = proc.stdout.read()
            proc.wait()
        finally:
            watchdog.cancel()
            stop.set()
            player.join()
        return Run(first + rest, b"", proc.returncode, time.monotonic() - start)


class Run:
    def __init__(self, out, err, rc, elapsed):
        self.out = out.decode("utf-8", "replace")
        self.err = err.decode("utf-8", "replace")
        self.rc = rc
        self.elapsed = elapsed
        lines = [line for line in self.out.splitlines() if line.strip()]
        self.last = lines[-1] if lines else ""
        self.exit = self.last.split()[1] if self.last.startswith("EXIT ") else None


TESTS = []


def test(fn):
    TESTS.append(fn)
    return fn


def run_test(fn):
    results = Results(fn.__name__)
    try:
        fn(results)
    except Exception as e:  # a fixture that cannot run is a failed row, not a crashed suite
        results.check("the fixture ran", False, "%s: %s" % (type(e).__name__, e))
    return results


# --- the events ----------------------------------------------------------------


@test
def a_question_that_only_reached_the_log(r):
    # A delegated task's question to a person is kept only as a line in its log; its state and
    # waiting fields stay as they were, so a wait on those two never sees it.
    c = Child()
    c.set_status(0, "in-progress|")
    c.append_log(0.0, "[work] reading the plan\n")
    c.append_log(0.4, "[approval] waiting for the person: pick a or b\n")
    run = c.run("--silence", "30", "--log", c.log, "--question", "waiting for the person",
                "--status-cmd", c.status_cmd())
    r.exit("a new log line matching the question ends the wait", run, "QUESTION")
    r.check("the line itself is in the output", "pick a or b" in run.out, run.out)
    r.check("the state fields never moved, and the wait did not need them", "status changed" not in run.out)
    c = Child()
    write(c.log, "[approval] waiting for the person: an old question\n")
    c.append_log(0.4, "[work] carrying on\n")
    c.set_status(0, "in-progress|")
    run = c.run("--silence", "1.2", "--log", c.log, "--question", "waiting for the person",
                "--status-cmd", c.status_cmd())
    r.exit("a question already in the log at the start is not a new one", run, "SILENT")


@test
def a_question_outside_the_console_encoding(r):
    c = Child()
    c.append_log(0.4, "[approval] чекаю на людину: а чи б\n")
    run = c.run("--silence", "30", "--log", c.log, "--question", "чекаю",
                env=dict(os.environ, PYTHONIOENCODING="cp1252"))
    r.exit("a question the console's encoding cannot spell ends the wait", run, "QUESTION")
    r.check("a question the console's encoding cannot spell is printed as written",
            "чекаю на людину: а чи б" in run.out, run.out)


@test
def an_argument_that_is_not_utf8(r):
    run = Child().run(os.fsdecode(b"--no-such-\xff"))
    r.exit("an argument that is not UTF-8 is refused like any other", run, "BAD-USAGE", 2)


@test
def a_question_in_a_query_of_the_log(r):
    # The same question, kept as a row of a table that a query prints. A row that was there at the
    # start is not new; the same row printed twice is two lines, and the second is.
    c = Child()
    write(c.log, "[work] started\n[approval] waiting for the person: an old question\n")
    c.append_log(0.4, "[work] reading\n")
    c.append_log(0.8, "[approval] waiting for the person: a new question\n")
    run = c.run("--silence", "30", "--log-cmd", "cat '%s'" % c.log, "--question", "waiting for the person")
    r.exit("a new row matching the question ends the wait", run, "QUESTION")
    r.check("it is the new one, not the old one", "a new question" in run.out and "an old question" not in run.out,
            run.out)
    c = Child()
    write(c.log, "[approval] waiting for the person: same words\n")
    c.append_log(0.5, "[approval] waiting for the person: same words\n")
    run = c.run("--silence", "30", "--log-cmd", "cat '%s'" % c.log, "--question", "waiting for the person")
    r.exit("a row repeated word for word is new again", run, "QUESTION")
    c = Child()
    write(c.log, "a\n")
    c.at(0.3, lambda: os.remove(c.log))
    run = c.run("--silence", "30", "--log-cmd", "cat '%s'" % c.log)
    r.exit("a query that starts failing is unreadable after three reads", run, "UNREADABLE", 1)


@test
def a_line_written_in_two_pieces_counts_once_complete(r):
    c = Child()
    c.append_log(0.3, "[approval] waiting for ")
    c.append_log(0.9, "the person: which?\n")
    run = c.run("--silence", "30", "--log", c.log, "--question", "waiting for the person")
    r.exit("a question is matched when its line is complete", run, "QUESTION")
    r.check("the whole line is reported", "waiting for the person: which?" in run.out, run.out)
    r.check("and not before its newline", run.elapsed >= 0.8, run.elapsed)


@test
def a_status_change(r):
    c = Child()
    c.set_status(0, "in-progress")
    c.set_status(0.5, "review")
    run = c.run("--silence", "30", "--status-cmd", c.status_cmd())
    r.exit("a change in the status command's output ends the wait", run, "STATUS")
    r.check("it names both states", "in-progress -> review" in run.out, run.out)


@test
def a_plan_resubmitted_under_an_unchanged_status(r):
    # A task revised its plan after a steer: one more plan-submitted row in its log, and its state
    # fields read "plan|awaiting-review" before and after, so a wait on them sleeps through it.
    c = Child()
    c.set_status(0, "plan|awaiting-review")
    c.set_count(0, "1 0\n")
    c.set_count(0.4, "2 0\n")
    run = c.run("--silence", "30", "--count-cmd", c.count_cmd(), "--status-cmd", c.status_cmd())
    r.exit("a count that rises ends the wait", run, "COUNT")
    r.check("it names both readings", "1 0 -> 2 0" in run.out, run.out)
    c = Child()
    c.set_status(0, "plan|awaiting-review")
    c.set_count(0, "2|0\n")
    c.set_count(0.4, "2|0\n")
    run = c.run("--silence", "1.2", "--count-cmd", c.count_cmd())
    r.exit("counts that do not move are quiet", run, "SILENT")


@test
def a_plan_resubmitted_before_the_wait_began(r):
    # The steer went out, the task revised its plan within seconds, and only then was the wait started:
    # its first read already holds the new row, so a baseline taken there sleeps through it.
    c = Child()
    c.set_count(0, "2 0\n")
    run = c.run("--silence", "30", "--count-from", "1 0", "--count-cmd", c.count_cmd())
    r.exit("counts already past the ones last seen end the wait at once", run, "COUNT")
    r.check("it names the counts last seen and the ones read", "1 0 -> 2 0" in run.out, run.out)
    r.check("at once, not at a later read", run.elapsed < 3, run.elapsed)
    c = Child()
    c.set_count(0, "1 0\n")
    run = c.run("--silence", "1.2", "--count-from", "1 0", "--count-cmd", c.count_cmd())
    r.exit("counts still at the ones last seen are quiet", run, "SILENT")


@test
def the_briefed_report(r):
    c = Child()
    c.at(0.5, lambda: write(c.report, ""))
    c.at(1.0, lambda: write(c.report, "done: head abc, verified, window 40%\n"))
    run = c.run("--silence", "30", "--report", c.report)
    r.exit("a non-empty report at the briefed path ends the wait", run, "REPORT")
    r.check("an empty file there did not", run.elapsed >= 0.9, run.elapsed)
    c = Child()
    write(c.report, "last round's report\n")
    c.at(0.5, lambda: write(c.report, "this round's report, longer\n"))
    run = c.run("--silence", "30", "--report", c.report)
    r.exit("a report from an earlier round does not count until it changes", run, "REPORT")
    r.check("and it ended on the change", run.elapsed >= 0.4, run.elapsed)


@test
def a_pane_that_went_idle(r):
    # A finished pane, or one stopped on a question, shows no working line and the input box; the
    # mark is on the screen for as long as nobody answers.
    c = Child()
    c.show(0, WORKING + "\n" + INPUT_BOX + "\n")
    c.show(0.6, "Waiting on your answer: which branch?\n" + INPUT_BOX + "\n")
    run = c.run("--silence", "30", "--screen-cmd", c.screen_cmd(), "--busy", r"Working \(esc", "--idle-polls", "3")
    r.exit("a screen that stops showing the working mark ends the wait", run, "IDLE")
    r.check("the end of the screen is in the output", "which branch?" in run.out, run.out)
    r.check("it took the reads it was told to", run.elapsed >= 0.8, run.elapsed)
    c = Child()
    c.show(0, WORKING + "\n")
    c.show(0.5, "thinking\n")
    c.show(0.65, WORKING + "\n")
    c.show(1.0, "thinking\n")
    c.show(1.15, WORKING + "\n")
    c.show(2.5, "done\n")
    run = c.run("--silence", "30", "--screen-cmd", c.screen_cmd(), "--busy", r"Working \(esc", "--idle-polls", "4")
    r.exit("a working mark that comes back before the reads are up is not idle", run, "IDLE")
    r.check("the wait went past the dip", run.elapsed >= 2.5, run.elapsed)


@test
def a_ruling_the_pane_never_picked_up(r):
    # A ruling typed into a pane that was already idle: an idle read at the start is the baseline,
    # not an end, and a pane that never starts working is its own event.
    c = Child()
    c.show(0, "idle\n" + INPUT_BOX + "\n")
    run = c.run("--silence", "30", "--grace", "0.6", "--screen-cmd", c.screen_cmd(), "--busy", r"Working \(esc")
    r.exit("a pane idle from the start and never busy is NEVER-BUSY, after the grace", run, "NEVER-BUSY")
    r.check("not at once", run.elapsed >= 0.5, run.elapsed)
    c = Child()
    c.show(0, "idle\n")
    c.show(0.4, WORKING + "\n")
    c.show(1.0, "idle again\n")
    run = c.run("--silence", "30", "--grace", "30", "--idle-polls", "3", "--screen-cmd", c.screen_cmd(),
                "--busy", r"Working \(esc")
    r.exit("a pane that starts, works and stops is IDLE", run, "IDLE")


@test
def a_runtime_that_stopped(r):
    # A delegate's server stopped listening while its task row still read as running.
    c = Child()
    alive = os.path.join(c.root, "alive")
    write(alive, "")
    c.set_status(0, "in-progress")
    c.at(0.5, lambda: os.remove(alive))
    run = c.run("--silence", "30", "--status-cmd", c.status_cmd(), "--alive-cmd", "test -e '%s'" % alive)
    r.exit("an alive command that stops succeeding ends the wait", run, "GONE")
    c = Child()
    run = c.run("--silence", "30", "--alive-cmd", "test -e '%s'" % os.path.join(c.root, "never"))
    r.exit("a runtime that is not up at the start is gone on the next read", run, "GONE")
    r.check("with no waiting for the silence bound", run.elapsed < 5, run.elapsed)
    c = Child()
    flag = os.path.join(c.root, "flag")
    run = c.run("--silence", "1.2", "--timeout", "3", "--log", c.log, "--alive-cmd",
                "test -e '%s' || { touch '%s'; exit 1; }" % (flag, flag))
    r.exit("one failed read of the runtime is not its end", run, "SILENT")


@test
def a_log_that_was_replaced(r):
    # A runtime that rotates its log by renaming a fresh file over it: a fresh file already longer than
    # the old offset has its first lines read from the middle unless the file's identity is watched.
    c = Child()
    c.append_log(0, "old line\n")
    new = os.path.join(c.root, "task.log.new")

    def rotate():
        write(new, "want to know which of the two shapes?\nmore\nmore\n")
        os.replace(new, c.log)

    c.at(0.5, rotate)
    run = c.run("--silence", "30", "--log", c.log, "--question", "^want")
    r.exit("a question on the first line of a replaced log is read", run, "QUESTION")


@test
def a_pane_that_closed(r):
    c = Child()
    c.show(0, WORKING + "\n")
    c.drop_screen(0.5)
    run = c.run("--silence", "30", "--screen-cmd", c.screen_cmd(), "--busy", r"Working \(esc")
    r.exit("a screen command that stops answering means the pane is gone", run, "GONE")
    c = Child()
    run = c.run("--silence", "30", "--screen-cmd", c.screen_cmd(), "--busy", r"Working \(esc")
    r.exit("a pane that is not there at the start is gone on the next read", run, "GONE")
    r.check("with no waiting for the silence bound", run.elapsed < 5, run.elapsed)
    c = Child()
    flag = os.path.join(c.root, "flag")
    c.show(0, WORKING + "\n")
    run = c.run("--silence", "1.2", "--timeout", "4", "--busy", r"Working \(esc", "--screen-cmd",
                "test -e '%s' || { touch '%s'; exit 1; }; cat '%s'" % (flag, flag, c.screen))
    r.exit("one failed read of the pane at the start is not its end", run, "SILENT")


# --- the bounds ----------------------------------------------------------------


@test
def silence_is_quiet_not_slowness(r):
    # A wait with only the finished state to end it sleeps through a delegate that stopped logging;
    # quiet is measured from the last line, and the bound is the caller's to choose.
    c = Child()
    c.append_log(0.0, "a\n")
    c.append_log(0.5, "b\n")
    run = c.run("--silence", "1.2", "--log", c.log)
    r.exit("no new log line for the silence bound ends the wait", run, "SILENT")
    r.check("measured from the last line, not from the start", run.elapsed >= 1.6, run.elapsed)
    c = Child()
    for i in range(1, 11):
        c.append_log(0.4 * i, "line %d\n" % i)
    run = c.run("--silence", "1.0", "--log", c.log, "--timeout", "3.2")
    r.exit("a delegate that keeps logging does not end it", run, "TIMEOUT")


@test
def a_ticking_clock_is_not_activity(r):
    c = Child()
    c.show(0, WORKING + "\nelapsed 0m 0s\n")
    for i in range(1, 30):
        c.show(0.1 * i, "%s\nelapsed %dm %ds\n" % (WORKING, i // 60, i))
    run = c.run("--silence", "1.2", "--screen-cmd", c.screen_cmd(), "--busy", r"Working \(esc", "--timeout", "6")
    r.exit("a screen whose digits alone change counts as quiet", run, "SILENT")
    r.check("and it ended on the silence bound, not the time bound", run.elapsed < 3.5, run.elapsed)
    c = Child()
    glyphs = "·✢✳✶✻✽"
    verbs = ["Whirring", "Pondering", "Hatching"]
    for i in range(0, 40):
        c.show(0.1 * i, "%s %s... (%ds · esc to interrupt)\n> \n" % (glyphs[i % len(glyphs)], verbs[i % 3], i))
    run = c.run("--silence", "1.2", "--screen-cmd", c.screen_cmd(), "--busy", r"esc to interrupt", "--timeout", "6")
    r.exit("a spinner whose glyph and verb change on a pane that does nothing counts as quiet", run, "SILENT")
    r.check("and it ended on the silence bound, not the time bound", run.elapsed < 3.5, run.elapsed)
    c = Child()
    c.show(0, WORKING + "\n")
    for i in range(1, 8):
        c.show(0.4 * i, WORKING + "\nreading file %s\n" % ("x" * i))
    run = c.run("--silence", "1.0", "--screen-cmd", c.screen_cmd(), "--busy", r"Working \(esc", "--timeout", "3.0")
    r.exit("a screen whose words change is activity", run, "TIMEOUT")
    c = Child()
    c.show(0, WORKING + "\nthe input box\n")
    c.show(0.5, "done\nthe input box\n")
    run = c.run("--silence", "5", "--screen-cmd", c.screen_cmd(), "--busy", r"interrupt\)$", "--idle-polls", "3",
                "--grace", "3")
    r.exit("a busy pattern anchored at a line end is matched line by line", run, "IDLE")


@test
def the_overall_bound(r):
    c = Child()
    for i in range(1, 12):
        c.append_log(0.25 * i, "line %d\n" % i)
    run = c.run("--silence", "1.0", "--timeout", "2.0", "--log", c.log)
    r.exit("a delegate that keeps logging is ended by the overall bound", run, "TIMEOUT")
    r.check("which is not early", run.elapsed >= 1.9, run.elapsed)


@test
def an_unreadable_source(r):
    c = Child()
    run = c.run("--silence", "30", "--status-cmd", "exit 1")
    r.exit("a status command that fails at the start is unreadable", run, "UNREADABLE", 1)
    c = Child()
    c.set_status(0, "ok")
    c.at(0.4, lambda: os.remove(c.status))
    run = c.run("--silence", "30", "--status-cmd", c.status_cmd())
    r.exit("a status command that starts failing is unreadable after three reads", run, "UNREADABLE", 1)
    c = Child()
    c.append_log(0, "a\n")

    def lock_log():
        # One rename makes the log both new and unreadable. Appending and then locking leaves a gap in
        # which a poll reads the new line, and a poll after the lock finds nothing new to open: no read
        # ever fails and the wait runs to its silence bound.
        locked = c.log + ".locked"
        fd = os.open(locked, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0)
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            f.write("a\nb\n")
        os.replace(locked, c.log)

    c.at(0.4, lock_log)
    run = c.run("--silence", "30", "--log", c.log)
    r.exit("a log that cannot be read is unreadable, with its name", run, "UNREADABLE", 1)
    c = Child()
    c.set_count(0, "1\n")
    c.set_count(0.4, "plan\n")
    run = c.run("--silence", "30", "--count-cmd", c.count_cmd())
    r.exit("a count command that stops printing numbers is unreadable after three reads", run, "UNREADABLE", 1)


@test
def a_count_command_that_prints_a_state(r):
    for label, text in (("a status word", "plan|awaiting-review\n"), ("numbers beside a word", "plan 2\n"),
                        ("nothing", "")):
        c = Child()
        c.set_count(0, text)
        run = c.run("--silence", "30", "--count-cmd", c.count_cmd(), patience=10)
        r.exit("%s at the start is refused" % label, run, "BAD-USAGE", 2)
        r.check("the refusal says to print counts (%s)" % label, "count" in run.out and "number" in run.out,
                run.out)


@test
def a_run_started_where_its_end_wakes_nobody(r):
    # `( wait-delegate.py ... & )` inside a shell call that returns at once: the run outlives the call,
    # its parent becomes the system's first process, and its exit reaches no session.
    r.covered.add("DETACHED")
    if os.name != "posix":
        r.check("cannot be staged off POSIX: no process is handed to a first process there", True)
        return
    probe = os.path.join(tempfile.mkdtemp(prefix="wait-delegate-test-"), "ppid")
    CREATED.append(os.path.dirname(probe))
    subprocess.run(["sh", "-c", "( %s -c 'import os, time; time.sleep(0.5); print(os.getppid())' > %s & )"
                    % (shlex.quote(sys.executable), shlex.quote(probe))], check=True)
    if read_when(probe, lambda text: text.strip()).strip() != "1":
        r.check("cannot be staged here: a detached process is not handed to process 1", True)
        return
    for label, shape in detach_shapes():
        c = Child()
        c.set_status(0, "a")
        out = os.path.join(c.root, "detached.out")
        argv = [sys.executable, SCRIPT, "--interval", INTERVAL, "--silence", "30", "--status-cmd",
                "echo x >> %s; %s" % (shlex.quote(c.reads), c.status_cmd())]
        subprocess.run(["sh", "-c", shape(shlex.join(argv), shlex.quote(out))], check=True)
        text = read_when(out, lambda text: "EXIT " in text)
        lines = [line for line in text.splitlines() if line.strip()]
        r.check("%s ends on DETACHED" % label, lines and lines[-1].startswith("EXIT DETACHED"), text)
        r.check("%s is told how to start it instead" % label, "background" in text, text)
        if "sleep" not in shape("", ""):
            r.check("%s reads nothing" % label, not os.path.exists(c.reads))
    c = Child()
    c.set_status(0, "a")
    c.set_status(0.5, "b")
    run = c.run("--silence", "30", "--status-cmd", c.status_cmd())
    r.exit("a run whose starter stays to hear it is not detached", run, "STATUS")
    c = Child()
    c.set_status(0, "a")
    out = os.path.join(c.root, "waited.out")
    argv = [sys.executable, SCRIPT, "--interval", INTERVAL, "--silence", "1.2", "--status-cmd", c.status_cmd()]
    subprocess.run(["sh", "-c", "%s > %s 2>&1 & wait" % (shlex.join(argv), shlex.quote(out))], check=True, timeout=30)
    text = read_when(out, lambda text: "EXIT " in text)
    r.check("a run its shell waits on with `& wait` is not detached", "EXIT SILENT" in text, text)


# --- the refusals --------------------------------------------------------------


@test
def arguments_are_checked_before_the_first_read(r):
    c = Child()
    write(c.screen, WORKING)
    cases = [
        ("no silence bound", ["--log", c.log]),
        ("a silence bound shorter than four reads", ["--silence", "0.2", "--log", c.log]),
        ("a silence bound longer than two hours", ["--silence", "9000", "--log", c.log]),
        ("a time bound shorter than the silence bound", ["--silence", "5", "--timeout", "2", "--log", c.log]),
        ("no source", ["--silence", "5"]),
        ("a screen with no busy pattern", ["--silence", "5", "--screen-cmd", c.screen_cmd()]),
        ("a question with no log", ["--silence", "5", "--question", "x", "--status-cmd", "true"]),
        ("a log and a log command", ["--silence", "5", "--log", c.log, "--log-cmd", "true"]),
        ("counts last seen with no count command", ["--silence", "5", "--count-from", "1", "--log", c.log]),
        ("counts last seen that are not numbers", ["--silence", "5", "--count-from", "plan", "--count-cmd",
                                                   "echo 1"]),
        ("a question that is not a regex", ["--silence", "5", "--log", c.log, "--question", "("]),
        ("a busy pattern that is not a regex", ["--silence", "5", "--screen-cmd", c.screen_cmd(), "--busy", "("]),
        ("a silence that is not a number", ["--silence", "soon", "--log", c.log]),
        ("a flag the script does not have", ["--silence", "5", "--log", c.log, "--wait-forever"]),
    ]
    for label, args in cases:
        run = c.run(*args, patience=10)
        r.exit("%s is refused" % label, run, "BAD-USAGE", 2)
    r.check("no read of the screen happened for any of them", not os.path.exists(c.reads))


@test
def reads_only(r):
    c = Child()
    c.set_status(0, "a")
    write(c.log, "one\n")
    write(c.report, "")
    c.set_status(0.4, "b")
    before = {p: open(p, "rb").read() for p in (c.log, c.report)}
    run = c.run("--silence", "30", "--log", c.log, "--report", c.report, "--status-cmd", c.status_cmd())
    after = {p: open(p, "rb").read() for p in (c.log, c.report)}
    r.exit("the run ended", run, "STATUS")
    r.check("the log and the report are as they were", before == after)


@test
def the_last_line_is_one_exit_line(r):
    c = Child()
    c.set_status(0, "a")
    c.set_status(0.3, "b")
    run = c.run("--silence", "30", "--status-cmd", c.status_cmd())
    lines = [line for line in run.out.splitlines() if line.startswith("EXIT ")]
    r.eq("exactly one EXIT line, and it is the last", (len(lines), lines[-1:] == [run.last]), (1, True))


# --- a session's own order of preference ---------------------------------------


@test
def the_report_written_where_nobody_looked(r):
    # A report written to a path with one separator collapsed into a dash is invisible to a wait on the
    # briefed path. The pane's idle mark, read beside it, still ends the wait.
    c = Child()
    c.show(0, WORKING + "\n")
    c.at(0.4, lambda: write(os.path.join(c.root, "elsewhere-report.md"), "done\n"))
    c.show(0.5, "all done\n" + INPUT_BOX + "\n")
    run = c.run("--silence", "30", "--report", c.report, "--screen-cmd", c.screen_cmd(),
                "--busy", r"Working \(esc", "--idle-polls", "3")
    r.exit("the pane's idle mark ends the wait the briefed path never would", run, "IDLE")
    r.check("the briefed path was never written", not os.path.exists(c.report))


@test
def a_run_started_with_stdout_closed(r):
    if os.name != "posix":
        r.check("cannot be staged off POSIX: there is no shell to close stdout with", True)
        return
    c = Child()
    argv = [sys.executable, SCRIPT, "--interval", INTERVAL, "--silence", "0.5", "--report", c.report]
    proc = subprocess.run(["sh", "-c", 'exec "$@" >&-', "sh"] + argv, stderr=subprocess.PIPE, timeout=25)
    err = proc.stderr.decode("utf-8", "replace")
    r.check("a closed stdout: the wait ends on its silence bound with exit 0, without a traceback",
            proc.returncode == 0 and "Traceback" not in err, "%s %s" % (proc.returncode, err))


# --- the vocabulary ------------------------------------------------------------


def vocabulary_check(covered, every_test_ran):
    results = Results("vocabulary")
    proc = subprocess.run([sys.executable, SCRIPT, "--print-exit-vocab"], capture_output=True)
    printed = proc.stdout.decode().split()
    results.eq("the exit vocabulary matches the expected list", printed, EXPECTED_EXITS)
    if every_test_ran:
        uncovered = set(EXPECTED_EXITS) - covered
        results.check("every exit has a fixture", not uncovered, "without a fixture: %s" % sorted(uncovered))
    return results


def main(names):
    unknown = sorted(set(names) - {fn.__name__ for fn in TESTS} - {"vocabulary"})
    if unknown:
        print("unknown test: %s" % ", ".join(unknown))
        return 2
    selected = [fn for fn in TESTS if not names or fn.__name__ in names]
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        outcomes = list(pool.map(run_test, selected))
    if not names or "vocabulary" in names:
        outcomes.append(vocabulary_check(set().union(*(o.covered for o in outcomes)), not names))
    passed = failed = 0
    for outcome in outcomes:
        print(outcome.name)
        for label, ok, detail in outcome.rows:
            if ok:
                passed += 1
                print("  PASS %s" % label)
            else:
                failed += 1
                print("  FAIL %s" % label)
                if detail:
                    print("       %s" % str(detail)[:700])
    print("%d passed, %d failed" % (passed, failed))
    for root in CREATED:
        shutil.rmtree(root, ignore_errors=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
