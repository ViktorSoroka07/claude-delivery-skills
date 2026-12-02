# Maintaining write-pr-body.py

    python3 test_write_pr_body.py [TEST ...]    # a fixture per guarantee, against the forge stand-in
    python3 mutate_write_pr_body.py [NAME ...]  # breaks each check in turn, confirms its assertion fails
    /usr/bin/python3 test_write_pr_body.py      # the same suite on macOS's stock 3.9

Run them from this directory or by path; each finds its siblings itself. The
script runs on Python 3.9: no `match`, no runtime `X | Y` unions. Windows is out
of scope: the stand-in's `gh` shim is a shell script the script's `subprocess`
call cannot start there.

## What the script guarantees, and the fixture that holds each

- **Nothing another party added is erased silently.** The live body is fetched
  at the moment of the write and cut into blocks (blank-line separated, a
  fenced block kept whole). A live block the file does not carry, and that the
  script's own last write did not put there, stops the write with the text
  printed (`FOREIGN-TEXT`) unless the caller names it with `--drop` (each
  dropped block is listed before the status). "Carries" is block equality, or,
  for a block longer than forty characters, containment in the file as whole
  lines: a short block such as `Done` would be found inside any long line and
  hide a bot's line, and a line that is only the start of a file line is a
  different line. Blocks are counted: each file block and each owned copy
  covers one live block, so a duplicate of forty characters or fewer is not
  carried by one copy (a longer one is: see "What it does not cover"). The record
  keeps two things per request: the body last stored, and the blocks the
  script *authored*, counted (those not in the live body before the write,
  plus those it already owned). Text a write merely carried over, or merged
  into a block of its own, stays someone else's on every later write. The
  record is kept also when the read-back found the stored body wrong, or the
  client exited non-zero after storing, since the body is live either way. A
  write left unconfirmed that way takes as authored only what the file
  accounts for: its own blocks, and an upload standing where it holds a local
  reference, none of them where more uploads fit than the file has such
  blocks. An upload no record holds is carried by its own address alone: a
  local reference in the file, even under the same alt text, says nothing
  about whose image it would replace. Just before sending, the
  live body is read again and a change since the checks stops the write
  (`LIVE-MOVED`); the window that remains is the gap between that read and the
  forge's own update, which no precondition closes. Fixtures: `bot_section`,
  `what_counts_as_carried`, `own_text_may_go`, `own_text_through_two_writes`,
  `carried_text_stays_protected`, `live_body_moves`, `records_are_per_request`,
  `unrecorded_uploads`, `write_that_landed_and_failed`,
  `uploads_after_a_failed_readback`, `record_request_number`.
- **A stale file is refused.** A file identical to what the script last wrote
  and to the live body, with a change claimed, is `STALE-FILE`; a changed
  file that lacks the claimed phrase is `PHRASE-NOT-IN-FILE`; a phrase the
  live body already carries proves nothing and is `PHRASE-NOT-NEW`.
  Fixtures: `stale_file`, `phrase_must_discriminate`.
- **The write is read back.** The stored body is compared with what was sent,
  then searched for each new phrase and for the absence of each removed one.
  The comparison forgives what the forge itself changes: blank lines at either
  end, spaces at the end of a line, line endings, and an attached image's
  local reference rewritten to its upload address (a Markdown image
  reference and an `<img src>` tag alike).
  Only a local path or a forge upload address is forgiven; any other image
  address, a bot's badge among them, is text. An attachment that the forge
  left as a local reference is a failed read-back, the reference matched to
  `--attach` as the client matches it: `--attach` paths read from the working
  directory, a body reference beside the body file first and then from the
  working directory, percent-encoding read or not. Fixtures: `readback`,
  `removed_phrase_survives_the_comparison`, `images_of_other_hosts_are_text`,
  `image_addresses`, `duplicates_and_uploads`, `attachment_spellings`.

## The stand-in interprets; it never echoes

`fake_gh.py` is installed first on `PATH` as a `gh` shim and serves the two
forms the script calls (`gh api repos/O/R/pulls/N`, `gh pr edit N --repo R
--body-file F [--attach F#ALT]`) from a model in `$FAKE_GH_DIR/model.json`.
Faults are chosen per fixture in the model's `faults` map (the stand-in's
docstring lists them): a read or a write that fails, reads that fail from the
Nth on, text appended to the body before the Nth read (what `live_body_moves`
rests on), an answer with no body, a write the forge reports done and does not
store, a write that stores and then exits non-zero, a stored body altered, a
trailing newline, an upload rewrite, an image swapped for an old upload. Every
call is logged to `calls.jsonl` with the arguments and two environment values,
so a refusal is asserted by "no write reached the stand-in", never by the
printed status alone. Every expected value in a fixture is a literal.

## The suite derives its own population

The suite compares `--print-status-vocab` with its own expected list and with
the statuses its fixtures produced, so a status added without a fixture fails.
Every fixture runs with a scratch `HOME`, `XDG_STATE_HOME`, `TMPDIR` and state
folder (`PR_BODY_WRITE_STATE`), and a `PATH` of the stand-in plus the system's.

## Changing a check means mutating it

`mutate_write_pr_body.py` applies one named mutation at a time to a **copy** of
the script in a scratch folder (the suite reads it through
`WRITE_PR_BODY_SCRIPT`), so nothing is edited in place and a stopped sweep
leaves nothing to restore. It runs the unmutated copy's whole suite first,
learns which test holds each labelled assertion, runs only that test per
mutation, and counts a mutation killed only when its named assertion fails.
Each verdict prints as it is reached. Assertion labels are the mutations'
targets, matched exactly: renaming a label means editing its mutation.

One thing the sweep leaves on purpose: an unchanged-title mutation of
`image_blind` (the read-back's own blinding) has no stand-in fault to exercise
it.

## What it does not cover

- A bot's copy of a block the script wrote is one of two copies: a write
  whose file keeps the block once keeps it once, and the second copy goes
  without a refusal; a write that drops the block is refused.
- A block longer than forty characters that the live body holds twice is
  carried by one copy in the file, since containment is not counted: a write
  that keeps it once erases the second copy without a refusal.
- A file with an unclosed code fence cuts blocks differently from the live
  body, and a fenced block carried through it can be recorded as authored in
  pieces. An unclosed fence in the live body merges what follows it into one
  block; the same reading is applied to both sides, so the result is a
  refusal that prints more than it must, never a lost block.
- A change to an uploaded image alone cannot be claimed: uploads are opaque
  ids, a file whose text is unchanged is `STALE-FILE`, and the read-back sees
  an image only by its alt text and its place. An image-only edit is made by
  hand.
- An upload no record holds stops the next write over it: a first write, a
  lost record, a write whose read-back could not be made (`READ-FAILED` saves
  none). The upload's address goes into the file, or `--drop` names it.
- The client rewrites Markdown image and link references only (read from the
  source of `gh` 2.106.0), not an `<img src>` tag, which the stand-in does
  rewrite: with the real client such a tag stays local and the read-back
  stops. A link to an attached file, a video, and an image reference with an
  empty alt text are untried against the real client; each can end in a
  `READBACK-DIFFERS` the write did not earn.
- The dropped-block listing shows the first seventy characters of each
  block's first line, and its count of lines where it has more than one, not
  its content; a refusal prints the content in full.
- A `--repo` naming a host, as an Azure DevOps or GitHub Enterprise address
  does, is refused (`UNSUPPORTED-FORGE`); `GH_HOST` is not read, so with it set
  an `OWNER/REPO` goes to whichever host `gh` targets.

## What a live run covers

`--dry-run` runs every check against the real forge's live body and writes
nothing; it is the read-only live check. The write path is exercised only
against the stand-in: no run has written to a real request.
