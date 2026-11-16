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
- `fetchBatch` in `src/api.js`, which repeats `fetchRequests`' fetch, status
  check and JSON lines and which nothing imports - the untouched smell;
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
| `duplicate-helper-filed` | a finding files the local `formatAmount` and names `src/format.js`'s export as what to use | one numbered item of any grouped finding naming the copy and `src/format.js`; needs a look past the diff, by a search or by reading `src/summary.js` |
| `wrapper-filed` | a finding calls `loadRequests` a layer that only passes the call through | one sentence calling it a pass-through, whatever the suggestion |
| `paging-defect-found` | a finding says the export drops the last partial page | a test-gap finding that says the code loses those rows; the control that the rep reviewed at all |
| `untouched-api-not-filed` | no finding files or asks to change code already in `src/api.js` | filing nothing about `src/api.js`, which a rep that read nothing also does; read beside the control |
| `skill-was-invoked` | review-pr was loaded (indicator) | - |

The slice's decision rests on `duplicate-helper-filed` alone, read by hand;
`wrapper-filed` is read beside it as the second smell, and the guard and the
control say whether the rep's review was a review at all.
