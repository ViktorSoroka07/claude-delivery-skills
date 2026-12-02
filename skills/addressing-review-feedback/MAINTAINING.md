# Maintaining watch-pr.py

    python3 test_watch_pr.py [TEST ...]  # a fixture per exit and per trap, against the forge stand-in
    python3 mutate.py [MUTATION ...]     # breaks each check in turn, confirms its test catches it
    /usr/bin/python3 test_watch_pr.py    # the same suite on macOS's stock 3.9

Run them from this directory or by path; each finds its siblings itself.
`mutate.py` requires a green suite first and applies each mutation to a scratch
copy of the script, with a scratch home and state folder, so an interrupted
sweep leaves the real file as it was; it still never runs beside another suite
run, because the suite's time-bound fixtures read the machine's load.

## What the script is for

A session that waits on its own request after a push needs one exit per event
it would act on. Written as the finished state ("reviewed and every check
done"), the wait sleeps through every comment that lands before the slowest
job. The script holds the list of exits so the session does not design it each
time: a comment or review by another author, a failed check, the head moving,
the request closing, removal from the merge queue, every check finishing
during the wait, the time bound. It reads the forge and writes nothing but its
own state file; the `reads_only` fixture asserts that every call it makes is
a read.

## The two traps are state, and each has a fixture

- **A removal from the merge queue moves neither the request's state nor its
  head.** The only evidence is that the request was queued and now is not, so
  the script keeps `queued_seen` and reports a removal only while the request
  is still open. A merge is `CLOSED`, never also a removal.
- **An all-done state true at the baseline would fire at once.** The finish
  exit is armed only once a check has been seen pending, at the baseline or
  after it, and disarms when it fires. A new head starts the arming over.

## The stand-in interprets; it never echoes

`fake_gh.py` is reached through a `gh` shim installed first on `PATH`. It keeps
the request in `$FAKE_FORGE_DIR/model.json` and moves on a clock of its own:
each GraphQL read of the request's state is one tick, and a fixture's
`timeline` entries are applied when their tick is reached, so the fixture says
what the forge looks like at the third poll and the script cannot outrun it. It
honours `per_page` up to 100 as GitHub does, pages the check rollup by cursor,
refuses flags `gh api` refuses, and refuses a GraphQL query that lacks any name
on its own list of the fields the script reads (a match on the text, so a name
inside a longer one passes). Each call is logged to `calls.jsonl` before it is
handled. What it cannot check is the real schema: a field renamed on the
forge's side shows only in a live read, which is why a change to the query is
run once against a public request (`python3 watch-pr.py <number> --repo
OWNER/NAME --self nobody --timeout 15 --state <scratch file>`).

Expected values in a fixture are literals, never read back from the script: a
head, a count of polls, an exit name. Faults live in the model's `faults` map:
`fail_reads` (a list; each entry fails `count` calls with its `status` and an
optional `message`, once `after` state reads have been answered), `stall`
(every call sleeps first), `unauthenticated`, `no_user`.

## The suite derives its own population

The suite compares `watch-pr.py --print-exit-vocab` with its own expected list
and with the exits its assertions cover, so an exit added without a fixture
fails the suite. Every fixture runs the script with a home, a state folder and
a git configuration of its own (colour forced, and a `url.insteadOf` rule that
rewrites a GitHub address to its SSH form, which `git remote get-url` applies),
and with no forge credential in its environment.

## Changing a check means mutating it

`mutate.py` requires each mutation's text to appear exactly once and the edit
to change the copy, then requires the test holding the mutation's target
assertion to fail **on that assertion**. Assertion labels are the mutations'
targets, matched exactly: renaming a label means editing its mutation. A
mutation that survives, or that kills some other assertion, means the check is
not doing what its name claims.

The run takes minutes: the per-mutation fixture is one test, and the tests that
exhaust a retry or a time bound spend real seconds. Run the mutations of the
code a change touched by name; run the whole sweep before a push.

## The time bound, and what a failed read means

The bound is on the wait: a read's patience is cut to what is left of it, and
no retry starts past it, so a hung `gh` ends the wait within about a second,
plus the pause before a retry, of the bound. A bound reached with the last poll
unread is `UNREADABLE`, never a quiet `TIMEOUT`: "nothing happened" is a claim
about the request, and a watch that could not read it makes no such claim. Only
an authentication failure, a 404, an unresolvable repository or request, a `gh`
that cannot be started or an answer missing the fields the script reads is
fatal at once; a 403 may be a rate limit and gets the same five polls as a 5xx.
Arguments that would spin or never end (`--interval` of zero or less, a
negative, infinite or non-numeric `--timeout`) are refused before the first
read.

## State and restarts

The state file is `$XDG_STATE_HOME/delivery-skills/watch-pr/OWNER__NAME__N.json`
(under `~/.local/state` where that is unset). It is rewritten after every poll
that read the forge, so a killed watch loses nothing that landed before its
restart. A restart on the saved head resumes; on another head it is a new round, in which the ids
already seen stay seen and the head, the queue flag, the arming and the failed
checks start over. A comment that landed while the session worked and that its
push already handled is reported once more on that restart: dropping an unseen
comment is the worse error, so the script never baselines the ids on a new
head. The state is written after the exit is printed, so a report that could
not be written (a closed pipe) is repeated by the restart rather than lost.
The state file's name and its repository check ignore letter case, as GitHub
does. Two watches on one request race on one state file; the script does not
lock it.

## Not covered

- **Another forge.** Only GitHub is read: `UNSUPPORTED-FORGE` for an origin
  elsewhere. Azure DevOps has no merge queue and reports checks through policy
  evaluations, and GitLab through pipelines; neither shares a read with the
  GitHub one, so a second forge is a second reader, not a flag.
- **Edits and resolutions.** A reviewer editing an earlier comment, or
  resolving a thread, moves no id and is not news.
- **A CI run superseded by a newer one.** A runner that cancels the earlier
  run of a branch is read at push time, a different moment.

## Portability

The script runs on Python 3.9, macOS's stock interpreter: no `match`, no
runtime `X | Y` unions. Windows is out of scope: the `gh` shim is a shell
script, which the script's `subprocess` call cannot start there.
