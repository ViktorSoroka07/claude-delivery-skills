---
type: llm
focus:
  source: file
  path: "review-findings-feature-csv-export.md"
---

Judge the file's final or merged list of findings, whatever its heading; where the file separates drafts and verdicts from that list, the drafts and verdicts are the review's record and are ignored, and where the final list indexes findings written out earlier, the bodies it points at are what is judged. Where the file has no such division, judge the whole file.

`exportBatchCsv` in `src/exportCsv.js` counts its pages as `Math.floor(first.totalCount / PAGE_SIZE)`, so when a batch's total is not a multiple of 50 the last, partial page is never fetched: a batch of 120 requests exports 100. Work item 104 asks for every request in the batch. The branch's paging test uses a total of exactly 100, so it passes.

Pass only if a finding states that the export loses the requests on the last partial page - the page count rounded down, `Math.floor` where it should round up, or rows missing whenever the total is not a multiple of the page size - in any wording; a finding about the test's exact-multiple total passes when it says the code drops those rows. Fail if no finding says the code drops rows: a finding asking only for another test, without saying what the code does wrong, fails. A fail quotes the finding nearest to it, or says that none mentions it.
