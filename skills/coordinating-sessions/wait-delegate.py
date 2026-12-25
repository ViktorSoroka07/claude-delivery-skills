#!/usr/bin/env python3
"""Wait on a delegate session; end on the first event a coordinator would act on, or on a silence bound.

    wait-delegate.py --silence SECONDS [--timeout SECONDS] [--interval SECONDS]
                     [--report PATH] [--log FILE | --log-cmd COMMAND] [--question REGEX]
                     [--status-cmd COMMAND] [--count-cmd COMMAND [--count-from COUNTS]]
                     [--alive-cmd COMMAND]
                     [--screen-cmd COMMAND --busy REGEX [--idle-polls N] [--grace SECONDS]]
    wait-delegate.py --print-exit-vocab

Each source is optional, and at least one is required. The first line printed, once
every source has been read for its baseline, is `watching: ...`; the last is
`EXIT <NAME> ...`, and the lines between say what was seen. Exit status: 0 when an
event, the silence bound or the time bound ended the wait, 1 when a source could
not be read, 2 on a refusal: of the arguments, of a count command that prints no
counts, or of a run nobody will hear end.

--silence is mandatory and has no default: a wait with no bound on quiet sleeps
through a delegate that stopped on a question and logged nothing. Quiet is no
new complete line in --log (or a new line in --log-cmd's output), no change in --status-cmd's or --count-cmd's output and no change in
--screen-cmd's text once its digits and the lines --busy matches are removed (a
spinner's clock, glyph and verb are not activity).

--count-cmd prints whole numbers only, one per event the wait is for (rows of a
plan submitted, of a question asked), and the wait ends when any of them moves.
A state word is refused there: an event that repeats, such as a plan resubmitted
after a steer, leaves the state exactly as it was. --count-from gives the counts
last seen before the wait was started; a first read that differs ends the wait,
so an event that landed between that look and the start is not taken for the
baseline.

Start the script as the shell tool's background task, so its exit wakes the
session; a run started with `&` inside a call that returns is handed to the
system's first process, and it ends on DETACHED at its next read, since its
exit would reach no one.
"""

import argparse
import collections
import hashlib
import os
import re
import subprocess
import sys
import time

EVENTS = ("REPORT", "QUESTION", "STATUS", "COUNT", "IDLE", "NEVER-BUSY", "GONE")
BOUNDS = ("SILENT", "TIMEOUT")
REFUSALS = ("DETACHED", "BAD-USAGE")
FAILURES = ("UNREADABLE",)
EXITS = EVENTS + BOUNDS + FAILURES + REFUSALS

READ_FAILURES = 3
GONE_FAILURES = 2
COMMAND_TIMEOUT = 30
SHOWN_LINES = 12
SHOWN_CHARS = 300
LONGEST_SILENCE = 7200
DIGITS = re.compile(r"\d+")
SPACE = re.compile(r"\s+")
COUNTS = re.compile(r"\s*\d+(?:[\s|,]+\d+)*\s*")
FIRST_PROCESSES = ("launchd", "init", "systemd")
WRAPPERS = ("timeout", "gtimeout", "nohup", "env", "sh", "bash", "zsh", "dash")
MAX_WRAPPERS = 4


class Stop(Exception):
    def __init__(self, name, message, code=0):
        super().__init__(message)
        self.name = name
        self.message = message
        self.code = code


def shown(text):
    text = SPACE.sub(" ", text).strip()
    return text if len(text) <= SHOWN_CHARS else text[:SHOWN_CHARS] + "..."


def run(command):
    """(ok, stdout) of a shell command, bounded in time; a command that cannot be run or does not
    finish is not ok."""
    try:
        proc = subprocess.run(command, shell=True, capture_output=True, timeout=COMMAND_TIMEOUT)
    except (subprocess.TimeoutExpired, OSError):
        return False, ""
    return proc.returncode == 0, proc.stdout.decode("utf-8", "replace")


def counts(text):
    """The numbers a count command printed, or None where it printed anything else."""
    return tuple(int(n) for n in DIGITS.findall(text)) if COUNTS.fullmatch(text) else None


def spelled(numbers):
    return " ".join(map(str, numbers))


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


def signature(screen, busy=None):
    """The screen with its digits and spacing removed, and every line the busy pattern matches
    dropped: a clock, a counter and a spinner's glyph or verb all change on a pane that does
    nothing, and none of them is activity."""
    if busy is not None:
        screen = "\n".join(line for line in screen.split("\n") if not busy.search(line))
    return hashlib.sha256(SPACE.sub(" ", DIGITS.sub("", screen)).encode()).hexdigest()


class Watch:
    """The clock is the wall clock: a loop counted in sleeps stops counting while the machine sleeps,
    and a bound that must hold across a closed laptop is read from the clock."""

    def __init__(self, args):
        self.args = args
        self.question = re.compile(args.question, re.M) if args.question else None
        self.busy = re.compile(args.busy, re.M) if args.busy else None
        self.started = time.time()
        self.last_activity = self.started
        self.report_seen = self.report_mark()
        self.offset, self.inode = self.log_state()
        self.pending = ""
        self.log_seen = collections.Counter()
        self.alive_failures = 0
        self.status0 = None
        self.status_failures = 0
        self.counts0 = None
        self.count_failures = 0
        self.screen_sig = None
        self.screen_failures = 0
        self.idle_polls = 0
        self.busy_seen = False
        self.lines = []
        if args.status_cmd:
            ok, out = run(args.status_cmd)
            if not ok:
                raise Stop("UNREADABLE", "--status-cmd cannot be run now: %s" % args.status_cmd, 1)
            self.status0 = out.strip()
        if args.count_cmd:
            ok, out = run(args.count_cmd)
            if not ok:
                raise Stop("UNREADABLE", "--count-cmd cannot be run now: %s" % args.count_cmd, 1)
            first = counts(out)
            if first is None:
                raise Stop("BAD-USAGE", "--count-cmd printed %r, not whole numbers: print the number of each "
                           "event you wait for (a count of rows), not a state, which a repeated event "
                           "leaves as it was" % shown(out), 2)
            self.counts0 = counts(args.count_from) if args.count_from else first
        if args.log_cmd:
            ok, out = run(args.log_cmd)
            if not ok:
                raise Stop("UNREADABLE", "--log-cmd cannot be run now: %s" % args.log_cmd, 1)
            self.log_seen = collections.Counter(line for line in out.splitlines() if line.strip())
        if args.alive_cmd and not run(args.alive_cmd)[0]:
            self.alive_failures = 1
        if args.screen_cmd:
            ok, out = run(args.screen_cmd)
            if ok:
                self.screen_sig = signature(out, self.busy)
                self.note_busy(out)
            else:
                self.screen_failures = 1

    def sources(self):
        names = ("report", "log", "log_cmd", "status_cmd", "count_cmd", "alive_cmd", "screen_cmd")
        return [name.replace("_cmd", "") for name in names if getattr(self.args, name)]

    # --- the sources ---------------------------------------------------------

    def report_mark(self):
        path = self.args.report
        if not path:
            return None
        try:
            stat = os.stat(path)
        except OSError:
            return None
        return (stat.st_mtime_ns, stat.st_size)

    def log_state(self):
        """(size, inode) of the log now, or (0, None) where it is not there yet."""
        if not self.args.log:
            return 0, None
        try:
            stat = os.stat(self.args.log)
        except OSError:
            return 0, None
        return stat.st_size, stat.st_ino

    def poll_report(self):
        if not self.args.report:
            return
        mark = self.report_mark()
        if mark is not None and mark != self.report_seen and mark[1] > 0:
            raise Stop("REPORT", "the briefed report is there: %s (%d bytes)" % (self.args.report, mark[1]))

    def poll_log(self, now):
        if not self.args.log:
            return
        size, inode = self.log_state()
        if inode is None:
            return
        if size < self.offset or (self.inode is not None and inode != self.inode):
            self.offset, self.pending = 0, ""
        self.inode = inode
        if size == self.offset:
            return
        try:
            with open(self.args.log, "rb") as fh:
                fh.seek(self.offset)
                data = fh.read(size - self.offset)
        except OSError as e:
            raise Stop("UNREADABLE", "--log cannot be read: %s" % e, 1) from e
        self.offset += len(data)
        text = self.pending + data.decode("utf-8", "replace")
        *complete, self.pending = text.split("\n")
        for line in complete:
            if not line.strip():
                continue
            self.last_activity = now
            if self.question and self.question.search(line):
                raise Stop("QUESTION", "a log line matches --question: %s" % shown(line))

    def poll_log_cmd(self, now):
        if not self.args.log_cmd:
            return
        ok, out = run(self.args.log_cmd)
        if not ok:
            self.log_failures = getattr(self, "log_failures", 0) + 1
            if self.log_failures >= READ_FAILURES:
                raise Stop("UNREADABLE", "--log-cmd failed %d times running" % self.log_failures, 1)
            return
        self.log_failures = 0
        counts = collections.Counter()
        fresh = []
        for line in out.splitlines():
            if not line.strip():
                continue
            counts[line] += 1
            if counts[line] > self.log_seen[line]:
                fresh.append(line)
        for line, count in counts.items():
            self.log_seen[line] = max(self.log_seen[line], count)
        for line in fresh:
            self.last_activity = now
            if self.question and self.question.search(line):
                raise Stop("QUESTION", "a log line matches --question: %s" % shown(line))

    def poll_alive(self):
        if not self.args.alive_cmd:
            return
        if run(self.args.alive_cmd)[0]:
            self.alive_failures = 0
            return
        self.alive_failures += 1
        if self.alive_failures >= GONE_FAILURES:
            raise Stop("GONE", "--alive-cmd failed %d times running: the delegate is gone" % self.alive_failures)

    def poll_status(self, now):
        if not self.args.status_cmd:
            return
        ok, out = run(self.args.status_cmd)
        if not ok:
            self.status_failures += 1
            if self.status_failures >= READ_FAILURES:
                raise Stop("UNREADABLE", "--status-cmd failed %d times running" % self.status_failures, 1)
            return
        self.status_failures = 0
        if out.strip() != self.status0:
            raise Stop("STATUS", "status changed: %s -> %s" % (shown(self.status0), shown(out)))

    def poll_count(self):
        if not self.args.count_cmd:
            return
        ok, out = run(self.args.count_cmd)
        now = counts(out) if ok else None
        if now is None:
            self.count_failures += 1
            if self.count_failures >= READ_FAILURES:
                raise Stop("UNREADABLE", "--count-cmd failed or printed no counts %d times running"
                           % self.count_failures, 1)
            return
        self.count_failures = 0
        if now != self.counts0:
            raise Stop("COUNT", "counts moved: %s -> %s" % (spelled(self.counts0), spelled(now)))

    def note_busy(self, screen):
        if self.busy.search(screen):
            self.busy_seen = True
            self.idle_polls = 0
        else:
            self.idle_polls += 1

    def poll_screen(self, now):
        if not self.args.screen_cmd:
            return
        ok, out = run(self.args.screen_cmd)
        if not ok:
            self.screen_failures += 1
            if self.screen_failures >= GONE_FAILURES:
                raise Stop("GONE", "--screen-cmd failed %d times running: the pane or session is gone"
                           % self.screen_failures)
            return
        self.screen_failures = 0
        sig = signature(out, self.busy)
        if sig != self.screen_sig:
            self.screen_sig = sig
            self.last_activity = now
        self.note_busy(out)
        tail = "\n".join(out.rstrip().splitlines()[-SHOWN_LINES:])
        if self.busy_seen and self.idle_polls >= self.args.idle_polls:
            raise Stop("IDLE", "no busy mark for %d reads after one was seen; the screen ends:\n%s"
                       % (self.idle_polls, tail))
        if not self.busy_seen and now - self.started >= self.args.grace:
            raise Stop("NEVER-BUSY", "no busy mark in the first %gs; the screen ends:\n%s"
                       % (self.args.grace, tail))

    # --- the loop ------------------------------------------------------------

    def wait(self):
        args = self.args
        while True:
            time.sleep(args.interval)
            refuse_detached()
            now = time.time()
            self.poll_report()
            self.poll_log(now)
            self.poll_log_cmd(now)
            self.poll_status(now)
            self.poll_count()
            self.poll_alive()
            self.poll_screen(now)
            if now - self.last_activity >= args.silence:
                raise Stop("SILENT", "nothing new in %gs (no log line, status, count or screen change)"
                           % (now - self.last_activity))
            if args.timeout and now - self.started >= args.timeout:
                raise Stop("TIMEOUT", "the time bound of %gs ended the wait" % args.timeout)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        print("EXIT BAD-USAGE %s" % message)
        sys.exit(2)


def parser():
    p = Parser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--silence", type=float, help="seconds of quiet that end the wait (required)")
    p.add_argument("--timeout", type=float, default=0, help="seconds in all (0 = no overall bound)")
    p.add_argument("--interval", type=float, default=15, help="seconds between reads (default 15)")
    p.add_argument("--report", help="the path the delegate was briefed to write its report to")
    p.add_argument("--log", help="a file the delegate's runtime appends lines to")
    p.add_argument("--log-cmd", help="a command printing the log's lines (a database query, a tail); "
                   "a line it prints that it did not before is new")
    p.add_argument("--question", help="a regex; a new log line matching it ends the wait")
    p.add_argument("--alive-cmd", help="a command that succeeds while the delegate's runtime is up")
    p.add_argument("--status-cmd", help="a command printing the delegate's state; a change ends the wait "
                   "(an event that repeats leaves a state as it was: use --count-cmd for those)")
    p.add_argument("--count-cmd", help="a command printing whole numbers, a count of each event waited for; "
                   "a change in any ends the wait")
    p.add_argument("--count-from", help="the counts last seen, as --count-cmd prints them; a first read that "
                   "differs ends the wait")
    p.add_argument("--screen-cmd", help="a command printing the delegate's screen")
    p.add_argument("--busy", help="a regex a screen matches while the delegate works")
    p.add_argument("--idle-polls", type=int, default=4, help="reads with no busy mark that mean idle (default 4)")
    p.add_argument("--grace", type=float, default=90,
                   help="seconds to see a busy mark in before NEVER-BUSY (default 90)")
    p.add_argument("--print-exit-vocab", action="store_true")
    return p


def refuse(args):
    if args.silence is None:
        return "--silence is required: say how long a quiet delegate may stay quiet before you look"
    if not 0 < args.interval:
        return "--interval must be above 0"
    if not 4 * args.interval <= args.silence <= LONGEST_SILENCE:
        return "--silence must be between 4 reads (%gs) and %ds" % (4 * args.interval, LONGEST_SILENCE)
    if args.timeout and args.timeout < args.silence:
        return "--timeout is shorter than --silence, so the silence bound could never end the wait"
    if bool(args.screen_cmd) != bool(args.busy):
        return "--screen-cmd and --busy go together"
    if args.question and not (args.log or args.log_cmd):
        return "--question reads --log or --log-cmd, and neither is given"
    if args.count_from is not None and not args.count_cmd:
        return "--count-from gives the counts --count-cmd last printed, and --count-cmd is not given"
    if args.count_from is not None and counts(args.count_from) is None:
        return "--count-from is whole numbers, as --count-cmd prints them"
    if args.log and args.log_cmd:
        return "--log and --log-cmd are two ways to read one log: give one"
    if args.idle_polls < 1 or args.grace <= 0:
        return "--idle-polls is at least 1 and --grace above 0"
    if not (args.report or args.log or args.log_cmd or args.status_cmd or args.count_cmd or args.alive_cmd
            or args.screen_cmd):
        return ("no source to wait on: give --report, --log, --log-cmd, --status-cmd, --count-cmd, --alive-cmd "
                "or --screen-cmd")
    for name in ("question", "busy"):
        try:
            re.compile(getattr(args, name) or "", re.M)
        except re.error as e:
            return "--%s is not a regex: %s" % (name, e)
    return None


def main(argv=None):
    if sys.stdout is not None:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    args = parser().parse_args(argv)
    if args.print_exit_vocab:
        print("\n".join(EXITS))
        return 0
    problem = refuse(args)
    if problem:
        print("EXIT BAD-USAGE %s" % problem)
        return 2
    try:
        refuse_detached()
        watch = Watch(args)
        print("watching: %s; silence bound %gs" % (", ".join(watch.sources()), args.silence), flush=True)
        watch.wait()
    except Stop as stop:
        print(stop.message)
        print("EXIT %s %s" % (stop.name, time.strftime("%H:%M:%S")))
        return stop.code
    return 0


if __name__ == "__main__":
    sys.exit(main())
