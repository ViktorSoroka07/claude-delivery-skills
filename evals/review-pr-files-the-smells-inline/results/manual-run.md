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
