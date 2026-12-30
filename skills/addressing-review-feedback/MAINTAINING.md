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
the request closing, removal from the merge queue, what already waits on the
session as the watch starts, every check finishing during the wait, the time
bound. A run started with `&` inside a call that returns is handed to the
system's first process, and its exit reaches no one, so the script reads its
parent before every poll and ends on `DETACHED` once that parent, or the end of
the chain of wrappers it was started behind (`timeout`, `gtimeout`, `nohup`,
`env`, and the `sh`, `bash`, `zsh` and `dash` shells, at most four deep), is the
first process (launchd, or init and systemd on Linux; any other first process,
and Windows, are not read as detached). A harness background task's shell has
the harness as its parent, so the climb stops there; a wrapper not in the list
stops it too, and that run goes on to its time bound. It reads the forge and writes nothing but its
own state file; the `reads_only` fixture asserts that every call it makes is
a read.

## The two traps are state, and each has a fixture

- **A removal from the merge queue moves neither the request's state nor its
  head.** The only evidence is that the request was queued and now is not, so
  the script keeps `queued_seen` and reports a removal only while the request
  is still open. At a merge the forge can answer "open, not queued" for some
  seconds, state and queue in one response, so the first poll that shows it only
  saves `removal_since`, and `DEQUEUED` waits for a poll that still shows it at
  least 30 seconds later, whatever the interval and in whichever run. The start
  is taken after its read and the age before the confirming one, so a slow read
  does not count; a start ahead of the clock begins again at the present. A
  merge or a close seen by then is `CLOSED` alone, a return to the queue clears
  the suspicion, and a head move keeps it. Tests
  `removal_from_the_merge_queue`, `a_merge_shown_late_is_not_a_removal`,
  `a_return_to_the_queue_clears_a_suspected_removal` and
  `a_suspicion_ahead_of_the_clock_starts_again`.
  - **A removal reported late reads as a new one.** The script does not see a
    session push and arm the merge again between the removal and its report, so
    the `DEQUEUED` line says how long ago the request was first seen out: whole
    seconds under two minutes, whole minutes from there. The count starts from
    `removal_since`, which a clock
    set back behind it restarts; any other step shifts the age. Test
    `a_removal_reported_late_says_how_long_ago`.
- **An all-done state true at the baseline would fire at once.** The finish
  exit is armed only once a check has been seen pending, at the baseline or
  after it, and disarms when it fires. A new head starts the arming over.

## A merge names the close-out

`landed-branch.py` speaks after a merge the session's own command makes, and a
merge pressed elsewhere or made by the queue has no such command, so the
`EXIT CLOSED` line of a merged request says so and names `landing-merged-work`.
It has to be the last line: sessions read the end of the output, the harness
appends two lines of its own to it, and a session that reads three sees this
one alone. A request closed unmerged ends on a bare `EXIT CLOSED`. Landed
unverified, as a loan: its measure is in `BACKLOG.md`. Test `request_closed`.

## Finished checks name the wait for the merge

The checks finishing ends the watch while the merge is still to come, and a
session that takes the watch for done writes a loop on the merged state, which
sleeps through a removal from the merge queue. So an `EXIT CHECKS-DONE` with no
failed check says the request is not merged and that the same watch run again
ends on both. It does not ask whether the request is queued: a request enters
the queue seconds after its last check, often after the poll that ended the
watch. A failure outside `--ignore-check` leaves the exit bare, since the merge
is not what comes next there. A request that enters the queue after the first
run's last poll and is removed before the second run starts was never seen
queued, so that run reports no removal: its first line says "not in the merge
queue", and with no other event it waits to its time bound. One already queued
at the first run's last poll is reported by the second run as usual.
Landed unverified, as a loan: its measure is in `BACKLOG.md`. Test `finished_checks_name_the_wait_for_the_merge`.

## What already waits at the start

A baseline marks every id already on the request as seen, so a thread a
reviewer left before the wait began would never end it: the watch would sleep
to its time bound with the reviewer waiting. So the first poll of every run,
fresh or resumed, also reads the review threads and the merge state (the state
command's read), and `ACTIONABLE-AT-START` ends the wait at once on either of:

- **an unresolved thread whose last comment is another author's** and was
  already seen. A comment newer than the saved state is the comment exit's
  alone in that poll; the session's own login matches whatever its letter
  case, and with any `[bot]` dropped, since GraphQL spells an app's login
  without it while REST and `--self` carry it.
- **a BLOCKED merge with every check finished**: the rollup holds at least one
  check and none is pending, so nothing running will unblock it. An empty
  rollup, as just after a push, does not count.

Each is reported once across restarts, not once a run: the state file keeps
the reported (thread, last comment) pairs in `start_reported` and the head a
blocked merge was reported at in `blocked_head`. Without that, a thread the
session chose not to answer (a bot's), or a merge waiting on an approval the
session cannot give, would end every later wait at once: BLOCKED with every
check done is the resting state of a request awaiting review. A thread is
reported again only when its last comment changes, and a blocked merge again
on a new head. A comment the comment exit reported and nobody answered is
reported once more, by the next run's start: that is the reply a session
skipped while it answered the rest of a batch, and it costs one early wake to
a session that restarts the watch before answering. Both keys are optional on read, so a state file from before the
exit resumes, and it reports once what waits. The exit ranks after the comment
exit and before the all-done one. Tests `threads_that_predate_the_wait`,
`threads_that_do_not_wait_on_the_session`, `a_blocked_merge_with_nothing_running`
and `state_files_from_before_the_start_exit`. The threads are read after the
comment surfaces, so a reply landing between the two reads is not yet seen and
stays the comment exit's; read first, they would let the baseline mark it seen
unreported.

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
head, a count of polls, an exit name. A model that holds a `clock` runs the
script with that as its wall time: only a state read moves it, so how long a
suspicion has stood is written in the fixture, and the script is unchanged.
Faults live in the model's `faults` map:
`fail_reads` (a list; each entry fails `count` calls with its `status` and an
optional `message`, once `after` state reads have been answered), `stall`
(a call that passes the host and argument checks, `other_default_host` and
`unauthenticated` sleeps first), `unauthenticated`, `no_user`,
`other_default_host` (the client's configuration knows another host only, so a
call with no `GH_HOST` goes there and fails). Outside the faults, a `GH_HOST` other than
github.com fails every call, and a forced colour (`CLICOLOR_FORCE`, or
`GH_FORCE_TTY` with `NO_COLOR` unset) colours the JSON.

## The suite derives its own population

The suite compares `watch-pr.py --print-exit-vocab` with its own expected list
and with the exits its assertions cover, so an exit added without a fixture
fails the suite. Every fixture runs the script with a home, a state folder and
a git configuration of its own (colour forced, and a `url.insteadOf` rule that
rewrites a GitHub address to its SSH form, which `git remote get-url` applies),
with a stand-in `ssh` on its `PATH`, since the real one finds the user's
configuration whatever `HOME` says, and with no forge credential in its
environment.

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

The client's environment is the script's own: `CLICOLOR_FORCE` and
`GH_FORCE_TTY`, which colour `gh`'s JSON, are not passed on, and `GH_HOST` is
set to `github.com`, since a client with none takes the host its configuration
holds. A `GH_HOST` naming another host is refused (`UNSUPPORTED-FORGE`, before
any read) where the request is a number with `--repo`, the one form that says
no forge of its own; a URL and a number read through `origin` name github.com
and are watched. Test `the_callers_colour_and_host_do_not_reach_gh`.

## An origin under an ssh alias

A machine with two accounts often gives one of them a host name of its own in
the ssh configuration, so `origin` reads `some-name:owner/repo`. For an ssh
address that does not name github.com, `ssh -G` is asked what the name stands
for, with the user, the port and a command as git would send them, since a
`Match` block may choose the host by any of them; it prints the settings and
opens no connection. `gh` resolves such a name too, but `gh repo view` then
calls the API and picks among the remotes by rules of its own. Only
`github.com` and `ssh.github.com` (GitHub's name for port 443) are accepted. A
missing `ssh`, one that answers nothing and one that does not answer in five
seconds all read as another forge. The name comes from the repository's
configuration and ssh's may put it into a command line (`Match exec` with
`%h`), so only letters, digits, dot, dash and underscore are passed, never
opening with a dash. An `https://` address is read literally: ssh's
configuration says nothing about it. Tests `an_ssh_alias_origin`,
`an_ssh_name_for_another_host`, `what_ssh_is_not_asked` and
`an_ssh_that_cannot_answer`.

## State and restarts

The state file is
`$XDG_STATE_HOME/delivery-skills/watch-pr/OWNER__NAME__N.json` (under
`~/.local/state` where that is unset). It is rewritten after every poll that
read the forge, so a killed watch loses nothing that landed before its restart.
A restart on the saved head resumes; on another head it is a new round, in
which the ids already seen stay seen and the head, the queue flag, the arming
and the failed checks start over; an unsettled removal does not. A comment that
landed while the session worked and that its push already handled is reported
once more on that restart: dropping an unseen comment is the worse error, so
the script never baselines the ids on a new head. The state is written after
the exit is printed, so a report that could not be written (a closed pipe) is
repeated by the restart rather than lost.
An unsettled removal stays in the state across every exit and every unread poll.
No other exit is held back for it, and no poll or sleep is added, so a run that
ends on an event or on the time bound with it pending prints a `NOTE` above its
last line: run the same watch again without `--reset`, which settles it once the
request has been out for 30 seconds. A run that ends `UNREADABLE` prints no
`NOTE`; the saved start still holds. The key may be absent or null. Tests
`a_suspected_removal_outlives_its_run`, `a_suspected_removal_outlives_a_push`,
`an_unreadable_poll_keeps_a_suspected_removal` and
`state_files_from_before_the_suspicion`.
The state file's name and its repository check ignore letter case, as GitHub
does. Two watches on one request race on one state file; the script does not
lock it.

## Not covered

- **A forge that shows a merge more than 30 seconds late.** The request then
  reads open and out of the queue long enough to be reported as removed. The
  forge's delay is not measured against a live queue.
- **A return to the queue no poll saw.** A request removed and queued again
  between two polls is not reported; one already suspected that is queued again
  and leaves once more, unseen, is judged by the first departure's age.
- **A clock stepped forward between two close polls** ages a suspicion that is
  not that old.
- **The reply script under another host.** It borrows this script's resolver,
  not the refusal above: a number with `--repo` is answered on github.com
  whatever `GH_HOST` says.
- **A host held only in the client's configuration.** With `GH_HOST` unset
  and `gh` set up for another host alone, a number with `--repo` is read from
  github.com with no refusal. Where the request lives on that other host, the
  watch reports on whatever github.com holds under the same repository name and
  number. Telling the two apart needs the client's configuration, which the
  script does not read.
- **Another forge.** Only GitHub is read: `UNSUPPORTED-FORGE` for an origin
  elsewhere. Azure DevOps has no merge queue and reports checks through policy
  evaluations, and GitLab through pipelines; neither shares a read with the
  GitHub one, so a second forge is a second reader, not a flag.
- **Edits and resolutions.** A reviewer editing an earlier comment, or
  resolving a thread, moves no id and is not news; threads are read on a run's
  first poll only.
- **A draft as a thread's last comment.** The session's own unsubmitted draft
  reply is its last comment to the thread listing, so the thread reads as
  answered though the reviewer has seen nothing; and a submitted draft keeps
  the place it was begun at (the state command's note).
- **A merge state not yet computed.** Just after a push GitHub may answer
  `UNKNOWN`, which never reports; the next run's first poll reads it again. Not
  seen live.
- **A request with no checks at all.** A blocked merge is reported only with a
  check finished, so a repository with no checks never gets it.
- **A rollup still filling.** A quick check that registers before the slow
  workflows of a new head reads as every check finished, so a BLOCKED merge
  is reported early, once for that head.
- **A thread listing that fails for good.** It fails the first poll like any
  read, so after the failed polls the watch ends `UNREADABLE` and no other exit
  can fire; a read that fails and recovers is retried with the poll.
- **Other states that wait on the session.** Only threads and BLOCKED are read
  at the start: a review body asking for changes, a request comment, and a
  merge state of `DIRTY`, `BEHIND` or `UNSTABLE` with every check done end no
  wait. The state command shows the merge state; it reads neither review
  bodies nor request comments, which stay the inventory's reads.
- **A thread reopened with no new comment.** It is read like
  any unresolved thread, at the next run's first poll and never during a run:
  reported once if its last comment is another author's and that (thread,
  last comment) pair was never reported at a start, which is so whenever the
  thread was resolved, or ended on an earlier comment, at every start before;
  silent if the pair was already reported or the session's own comment is
  last.
- **A CI run superseded by a newer one.** A runner that cancels the earlier
  run of a branch is read at push time, a different moment.

## The state command

`pr-state.py REQUEST [--repo OWNER/NAME]` prints the request's whole state as
one JSON object: the repository and number, the signed-in login (`viewer`), `state`,
`head`, `in_merge_queue`, `merge_state` (GitHub's mergeStateStatus), the
head's `checks` by name under `pending`, `failed` and `done`, and every
review thread with its resolution, place, comment count and last comment's id
and author. The last comment's id is what `reply-thread.py --seen` takes. It is
a front over this script: it loads `watch-pr.py` beside it and reads through its
`resolve_on_github`, `request_snapshot` and `state_object`, so the request
forms, the host refusal, the retries, the client environment and the object's
shape are this script's, and a change to any of them is a change to both. Its
tests are in this suite (`the_state_command*`), and `mutate.py` copies it
beside each mutant, so the reader's mutations are killed through it. Its own
few lines, the arguments and the exit status, have no mutation of their own.

The thread listing is one GraphQL connection paged by cursor, 100 threads a
page, and each thread asks for `comments(last: 1)` with `totalCount`, so a long
thread costs no second read. The reply script's notes record a draft reply
that kept the time it was begun at once submitted, which is why that script
sorts by `publishedAt`; this one takes the connection's own last comment, so
where the connection orders by creation the "last" comment is the last begun,
not always the last published. A draft is visible only to its own
author, the viewer, so the difference shows only on the viewer's own threads.

## Portability

The script runs on Python 3.9, macOS's stock interpreter: no `match`, no
runtime `X | Y` unions. Windows is out of scope: the `gh` shim is a shell
script, which the script's `subprocess` call cannot start there.

# Maintaining reply-thread.py

    python3 test_reply_thread.py [TEST ...]       # a fixture per pass and per refusal
    python3 mutate_reply_thread.py [MUTATION ...] # breaks each check in turn, confirms its assertion fails
    /usr/bin/python3 test_reply_thread.py         # the same suite on macOS's stock 3.9

Run them from this directory or by path; each finds its siblings itself.

## What the script is for

A session reads the review threads at its inventory and replies much later.
Whoever can act on a thread may answer or resolve it in between, and the late
reply then duplicates theirs or contradicts it. The script is handed what the
session last read, lists the thread at the moment of the send and posts nothing
where that is no longer the thread. GitHub only.

**Any later comment refuses, whoever wrote it.** A session posts under its
user's login, so the user's own answer and the session's carry one author, and
a filter on "someone else" would pass exactly the case the script exists for.
That also covers a rerun: once a reply has landed, the same `--seen` refuses.

**"Later" is by publication, not by place.** A draft in a pending review keeps
the time it was begun at after it is submitted, days later in a live case, so
comments are ordered by `publishedAt` and `--seen` names the one published last
among those read. A draft still unsubmitted can only be the signed-in
account's, and refuses on its own (`DRAFT-ON-THREAD`): it is that account's
answer in progress.

**Resolved state is compared, not dated.** The forge gives who resolved a
thread and not when, so the caller says what it saw (`--saw-resolved`) and
either direction of change refuses.

## What a caller can trust

- **The client's environment.** `CLICOLOR_FORCE` and `GH_FORCE_TTY` colour
  `gh`'s header lines, which the borrowed transport would read as a refused
  credential, and a client with no `GH_HOST` takes the host its own
  configuration holds. The rule is `../review-pr/post-review.py`'s
  `CHILD_ENV`: both variables dropped, `GH_HOST` set to `github.com`.
- **A cut-off run.** Output is line-buffered and the script says it is sending
  before it sends, so a run killed mid-way leaves that line behind. No status
  after it means the reply may be posted, or may still be on its way: a rerun
  at once can list the thread before the send lands and post a second copy.
  List the thread after a pause and rerun only if the reply is still absent;
  the line itself says so, as `UNCERTAIN` does.
- **A reader that has gone.** With the output piped into something that stops
  reading once the script has said it is sending, the send is still read back;
  the exit is non-zero, since nobody saw how it ended. A reader that is only
  slow has not gone: stdout is made blocking first, or a full non-blocking pipe
  raises as a closed one does. With stdout closed from the start, or its reader
  gone before that line, nothing is sent.
- **"Nothing was posted"** is in the status line of a listing that fails before
  the send, because `UNVERIFIED` also names a reply posted and not read back.
- **An ssh configuration git is given and the resolver is not.**
  `core.sshCommand` and `GIT_SSH_COMMAND` are not read: an alias only they know
  is refused, and where they send a name elsewhere the plain `ssh -G` still
  decides. The alias path has no Windows run.
- **An origin the resolver cannot read** keeps the status `UNSUPPORTED-FORGE`,
  but neither script's message calls it another forge: each names `--repo` and
  the URL first, so the caller does not reply by hand without the check.
- **`POSTED-CROSSED`** also covers a thread that could not be listed again:
  a caller that branches on the status word must not resolve on it.
- **Text from the forge** is quoted line by line, or folded to one line where
  it sits in a line of the script's own (a path, a login, the status message),
  with control characters turned into spaces (a quoted line keeps its tabs).
  A path keeps its spacing. The `gh` client's
  own error text is folded too, behind words of the script's own.

## What it borrows

The forge call with its status line, the retried read, the classification of a
create's answer and the payload file are `../review-pr/post-review.py`'s
(`Transport`, `read`, `classify_create`, `parse_reply`, `forge_message`,
`write_payload`, `dig`, `Stop`, and `READ_RETRY_PAUSE`, which the script sets
from its hidden `--retry-pause`); the request argument is read by
`watch-pr.py`'s `resolve_request`, with that script's `Stop`, and a login or a
time is folded by its `one_line`. Neither is copied, so renaming one of those
or changing its contract breaks this script, and its suite is what says so: it
runs with the change, whichever of the three files was touched. The exception
is `READ_RETRY_PAUSE`: renamed, the script's setting lands on nothing and a
retried read pauses the posting script's own two seconds, which the suite does
not notice. The posting
script's `mutate.py` rewrites `post-review.py` in place, so this suite and its
sweep never run beside it. `post-review.py` has no reply or resolve of its own;
resolving stays the platform reference's command, after this script's
read-back.

## The stand-in interprets; it never echoes

`fake_reply_gh.py` is installed first on `PATH` as a `gh` shim and serves the
three forms the script calls: the thread listing and a thread's later comments
through GraphQL, the reply's create, and a comment read by id. It pages by
`page_size`, refuses a query that lacks a name on its own list of the fields
the script reads (a match on the text, and not every field: the listing's
`path` and `line`, for one, are not on it), and logs the method, path and
payload of each call that passes its host and argument checks, served or not,
so "nothing was posted" is asserted from the calls and never from the printed
status. Its faults are listed in its
docstring. It cannot check the real schema or what the real forge does to a
posted body: the query is run once against a public request after a change
(`--dry-run`, which posts nothing), and no suite posts to a real request.

## Changing a check means mutating it

`mutate_reply_thread.py` runs the unmutated copy first, requires each
mutation's text to appear once, and counts a mutation as killed only when the
assertion it names fails. It copies the script and its two neighbours into a
scratch tree of the same shape with a scratch home, so the real files are never
written.

## Not covered

- **A resolve after the reply.** The script does not resolve; a reply that
  lands between its read-back and the resolve is not seen.
- **The caller's stdout flag.** The script leaves its stdout blocking and does
  not put it back; a caller that shares that descriptor and relied on it not
  blocking would see the change. No such caller is known, and a restore would
  not cover a killed run.
- **An edited comment.** An earlier comment rewritten in place moves no id and
  does not refuse.
- **Request-level comments and review bodies.** They are not threads.
- **The window of the send itself.** A comment landing between the last listing
  and the forge storing the reply cannot be refused, only reported
  (`POSTED-CROSSED`).
- **Another forge.** Azure DevOps and GitLab replies stay by hand.
- **A rate limit** answered with 403 reads as `AUTH-REFUSED` on a read, the
  borrowed transport's classification, and the hint says it may be one; on the
  reply's create it reads as `REJECTED`, with no such hint. Nothing about
  whether a reply was posted depends on it.
- **A thread whose first comment was deleted**, should the forge keep the
  later replies pointing at it, would read back as `READBACK-DIFFERS` with the
  reply posted. No such thread has been seen.
- **A token whose login the listing spells otherwise** (an app's `[bot]`
  suffix) never matches a lost answer, which then ends `UNCERTAIN`.
- **A comment published in the same second** as the one `--seen` names, and
  listed before it, counts as read. Treating a tie as newer would make two
  tied comments each refuse the other, so no `--seen` would ever pass.

The script runs on Python 3.9: no `match`, no runtime `X | Y` unions. Windows
is out of scope for the reason the watch script's is.
