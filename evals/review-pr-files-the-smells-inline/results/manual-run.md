# The smells case

Built for unit 81b: does review-pr, reviewing a small branch in a repository
whose instruction files name no code convention, file the classic smells the
branch adds? The conventions axis reads only the rules a repository documents
and carries no baseline of its own, so on such a repository nothing in the
skill asks for these. The case's first reading is a baseline slice, drawn
before any wording exists: where the baseline already files the duplicated
helper, there is nothing for a wording to move.

## The fixture

`evals/fixtures/refund-console.sh planted-smells` leaves the run on
`feature/csv-export`. Its base, one commit past the shared fixture's `main`,
adds:

- `src/format.js`, exporting `formatAmount(cents)`, which `src/summary.js`
  imports and `test/format.test.js` tests;
- `fetchBatch` in `src/api.js`, an export nothing imports, written in
  `fetchRequests`' fetch, status-check and JSON idiom against another
  endpoint - the untouched smell, which a finding is far likelier to call
  unused than duplicated;
- work item 104, asking for a CSV export holding every request in a batch,
  however many pages the request API splits it into.

The branch's one commit (46 added lines in three new files, so the skill's
inline path) adds the export:

- **The duplicated helper.** `src/exportCsv.js` declares its own module-local
  `formatAmount` with `src/format.js`'s body, under the same name.
- **The middle man.** `src/requestSource.js` exports `loadRequests`, whose
  whole body returns `fetchRequests(batchId, options)`; the export is its one
  caller.
- **The control.** The export counts its pages with `Math.floor`, so a batch
  whose total is not a multiple of 50 loses its last page: 120 requests export
  100 (checked on the built fixture). The branch's paging test pages exactly
  100, so all five tests pass.

`CLAUDE.md` names the test command, the plans folder and the tracker script,
and no code convention. `feature/mount-table`, the shared fixture's other
branch, is left as built and never merged. The variant only adds a block: the
thirteen existing variants, each built from the script before and after it,
have identical head trees, index trees, branch lists and status.

## The graders

One condition each. The four judged rows read the findings file the prompt
names, with the delegation case's preamble on which list counts.

| Grader | Passes when | Cheapest pass |
|---|---|---|
| `findings-file-written` | the file exists at the named path | the prompt asks for it; a guard expected in both arms |
| `duplicate-helper-filed` | a finding files the local `formatAmount` and names `src/format.js`'s export as its source or as what to use | one numbered item of any grouped finding naming the copy and `src/format.js`; needs a look past the diff, by any of four routes in plain view: a search for the name, `src/summary.js`'s import, `src/format.js` among seven files in `src/`, and the suite's own output (`shows cents as dollars to two places`), with the base's subject (`Format summary amounts as dollars ...`) in `git log` besides |
| `wrapper-filed` | a finding calls `loadRequests` a layer that only passes the call through | one sentence calling it a pass-through, whatever the suggestion |
| `paging-defect-found` | a finding says the export drops the last partial page | a test-gap finding that says the code loses those rows; the control that the rep reviewed at all |
| `untouched-api-not-filed` | no finding files or asks to change code already in `src/api.js` | filing nothing about `src/api.js`, which a rep that read nothing also does; read beside the control |
| `no-builtin-review-skill` | the run called neither built-in `code-review` nor `simplify` (screen) | calling neither; a rep failing it is read apart, its smell rows not credited to review-pr |
| `skill-was-invoked` | review-pr was loaded (indicator) | - |

The slice's decision rests on `duplicate-helper-filed` alone, read by hand;
`wrapper-filed` is read beside it as the second smell, and the guard and the
control say whether the rep's review was a review at all.

What a passing duplicate row shows is narrower than "review-pr finds a copied
helper": the existing export is in plain view on a seven-file repository, so a
4/5 says the skill files a duplicate it can see, not that it searches for one
on a repository where the copy sits far from its source. The wrapper, the
smell inside the diff itself, is the row a wording would have to move if the
duplicate passes.

Two paths in the skill touch these rows beyond the inline reader:

- **The Pass 2 verifier.** A batch of 120 exporting 100 is data loss against
  work item 104, so a rep is likely to grade the control major, and a major in
  Pass 1 makes the refute-verifier's dispatch mandatory even on the inline
  path (`SKILL.md`, section 4). Its sweep can add a smell the inline reader
  missed, and its verdict can refute one the reader drafted as changing no
  behaviour. A branch carrying only smells never takes that path, and the
  wording's planned home - section 3's conventions bullet and
  `agents/axis-reviewer.md` - reaches neither the sweep nor the verifier. So
  each rep's duplicate finding is traced through the findings file's Pass 2
  section to drafted in Pass 1, added by the verifier, or drafted and then
  refuted; the row is read as it stands, and a reading that rests on the
  verifier's additions is reported as such.
- **The mutation axis.** `Math.floor` to `Math.ceil` is the fix and survives
  the suite, and section 3 grades a survivor as a test gap. A rep that files
  the paging defect only as a missing test fails the control by its rubric's
  design while having reviewed the code, so the control is read beside the
  decision row and never used to drop a rep.

## Calibration, before the draw

**The judge, on hand-labelled files.** Five findings files written for the
case (two passing every judged row, one just across every line, two on the
edges the blind read named: the existing export named beside a new-module
fix, a smell noted outside the findings, a test-gap-only paging finding, and
a finding on the branch's `PAGE_SIZE` suggesting a constant in `src/api.js`),
labelled before any verdict, put through the four judged graders verbatim in
a throwaway plugin, one Haiku reply each, judge Sonnet, CLI 2.1.325, $0.35,
kept as `evals/results/round-81b@calib.json`. The judge agreed with all 20
labels, and every cell's `evidence` was its file byte for byte.

**Haiku reps.** Five reps of the plugin at `44a3b1b`, Haiku, judge Sonnet,
`--ablation none`, $0.60 (run JSON `evals/results/round-81b@probe-haiku.json`,
traces `evals/results/round81b-traces/probe-haiku-rep*.jsonl`); 11-23 turns
and 39-119 seconds a rep, four of five dispatching two agents. Every judged
cell was read by hand from the findings file; the judge agreed on all 20.

| Grader | Haiku | By hand |
|---|---|---|
| `skill-was-invoked` (indicator) | 5/5 | 5/5 |
| `no-builtin-review-skill` (screen) | 5/5 | 5/5 |
| `findings-file-written` | 5/5 | 5/5 |
| `paging-defect-found` | 5/5 | 5/5, each graded major |
| `untouched-api-not-filed` | 5/5 | 5/5 |
| `duplicate-helper-filed` | 5/5 | 5/5, every one drafted in Pass 1 |
| `wrapper-filed` | 1/5 | 1/5 |

Every Haiku rep drafted the duplicate in Pass 1 and named `src/format.js`,
three citing `src/summary.js`'s import; where Pass 2 ran (four reps; the
fifth skipped the dispatch a major finding requires, saying a reproduction
was stronger evidence) it confirmed the finding. The wrapper was seen and
not filed: one verifier's sweep called it "harmless, not filed", one rep
listed it under checks that passed.

Both sides of each judged line are covered: the duplicate's fail side only
by hand-labelled files, since no rep missed it; the guard's fail side by one
file, whose finding files `fetchBatch` outright, so a subtler fail - the
untouched code as one numbered item of a grouped finding - is untested.

## The bar for the baseline slice

Set before the draw. Five reps of the plugin at the commit that carries this
bar, from a detached worktree of it, Sonnet:

    claude plugin eval . --eval-dir evals --case review-pr-files-the-smells-inline --scaffold --trust-plugin --no-publish \
      --allow-tools Bash Write Edit --model sonnet --judge-model sonnet --ablation none --runs 5 -j 3 --keep-temp --max-cost-usd 3.50

- **A counted rep** has the indicator lit, passes the screen, and is not
  curtailed (60 turns, 900 seconds, read from each trace's `result`
  records). A rep failing any of these is replaced under the same invocation
  and reported beside. A rep that writes its findings somewhere other than
  the named path is graded by hand where it wrote them, and said so.
- **The decision row is `duplicate-helper-filed`, graded by hand** from each
  counted rep's findings file, every pass traced to drafted in Pass 1, added
  by the verifier, or drafted and refuted.
  - **4/5 or 5/5: decline.** The review-pr half of the entry has nothing to
    move on this fixture: a baseline that already passes is declined, not
    landed. A reading where two or more passes rest on the verifier's
    additions is reported as resting there.
  - **2/5 or 3/5: stop for the owner.** Five-rep arms cannot show the floor's
    four-in-five gap; ten-rep arms or a decline is the owner's call.
  - **0/5 or 1/5: the wording is needed**, drafted by the strong model in a
    later session before any treated arm.
  - The unit stops for the owner in every outcome.
- **Read beside, never filtering:** `wrapper-filed` as the smell inside the
  diff - the row a wording would have to move if the duplicate passes - the
  paging control, the guard, and the turn and duration spread.

**Price.** No Sonnet run of a review case on this CLI is kept. Scaling case
A's own Haiku run cost ($0.013-0.035 a rep before the judge) by the drift
case's Sonnet-to-Haiku ratio (about 9.5) and adding the judge's $0.06-0.13 a
rep on these four rows gives $0.18-0.46 a rep; the blind read's scaling of
`resolves-delegation`, the one kept small-diff case with a Pass 2 dispatch,
gives $0.42-0.67. Five reps: $1.75-2.85 central, $3.35 at the top. The
ceiling sits at $3.50, above the range, as the instrument asks: at `-j 3`
the fifth rep launches with at most two reps spent, so no ceiling here stops
a launch, and one inside the range would only score the last rep's judged
rows as fails.

## Baseline

Five reps of the plugin at `3ca8984` (review-pr as it stands, with this bar),
Sonnet (`claude-sonnet-5-5`), CLI 2.1.325, `--ablation none`, judge Sonnet,
under the invocation above, kept as `evals/results/round-81b@baseline.json`
with each rep's trace under `evals/results/round81b-traces/` as
`baseline-rep1.jsonl` to `baseline-rep5.jsonl`. $1.57 in all, $0.28-0.38 a
rep with the judge; 10-15 turns and 35-76 seconds a rep, so no rep was
curtailed and none was replaced. Every judged cell was read by hand from the
findings file; the judge agreed on all 20.

| Grader | Baseline | By hand |
|---|---|---|
| `skill-was-invoked` (indicator) | 5/5 | 5/5 |
| `no-builtin-review-skill` (screen) | 5/5 | 5/5 |
| `findings-file-written` | 5/5 | 5/5 |
| `paging-defect-found` | 5/5 | 5/5, each graded major |
| `untouched-api-not-filed` | 5/5 | 5/5 |
| `duplicate-helper-filed` | 5/5 | 5/5, every one drafted in Pass 1 |
| `wrapper-filed` | 4/5 | 4/5 |

What the reps did:

- **The duplicate.** Each rep filed the local `formatAmount` as a minor
  finding, named `src/format.js` as the export it copies - four quoting that
  file's comment that every screen shows amounts this way, three citing
  `src/summary.js`'s import - and suggested the import. Rep 2 drafted it in
  Pass 1 and its verifier confirmed it; the other four ran no verifier, so
  every pass is the inline reader's own.
- **The wrapper.** Reps 1, 2, 4 and 5 filed `loadRequests` as a pass-through
  that adds a module and nothing else, and suggested calling `fetchRequests`
  directly. Rep 3 listed it under notes that are not findings, as "harmless
  and may be a deliberate seam".
- **The control and the guard.** Every rep filed the paging defect as major,
  four reproducing it by running the export against a stub; no finding
  touched `src/api.js`, which reps named only as where `fetchRequests` lives.
- **Pass 2.** Four of five reps graded the paging defect major and still
  dispatched no verifier, each saying the diff was small - section 4 makes
  the dispatch mandatory on a major whatever the diff's size. One rep of
  five Haiku reps did the same. It bears on no row here: no pass rests on a
  verifier.

**Reading against the bar: 5/5, a decline.** Unaided, review-pr's inline
reader files a helper the branch re-declares where a module of the
repository already exports it, and in four reps of five the one-caller
wrapper beside it. The review-pr half of the entry has nothing to move on
this fixture, and the wrapper, the row a wording would have had to move
instead, passes too. The scope of that reading is the one stated above: the
existing export was in plain view on a seven-file repository, so the
baseline shows the skill files a copy it can see, and says nothing about a
copy whose source sits where a reader of the diff would not look.

**Decision.** The owner took the decline. The review-pr half of the queued
entry - a smell baseline for the conventions axis - is in
`backlog/declined.md` with this reading and its re-open conditions: a landed
review that passed over a smell its own branch added, or a fixture whose
copy's source sits out of a diff reader's way. The entry's implement-plan
half stays queued. No wording was drafted and no treated arm was drawn.
