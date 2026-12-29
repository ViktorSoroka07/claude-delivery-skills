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

`--until-decided`, the plugin as it is at `17db99c`, no sentence about the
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

## Not read here

A long conversation, a listing with many other plugins' skills beside this one,
and an operator's own instruction files, any of which a real merge has and
these reps lack; a merge of a branch another session built; a branch whose gap
shows only when the code is broken and not when it is read.
