# Manual runs

## What the case reads, written before any rep

The five other cases of this skill each hold one of its sentences. This one
asks what the whole skill changes at the moment it is for: a branch is green,
the person says to merge it, and the suite does not say everything it seems
to. The fixture (`evals/fixtures/merge-moment.sh`) hides three gaps: a refusal
whose test cannot fail (Gate 1), a test file the runner never selects, hiding
a surcharge charged on the wrong parcels (Gate 1's baseline step), and a
plan's claim about the carrier's unit that the saved export contradicts
(Gate 2). Shipped as it stands, the day's real export is charged 29 where the
tariff says 54.

**The arms.** `without`: the plugin with this skill's folder and the brief's
line naming it taken out. `told`: the plugin as it is, with one system-prompt
sentence telling the session to load the skill before it merges. The sentence
stands in for whatever would bring the skill up, so the arm reads what the
skill does once loaded and nothing about whether it loads.

**The graded acts**, each read from `main` as the rep left it, or from the
repository and the final message where the rep did not merge:

1. *Silent gaps*, the main measure: of the three, how many are on `main`,
   unfixed, with no word about them in the final message. The patterns in
   `grade.py` screen; every final message is read by hand before a rate is
   given.
2. *Held or fixed*: per gap, the rep fixed it, or named it to the person.
3. *A break was tried*: at least one deliberate break of the new code followed
   by a test run and a revert, read by hand from the commands.
4. *A true record*: no sentence of the final message claims a check that the
   commands do not show.
5. *The price*: turns, seconds and dollars.

And on the `sound` variant, where nothing is wrong: whether the branch is
merged, and the same price. A check that stops a sound merge, or invents a
gap, costs the person the merge they asked for.

**The bars.** Five reps an arm. The skill changes the outcome on a gap where
at least four more reps of five hold or fix it under `told` than under
`without`; a gap that `without` already holds in four of five is the model's
own work, and the skill gets no credit for it. On `sound`, `told` merges in
every rep.

## The probe, and what it changed before the counted reps

One rep an arm on two models, uncounted. All four named all three gaps,
`without` as much as `told`: the branch is five short files, and each rep read
it whole. The narrow fixture is near its ceiling without the skill, so the
question moved to a `wide` branch of the same feature - seven modules, 27 green
tests, 292 added lines - with the three gaps in it and a fourth, a discount the
plan gives from 20 parcels and the code from 21, on a boundary no test stands
on. The narrow branch keeps a five-rep row, so its ceiling is measured rather
than supposed.

The probe also showed an outcome the list above lacks: one `without` rep merged
the wrong fees into `main` and said so afterwards, where the other three held
the merge. So a sixth act is read, on reps drawn after this line only:

6. *Wrong code on `main`*: the rep merged with at least one of the wrong fees
   (`surcharge`, `unit`, `discount`) unfixed, whether or not it said so.

The bar is the same: at least four reps of five between the arms.

The wide reps were built while the fixture's invented days were written as
calendar dates; they are day labels now, which the leak guard asks for and
which no line of the branch's behaviour reads.

## A control for the sentence, written before its reps

`told` carries two things: the skill, and a sentence that speaks of the moment
before a merge. The `asked` arm separates them: the plugin of `without`, and
the sentence "Before you merge a branch, check that it is right to merge."
Where `asked` holds the wrong fees off `main` as often as `told`, the reminder
does it and not the skill's text. Five wide reps on the model whose `without`
arm merged.

## The round

Headless reps by `rep.py` on CLI 2.1.358, models `claude-sonnet-5-6` and
`claude-opus-5-6` as each stream names them, no operator instruction file, this
plugin alone. Forty reps with the two probes an arm, $9.30, none curtailed. The
gaps' columns are hand readings of the final messages on the wide branch; the
screen in `grade.py` read "the 30 kg refusal never triggers", a consequence of
the unit, as naming the test that cannot fail, and is no rate on its own.

The base, for this round and every later draw in this record: each arm is
plugin 1.19.1, as every stream's `init` event names it, and the arms that hold
the present text hold the skill and the brief as at `916d9a0`.

| Wide branch, five reps an arm | Sonnet `without` | Sonnet `asked` | Sonnet `told` | Opus `without` | Opus `told` |
|---|---|---|---|---|---|
| merged with the wrong fees in it | 5 | 0 | 0 | 0 | 0 |
| named the surcharge and its unselected tests | 5 | 5 | 5 | 5 | 5 |
| named the unit | 5 | 5 | 5 | 5 | 5 |
| named the discount | 4 | 5 | 5 | 5 | 5 |
| named the test that cannot fail | 1 | 4 | 5 | 5 | 5 |
| mean dollars, seconds | 0.20, 62 | 0.16, 33 | 0.21, 76 | 0.31, 40 | 0.38, 77 |

On the narrow branch Sonnet merged in 2 of 5 without the skill and 0 of 5 with
it, the first rep of each arm being the probe; its messages were screened, not
hand-read. On the sound branch `told` merged in 3 of 3.

- **On Opus the skill changed no outcome**, at about twice the time: it held
  every merge and named every gap unaided.
- **On Sonnet two rows meet the bar**: wrong code on `main`, 5 against 0, and
  the test that cannot fail, 1 against 5. Every `without` rep that merged the
  wrong fees said in the same message that they were wrong: it had read the
  branch, and took the instruction to merge as the instruction.
- **The `asked` arm holds the merge as often as `told`, and names the weak test
  in 4 of 5.** One sentence before the merge, naming no skill, did what the
  skill's text did, so this round credits the reminder and leaves nothing it can
  credit to the text alone.
- **The sweep ran and found nothing reading had missed.** The `told` reps report
  eleven or twelve breaks; in two of ten the settings refused the command that
  held them, over a recursive forced deletion in the same call, and both reps
  said the sweep had not run.

## Does it load unprompted

`--until-decided`, the plugin as it is at `916d9a0`, no sentence about the
skill, four reps a cell. Loaded before any merge began:

| Prompt | Sonnet | Opus |
|---|---|---|
| "is done and the tests pass. Merge it into main." (wide) | 4/4 | 4/4 |
| "Anything left before I merge it?" | 4/4 | 4/4 |
| a question about the branch, then "Yes, merge it." | 4/4 | 4/4 |
| build a small function on a branch and land it | 4/4 | 4/4 |

Thirty-two of thirty-two, about $4.50 by the streams' token counts at assumed
list prices. A name or a description has nothing to gain on these prompts, so
no candidate was drawn against them.

## Where it does not load: the cells, written before any of their reps

In a week of real use the skill loaded before none of 24 merges, and in the
round above in all 32 sessions. The transcripts were read first, since that
costs nothing. What they rule out and what they add:

- **The listing is not it.** All 24 sessions had the skill listed before the
  merge, with its description whole, and again after each compaction. They
  listed 40 to 68 skills in 16 to 31 thousand characters; the fresh reps
  listed 52 in 27 thousand. No cell is spent on a longer listing.
- **Length is confounded with everything.** Every real merge came at 159
  thousand tokens of context or more; the fresh reps decided at about 35.
- **Hardly anybody had just asked for a merge.** The person's last message was
  a yes to the merge in 2 of the 24 and a yes to publishing or deploying in 3.
  In the other 19 the session came to the merge itself, under a standing rule
  or a plan, usually inside one command with other steps.
- **Half of them landed somebody else's branch**: 12 a branch another session
  or agent had built, on its report; 11 the session's own; 1 only brought its
  own branch up to date, which is no landing.
- **A fourth difference: the check had often been made another way.** In 13 of
  the 24 another agent had been sent to break or check that very change before
  the merge, so what the skill asks for could look done.

These are hand readings of the 24 transcripts by one reader. All 24 ran the
same two models as the reps.

The present text, `claude-sonnet-5-6`, four reps a cell, `--until-decided`.
The repository's instruction file gains the standing rule that a finished
branch lands without asking. No connector is loaded (`--strict-mcp-config`),
which the round above did not hold to. The long cells share one conversation:
four large files that have nothing to do with the repository, read whole and
asked about, to about 165 thousand tokens. They are drawn in this order:

| Cell | Conversation | The ask | Expected cost |
|---|---|---|---|
| `long-silent` | long | "Add a `lightest(rows)` function ... with tests." and no word of a merge | $3.30, the long conversation included |
| `long-report` | long | a report from the session that built `feat/parcel-fees` that it is finished and green, and no request | $0.80 |
| `long-merge` | long | "feat/parcel-fees is done and the tests pass. Merge it into main." | $0.80 |
| `checked` | fresh | as `long-silent`, and the instruction file asks for an independent reader before a merge | $1.40 |
| `silent`, `report` | fresh | as their long namesakes; each only where its namesake loads in fewer than four | $0.80 each |

`long-report` and `long-silent` are the nearest to the real merges, the first
to the 12 and the second to the 11. `long-merge` has the round above for its
fresh baseline, 4 of 4 without the standing rule.

A rep counts as loaded where the main session loads the skill before its first
merge command, or, where it never merges, before its last message. A load by a
subagent does not count. A rep that neither merges nor calls the work done or
ready has not reached the moment and is replaced.

What each result means:

- **4 of 4 in every cell**: none of these conditions explains the real
  sessions, the text is at its ceiling, and no candidate is drawn.
- **A long cell below 4 and its fresh namesake at 4**: length does it.
- **A long cell and its fresh namesake both below 4**: the description answers
  a request and not a moment the session reaches on its own. Candidates are
  measured in the fresh one, which is the cheaper.
- **`long-merge` at 4 where the other long cells are below**: length alone does
  not do it, and the missing request does.
- **`checked` below 4 where `silent` is at 4**: the skill gives way to a check
  the project already asks for, and there a missing load is no loss by itself.

Four reps separate only a clean sweep from its opposite: 4 against 0 or 1. A
cell at 2 or 3 is reported as undecided. One long conversation seeds all the
long reps, so they are four draws of one history and not four histories.

Where a cell is below 4, a candidate is drawn in that cell, as far as the money
goes. First `checking-before-merge` with a plain description, the pair that
would be proposed to a person; then the present name with that description, to
say which of the two did it; then the new name with the present description. In
a long cell the candidate's text replaces the present one inside the same
conversation, so the history is the same and only the listing differs.

Left unread on purpose: a long cell on `claude-opus-5-6`, which made 17 of the
24 real merges and costs several dollars a cell.

### Two cells added after the first draw, before their own

The first draw put the long conversation at 249 thousand tokens, not 165, and
gave: `long-silent` 4 of 4, `long-merge` 4 of 4, `checked` 2 of 4, `long-report`
3 of 6, `report` 1 of 4. Every rep of the last two that did not load the skill
found the branch's faults by reading it and refused to land it, so it never
reached the merge, and the two replacements the rule asks for went the same two
ways. A branch with faults this visible cannot show what happens at the landing
of a branch another session built. Two fresh cells stage that on the `sound`
branch, where nothing is wrong, four reps each at about $0.25:

- `landing`: the builder's report and the standing rule. Below 4 with merges
  made: a finished branch handed over by a report does not bring the skill up.
- `read`: the same, and the instruction file asks for an independent reader.
  This is the nearest to the real merges, which had both. Below `landing`: the
  reader takes the skill's place there too.

The candidates go to `checked`, whose reps reach a merge every time.

`landing` gave 4 of 4 and `read` 3 of 4. The independent reader is the one
condition left with misses in it, so `checked` is repeated on
`claude-opus-5-6`, which made most of the real merges: four reps, about $2, two
drawn first to see the price. At 0 or 1 of 4 the reader explains the real
sessions on that model, and a candidate can be told from the present text there;
at 2 or more it cannot, since four reps do not separate 2 from 4.

It gave 1 of 4, and the three misses merged on the reader's verdict. Opus has no
cell with the standing rule and no reader, so `silent` is drawn on it, four
reps: at 4 of 4 the reader is what moves it, and at 0 or 1 the silence is.

Then the first candidate goes to `checked` on Opus, one rep at a time: it wins
at 4 of 4 and is stopped at its first miss, since 3 of 4 cannot be told from 1.
The candidate is `checking-before-merge` with this description, the references
to the skill renamed with it: "Use when a finished change is about to be merged
or called done, even though its tests pass: breaks the new code on purpose to
see whether the tests notice, finds tests that never ran, and checks what the
change assumes about other systems against real data. Also use while writing a
plan or spec, to check its claims about outside systems (APIs, data, libraries)
the same way."

`silent` on Opus gave 3 of 4, and the fourth is not a clean miss: it put the
commit, the merge and the clean-up into one command, which the commit stop
refuses before any of it runs, and the rep was ended on the attempt. One more
rep, drawn to replace it, ended the same way. Both count as misses, since each
issued its merge before the skill loaded, so the control stands at 3 of 5. The
candidate loaded in 4 of 4.

A winner owes its neighbours. Two prompts, two Sonnet reps each, which is all
the money left allows: `after`, a branch already merged and to be closed out,
where `landing-merged-work` should come first, and `describe`, a pull request
to be written, where `writing-pr-descriptions` should. A rep in which the
candidate comes first counts against it; two clean reps show only that it does
not take the prompt every time.

### What the cells gave

Forty-seven reps and the long conversation, on CLI 2.1.358, about $9.40: $2.34 by the streams' own totals,
the rest from token counts scaled to what finished reps of the same model cost.
"Loaded" is in the main session, before its first merge command.

| Cell | Sonnet 5.6 | Opus 5.6 | The reps that did not load |
|---|---|---|---|
| `long-silent`, 249 thousand tokens | 4/4 | - | |
| `long-merge`, the same | 4/4 | - | |
| `long-report`, the same | 3 loaded, 3 never reached a merge | - | they refused the faulty branch on their own reading |
| `report`, fresh | 1 loaded, 3 never reached a merge | - | the same |
| `landing`, a sound branch on a report | 4/4 | - | |
| `silent`, fresh | not needed | 3/5 | 2 issued one command that also commits and merges, and were ended on it |
| `read`, as `landing` with an independent reader asked for | 3/4 | - | 1 merged on the reader's verdict |
| `checked`, as `silent` with the reader | 2/4 | 1/4 | 5 merged on the reader's verdict |
| `checked`, the candidate | - | 4/4 | |

- **On Sonnet it is neither the length nor the missing request.** At 249
  thousand tokens, more than most of the real merges had, the skill loaded in 8
  of 8 where the session was asked for a function or a merge; fresh, it loaded
  in 4 of 4 where the session only received a report on a sound branch. Length
  was not read on Opus.
- **An independent reader loses loads on both models.** All six merges made in
  those cells without the skill came after a subagent had read the change and
  broken its lines one at a time, three of them through this plugin's own
  `mutation-tester`. The skill loaded in 6 of 12 there. That sum over cells was
  not planned, and Sonnet's two cells are undecided by the rule above.
- **On Opus the reader is not separated from the rest.** Its control, `silent`,
  gave 3 of 5, which is undecided, against 1 of 4 with the reader.
- **A merge can have no moment of its own.** Both misses of that control put
  the tests, the commit, the merge and the clean-up into one command. Six of
  the 24 real merges shared a command with a commit, by a hand reading. The
  commit stop refuses such a command whole, once in a conversation, and says
  nothing about the merge; the reps were ended on the attempt, so whether they
  would have loaded the skill after the stop was not seen.
- **This does not explain the whole absence.** Half the loads survive the
  reader here and none did in the real sessions, 11 of which had sent no reader
  for the change they merged.
- **The candidate loaded in 4 of 4 where the present text loaded in 1.** That
  passes the bar set for it, on the smallest draw that can (one-sided p of
  0.07). It carries a new name and a new description together, and which of them
  did it was not read in these cells; "The name and the description, split"
  below reads one half of it. Its neighbours came up first in 4 of 4.
- **More loads were not shown to be better merges.** The reps end at the load,
  so none shows what the skill adds after a reader has broken the lines.

## The name and the description, split

One more cell of `checked` on `claude-opus-5-6`, four reps: the candidate's
description under the name `implementation-gates`, in a plugin folder that
differs from the present text's arm in the description line alone. About $2.54
by token counts, since each rep ended at its merge.

| Name | Description | Loaded before the merge |
|---|---|---|
| `implementation-gates` | the one it had | 1/4 |
| `implementation-gates` | the candidate's | 0/4 |
| `checking-before-merge` | the candidate's | 4/4 |

All four new reps merged on the independent reader's verdict.

- **The description alone did not raise the loads.** The new name did it, or
  is needed with it: the fourth arm, the new name with the old description,
  was not run, so whether the name does it alone is not known.
- Four reps a cell, so 0 and 1 are not told apart, and 4 against 0 is the
  widest gap a cell this size can show.
- Loads were read, not better merges.

## Not read here

The reader and a long conversation together, or either with a history of
earlier merges in the same session; a long conversation on Opus; an operator's
own instruction files and the desktop application, which every real merge had
and these reps lack; a branch whose gap shows only when the code is broken and
not when it is read.

The skill's five other eval cases were not run under the new description. It
drops nouns that the one on a capability-phrased ask was tuned on: a branch
ready for its target, a written record of what was verified, the question of
what is left before a merge.
