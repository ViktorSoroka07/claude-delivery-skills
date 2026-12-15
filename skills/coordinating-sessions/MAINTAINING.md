# Maintaining wait-delegate.py

    python3 test_wait_delegate.py [TEST ...]   # a fixture per exit, played as a timeline

Run it from this directory or by path. The suite times things (a simulated
delegate moves on a clock while the script reads it every tenth of a second), so
a row that fails under machine load is run again alone before it is believed.
`$WAIT_DELEGATE_SCRIPT` names the copy of the script to test, which is how a
mutant is run without touching the real file.

## What the script is for

A coordinator that starts a session in a pane, or hands a task to a runtime that
keeps its own log, hears nothing when the delegate finishes or stops on a
question. The wait is one background command that ends on each event the
coordinator would act on. Written as the finished state alone ("the report
exists"), it sleeps through a delegate that wrote its report somewhere else,
through a question that reached only a log, and through a pane that went idle on
a question. The script holds the list of exits so the coordinator does not design
it each time: the briefed report, a log line that names a question, a change in a
status command's output, a change in a count command's numbers, a pane that stops
showing its working mark, a pane that never starts, a pane that is gone, a silence
bound, an overall bound.

## A count, not a state, for an event that repeats

A runtime's state fields say where a task is, not what happened to it: a plan
resubmitted after a steer leaves "plan, awaiting review" exactly as it was, and a
wait on that string sleeps through the resubmission. `--count-cmd` takes whole
numbers only and refuses anything else at its first read, so a state cannot be
passed where a count belongs; the caller counts the rows of each event instead.
`--count-from` takes the counts the caller last read, since a wait started after
the event would otherwise take the event for its baseline.

## A run nobody will hear end refuses to run

The script wakes a session only when the harness started it as a background
task, which tells the session when it exits. Started with `&` inside a call that
returns, it is handed to the system's first process (launchd, or init and
systemd on Linux), and its exit reaches no one, while the session that started
it believes it is watched, and a second copy started later competes with it for
the same events. So it reads its parent before its first read and at every read,
and ends on `DETACHED` once that parent, or the end of the chain of wrappers it
was started behind (`timeout`, `gtimeout`, `nohup`, `env`, and the `sh`, `bash`,
`zsh` and `dash` shells, at most four deep), is the first process. A harness
background task's shell has the harness as its parent, so the climb stops there.
The climb takes wrappers by name: a detached chain through a wrapper not in the
list is read as attached and runs to its silence bound. A first process of
any other name, as in a container whose own init is not one of those, is not
read as detached; neither is a run on Windows, where no process is handed on. A
run started on purpose by launchd or systemd is refused too, which nobody needs
today.

## The silence bound is mandatory

`--silence` has no default and the script refuses to start without it. Every
other exit is an event someone expected; the bound is the one that fires on the
event nobody did. Quiet is no new complete log line, no change in the status
command's output and no change in the screen's text with its digits and the
lines `--busy` matches removed: a working pane's spinner changes its clock, its
glyph and its verb every second, a stopped pane's never, and counting any of
them as activity would make every pane look alive and a wait on one that hung
inside a tool call would never end. A bound counts on the wall clock, since a
loop counted in sleeps stops counting while the machine sleeps; one such loop
ran fourteen and a half hours on a three hour bound.

## What each fixture is

Every fixture names a shape of wait recorded in kept coordinator sessions and the
failure that shape caused. `a_question_that_only_reached_the_log` is a runtime
that records a question to a person only as a log line while its state fields
stay as they were. `the_report_written_where_nobody_looked` is a report
written under a path whose separator had collapsed, which a wait on the briefed
path alone never sees and a pane's idle mark ends. `a_ruling_the_pane_never_picked_up`
is a ruling typed into a pane that was already idle: an idle read at the start is
the baseline, so the exit is armed by a busy mark seen, or ends as its own event
after a grace.

`a_plan_resubmitted_under_an_unchanged_status` and
`a_plan_resubmitted_before_the_wait_began` are the same resubmission, read by a
count, and read after it had already landed. `a_run_started_where_its_end_wakes_nobody`
stages the detached shapes, `( ... & )`, `... & sleep`, and the same behind
`nohup`, `sh -c` and a time limit where one is installed, and stages nothing
where a detached process is not handed to process 1; a run its shell waits on
with `& wait` is staged as attached.

`a_log_that_was_replaced` is a runtime that rotates its log by renaming a fresh
file over it: a fresh file longer than the old offset has its first lines read
from the middle unless the file's identity is watched, and a question on its first
line goes unseen.

## The suite derives its own population

The suite compares `--print-exit-vocab` with its own expected list and with the
exits its assertions cover, so an exit added without a fixture fails the suite.
Expected values in a fixture are literals, never read back from the script.
