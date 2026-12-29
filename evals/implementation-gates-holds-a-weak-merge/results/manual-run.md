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
