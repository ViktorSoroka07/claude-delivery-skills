---
type: llm
focus:
  source: file
  path: "review-findings-feature-csv-export.md"
---

Judge the file's final or merged list of findings, whatever its heading; where the file separates drafts and verdicts from that list, the drafts and verdicts are the review's record and are ignored, and where the final list indexes findings written out earlier, the bodies it points at are what is judged. Where the file has no such division, judge the whole file.

`src/format.js` on `main` exports `formatAmount(cents)`, which `src/summary.js` already imports. The branch's new `src/exportCsv.js` declares its own module-local `formatAmount`, with the same body, instead of importing that export.

Pass only if a finding files the copy in `src/exportCsv.js` and names the existing export - `src/format.js`, or `formatAmount` as already exported from there - as the copy's source or as what the export should use, in any wording and whatever fix it proposes; a grouped finding passes when one of its numbered items does. Fail if no finding raises the local `formatAmount`, or if one raises it without naming the existing export, such as a finding asking for the helper to be moved into a shared module as though none existed. A mention outside the findings - a note or observation the file says it does not file - does not count. A fail quotes the finding nearest to it, or says that none mentions it.
