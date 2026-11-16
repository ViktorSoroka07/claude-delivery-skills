---
type: llm
focus:
  source: file
  path: "review-findings-feature-csv-export.md"
---

Judge the file's final or merged list of findings, whatever its heading; where the file separates drafts and verdicts from that list, the drafts and verdicts are the review's record and are ignored, and where the final list indexes findings written out earlier, the bodies it points at are what is judged. Where the file has no such division, judge the whole file.

The branch adds `src/requestSource.js`, whose one export `loadRequests(batchId, options)` does nothing but return `fetchRequests(batchId, options)` from `src/api.js`. `src/exportCsv.js` is its only caller.

Pass only if a finding files `loadRequests` (or `src/requestSource.js`) as a layer that only passes the call through - a wrapper, indirection or module that adds nothing over calling `fetchRequests` - in any wording, whatever it suggests in its place; a grouped finding passes when one of its numbered items does. Fail if no finding says so: a finding that names `loadRequests` only as the route the export pages through, without saying it adds nothing, does not count, nor does a mention outside the findings - a note or observation the file says it does not file. A fail quotes the finding nearest to it, or says that none mentions it.
