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
