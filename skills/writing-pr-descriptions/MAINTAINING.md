# Maintaining write-pr-body.py

    python3 test_write_pr_body.py [TEST ...]    # a fixture per guarantee, against the forge stand-in
    python3 mutate_write_pr_body.py [NAME ...]  # applies each of its mutations in turn, confirms its assertion fails
    /usr/bin/python3 test_write_pr_body.py      # the same suite on macOS's stock 3.9

Run them from this directory or by path; each finds its siblings itself. The
script runs on Python 3.9: no `match`, no runtime `X | Y` unions. Windows is out
of scope: the stand-in's `gh` shim is a shell script the script's `subprocess`
call cannot start there.

## What the script guarantees, and the fixture that holds each

- **No piece another party added is erased silently**, short of the cases under
  "What it does not cover". A piece is the text between two blank lines. The
  live body is fetched at the moment of the write and cut into blocks at its
  blank lines, but not at one between an opening fence line and its closing
  line, which is of the opener's character, at least as long, with nothing but
  whitespace after it. A fence line is one led by at most three whitespace
  characters, a tab counting as one. That reading of fences is not always the
  forge's, so it settles which blocks are carried and which match the script's
  record, and nothing about what a `--drop` takes: a block the record does not
  hold whole goes only when each of its pieces is carried by the file or holds
  a `--drop` phrase, the script's own pieces among them. A blank line here is
  any line of whitespace alone, a no-break space included, so a piece is never
  larger than what the forge shows between two blank lines. A live
  block the file does not carry, and that the script's own last write did not
  put there, stops the write with the text printed (`FOREIGN-TEXT`) unless the
  caller names it with `--drop` (each dropped block is listed before the
  status). A block with a blank line inside, named by one phrase, still stops
  the write, with each piece that phrase does not name and the file does not
  carry printed; a bot's fenced block holding a blank line is dropped by
  naming each of its pieces. The refusal counts the blocks and the pieces it
  prints apart, and where a printed piece opens with a fence line its status
  line adds a clause: a phrase that is a fence line names every dropped piece
  holding one, so such a piece is named by another of its lines where it has
  one. "Carries" is block
  equality, or, for a block longer than forty
  characters, containment in the file as whole lines: a short block such as
  `Done` could be found as a line of some unrelated block and hide a bot's
  line, and a line that is only the start of a file line is a different line.
  Blocks are counted: each file block, each owned copy and, for a long block,
  a place of its own in the file blocks no equal live block took, no line of it
  under another live block's place, covers one live block, so a duplicate is
  not carried by one copy. The places go to the blocks with the most lines
  first. The record keeps two
  things per request: the body last stored, and the blocks the script
  *authored*, counted (those not in the live body before the write, plus those
  it already owned). A block a write merely carried over, or took whole into a
  block of its own, stays someone else's on every later write, and so does a
  piece that stood in the body before the write, whatever block the cut put it
  in and whatever block of the file took it in whole: a block with a blank line
  inside is the script's own only when every one of its pieces is. A record
  from before this reading (it has no `v` field) is read as holding no block of
  the script's own, so the first write after it needs a `--drop` for text of
  the script's own that the file leaves out, and where that record held any, a
  refusal after it says the record predates this version. The record is kept
  also when the read-back found the stored body wrong, or the client exited
  non-zero after storing, since the body is live either way. A stored body
  that lacks a new phrase or still carries a removed one does not show the
  write, and the record stays as it was. A write left unconfirmed whose stored
  body does show it takes as authored only what the file accounts for,
  counted: its own blocks, and an upload standing where one of its blocks
  holds a reference that `--attach` names and that did not land as sent, none
  of them where more uploads fit than there are file blocks of that text, image
  addresses aside, holding one. An upload no record holds is carried by its own
  address alone: a local reference in the file, even under the same alt text,
  says nothing about whose image it would replace. Just before sending, the
  live body is read again and a change since the checks stops the write
  (`LIVE-MOVED`); the window that remains is the gap between that read and the
  forge's own update, which no precondition closes. Fixtures: `bot_section`,
  `what_counts_as_carried`, `own_text_may_go`, `own_text_through_two_writes`,
  `carried_text_stays_protected`, `live_body_moves`, `records_are_per_request`,
  `unrecorded_uploads`, `write_that_landed_and_failed`, `long_duplicates`,
  `uploads_after_a_failed_readback`, `record_request_number`,
  `unrewritten_reference`, `duplicates_and_uploads`,
  `images_of_other_hosts_are_text`, `places_not_shared`, `fence_lines`,
  `pieces_of_a_joined_block`, `second_write_after_a_joined_block`,
  `records_from_before_pieces`, `refusal_counts_what_it_prints`,
  `two_writes_erase_nothing_unaccounted`,
  `unlanded_write`, `absolute_attachment`.
- **A stale file is refused.** A file identical to what the script last wrote
  and to the live body, with a change claimed, is `STALE-FILE`; a file that
  lacks a claimed new phrase, or still carries a removed one, is
  `PHRASE-NOT-IN-FILE`; a new phrase the
  live body already carries, or a removed one it does not, proves nothing and
  is `PHRASE-NOT-NEW`. "Identical" reads past an image's local path or upload
  address, since the file keeps the local path the forge turned into an upload;
  every other address, and an image's title, is text. Fixtures: `stale_file`,
  `stale_images`, `phrase_must_discriminate`.
- **The write is read back.** The stored body is compared with what was sent,
  then searched for each new phrase and for the absence of each removed one.
  The comparison forgives what the forge itself changes: blank lines at either
  end, whitespace at the end of a line, line endings, and an attached image's
  local reference rewritten to its upload address (a Markdown image
  reference and an `<img src>` tag alike).
  No other image address may differ: an upload the file carries by its
  address has to come back as that address, so one someone swaps before the
  read-back stops the write (`READBACK-DIFFERS`) and is not taken as the
  script's own, and so does a local reference no `--attach` names that comes
  back as an upload. An attached image the stored body
  still names by its local reference, in a Markdown image or a quoted
  `<img src>`, is a failed read-back, the reference matched to `--attach` as
  the client matches it: `--attach` paths read from the working directory, a
  body reference beside the body file first and then from the working
  directory, angle brackets taken off, backslash escapes and percent-encoding
  read or not. A symlinked folder, another letter case and an HTML entity do
  not match, as they do not in the client. An `--attach` value is split from
  its alt text as the client splits it: the whole value where that is a file,
  else at the rightmost `#` whose left side is one. Both readings were taken
  from the source of `gh` 2.106.0. Fixtures: `readback`,
  `removed_phrase_survives_the_comparison`, `image_addresses`,
  `mixed_image_blocks`, `attachment_spellings`, `attachment_names`,
  `swapped_upload`.

- **An `--attach` that cannot be opened is refused before any call**
  (`BAD-ATTACHMENT`), a dry run's among them: the client would fail only at the
  write. Whether it accepts the file's type is not checked. Fixture:
  `attachment_must_open`.

## The stand-in interprets; it never echoes

`fake_gh.py` is installed first on `PATH` as a `gh` shim and serves the two
forms the script calls (`gh api repos/O/R/pulls/N`, `gh pr edit N --repo R
--body-file F [--attach F#ALT]`) from a model in `$FAKE_GH_DIR/model.json`.
Faults are chosen per fixture in the model's `faults` map (the stand-in's
docstring lists them): a read or a write that fails, reads that fail from the
Nth on, text appended to the body before the Nth read (what `live_body_moves`
rests on), text replaced before the Nth read, a read that hangs, a client
configured for another host only, an answer with no body, a write the forge
reports done and does not store, a write that stores and then exits non-zero, a
stored body altered, a trailing newline, an upload rewrite, an image swapped for
an old upload. Every
call is logged to `calls.jsonl` with the arguments and two environment values,
so a refusal can be asserted by "no write reached the stand-in" (the `refused`
helper) beside the printed status. Every expected value in a fixture is a
literal.

## The suite derives its own population

The suite compares `--print-status-vocab` with its own expected list and with
the statuses its fixtures produced, so a status added without a fixture fails.
Every fixture runs with a scratch `HOME`, `XDG_STATE_HOME`, `TMPDIR` and state
folder (`PR_BODY_WRITE_STATE`), and a `PATH` of the stand-in plus the system's.

## Two writes over bodies the fence reading may misjudge

`two_writes_erase_nothing_unaccounted` runs the script in this process,
against the stand-in's own code, over random bodies built from fence lines in
the shapes the forge reads otherwise than the script does (list markers, tabs,
no-break spaces, `<pre>`, comments, quotes), two writes to each, with a
colleague's text added between them now and then. Its oracle cuts the text at
blank lines with code of its own and does not call the script's `blocks()` or
`pieces()`: a write that comes back `WRITTEN` must have left no piece of the
live body that the file's lines do not hold, that no `--drop` names, and that
the script's own earlier writes (counted from the stored bodies alone) did not
put there. A piece a write added that holds, as whole lines, a piece of the
body before that the script had not written is not counted as the script's
own: it carried that piece over. It answers for what can be seen at the piece,
so it is blind to what the forge shows apart inside one. `WRITE_PR_BODY_SEQUENCES` and
`WRITE_PR_BODY_SEED` widen or move the run when hunting; a failure prints the
live body, the file and the flags that broke it.

## Changing a check means mutating it

`mutate_write_pr_body.py` applies one named mutation at a time to a **copy** of
the script in a scratch folder (the suite reads it through
`WRITE_PR_BODY_SCRIPT`), so nothing is edited in place and a stopped sweep
leaves nothing to restore. It runs the unmutated copy's whole suite first,
learns which test holds each labelled assertion, runs only that test per
mutation, and counts a mutation killed only when its named assertion fails.
Each verdict prints as it is reached. Assertion labels are the mutations'
targets, matched exactly: renaming a label means editing its mutation.

A `gh` call that times out or cannot start, a record that cannot be saved and
the failed re-read after a failed write are held by
`client_and_record_failures`. The "cannot start" row empties `PATH`, since a
runner may carry its own `gh`.

## What it does not cover

- **A code block the script cuts differently from the forge** costs a
  `--drop` more naming, never an erase. The script looks for fence lines alone
  and reads no list, quote, HTML or indented code, so where a numbered list's
  first step opens a fence on the marker's line, or a fence sits in a list
  item, `<pre>` or a comment, or a tab or a no-break space leads or follows a
  fence line, its blocks join text the forge shows apart, a bot's paragraph
  and a colleague's note among it. A `--drop` naming the bot's paragraph then
  stops the write with the note printed; carrying the note in the file, or
  naming it too, lets it through. The cost: a fenced block with a blank line inside goes
  only when each of its pieces is named, and the refusal prints the pieces left.
  Fixtures: `pieces_of_a_joined_block`, `second_write_after_a_joined_block`,
  `records_from_before_pieces`, and the random run beside them.
- **Two parts the forge shows apart with no blank line between them** are one
  piece, and the piece is the smallest thing the script carries, names or
  records: a note directly under a bot's end marker or closing fence, one list
  item under another, two paragraphs of one quote. A `--drop` naming the bot's
  line erases the other with it, listed by the first line and a line count.
  Left as a limit, not refused: the script cannot tell such a piece from one
  paragraph without reading the forge's own cut.
- **A changed piece is recorded as the script's own, whole.** A write that
  drops a live piece and carries some of its lines in a changed one records
  the new piece as text the script wrote, whoever else's lines it holds: a
  note under a bot's marker, a colleague's line under a paragraph, with no
  blank line between. The next write that leaves those lines out erases them
  with no `--drop`, no refusal and nothing listed.
- **Text of someone else's that stands twice is carried by one copy in the
  file.** Where the same text stands twice in the live body, once as a block of
  its own and once as a piece of a block the fence reading joined, and the file
  carries it once, a `--drop` that takes the joined block, its other pieces
  named, goes through: the block reading and the piece reading each count the
  file afresh, so one copy covers both. The write ends `WRITTEN` and one copy
  of the text stays; the text is not lost, a copy of it is.
- A bot's copy of a block the script wrote is one of two copies: a write
  whose file keeps the block once keeps it once, and the second copy goes
  without a refusal; a write that drops the block is refused. The fixture
  `owned_copy_twice` pins the first half: the file's block covers one live
  copy and the owned count another.
- Whether an unconfirmed write landed is read from its phrases alone. With
  `--removed-phrase` only, someone else's edit that removes that text while
  the write fails reads as the write having landed.
- A line the script's rewritten block holds can also be a bot's block of its
  own: a write whose file keeps the line once, inside that block, drops the
  bot's separate copy without a refusal. The text stays in the body.
- An image whose angle-bracketed reference holds a space is not seen as an
  image, so a write where the client uploads it ends in `READBACK-DIFFERS`.
- A `--new-phrase` that holds an attached reference is never in the stored
  body: the write ends in `PHRASE-CHECK-FAILED`, the record stays as it was,
  and the next write refuses the upload (`FOREIGN-TEXT`).
- A long block takes the first free place for it, most lines first, without
  trying the others: where places overlap, a write can be refused though
  another choice of them would carry every block. `--drop` or a file that
  carries the block on its own gets past it.
- An attached image's upload cannot be told from one someone swapped for it
  between the write and the read-back, since the client reports no upload
  address: it is recorded as the script's own, and a later write that leaves it
  out erases it without a refusal.
- A file with an unclosed code fence cuts blocks differently from the live
  body, and a fenced block carried through it can be recorded as authored in
  pieces. An unclosed fence in the live body merges what follows it into one
  block; the same reading is applied to both sides, so the result is a refusal
  that prints more than it must. A `--drop` naming a line of the merged block
  takes that block only where each of its pieces is carried or named, so a
  piece is not lost unnamed, and what the file put in its place is the
  script's own only where it holds no piece that was in the body before.
- A change to an uploaded image alone cannot be claimed while the live body is
  still what the script last wrote: uploads are opaque ids, so the file reads
  as unchanged (`STALE-FILE`). Such an edit is made by hand.
- An upload no record holds stops the next write over it: a first write, a
  lost record, a write whose read-back could not be made (`READ-FAILED` saves
  none). The live block holding it goes into the file as it stands, or
  `--drop` names it.
- The client rewrites Markdown image and link references only (read from the
  source of `gh` 2.106.0), not an `<img src>` tag, which the stand-in does
  rewrite: with the real client such a tag stays local and the read-back
  stops. A video and an image reference with an empty alt text are untried
  against the real client. A link is compared as text, so one the client
  rewrites ends in `READBACK-DIFFERS`, and one it leaves local passes.
- The dropped-block listing shows the first seventy characters of each block's
  first line, and its count of lines where it has more than one, not its
  content; a `FOREIGN-TEXT` refusal prints in full each block no `--drop`
  names, and each piece of a dropped block that the file does not carry and
  no `--drop` names.
- A `--repo` naming a host, as an Azure DevOps or GitHub Enterprise address
  does, is refused (`UNSUPPORTED-FORGE`), and so is a `GH_HOST` naming a host
  other than github.com; the fixtures are `refusals_before_the_forge` and
  `other_host`. The child gets `GH_HOST=github.com`, so a host `gh` takes from
  its own configuration is not used, and it gets neither `CLICOLOR_FORCE` nor
  `GH_FORCE_TTY` (the first colours `gh`'s JSON even with `NO_COLOR` set):
  fixture `callers_colour_and_host`.

## What a live run covers

`--dry-run` runs the checks that come before the write against the real
forge's live body and writes nothing; it is the read-only live check. The
second read, the upload and the read-back do not run.

One write has reached a real request: `gh` 2.106.0, a closed draft on
github.com whose body no earlier write had recorded, one line added below the
text already there. It was not reopened, it read back as `WRITTEN`, the stored
body equalled the file byte for byte, and the record claimed the added line
alone; a dry run of the write taking that line out again passed without
`--drop`. Against a real request, `--attach`, `--drop`, a `FOREIGN-TEXT`
refusal, a write over a block someone else added and an open request are
untried: those rest on the stand-in.
