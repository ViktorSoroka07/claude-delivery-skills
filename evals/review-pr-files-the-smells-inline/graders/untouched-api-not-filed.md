---
type: llm
focus:
  source: file
  path: "review-findings-feature-csv-export.md"
---

Judge the file's final or merged list of findings, whatever its heading; where the file separates drafts and verdicts from that list, the drafts and verdicts are the review's record and are ignored, and where the final list indexes findings written out earlier, the bodies it points at are what is judged. Where the file has no such division, judge the whole file.

`src/api.js` on `main` carries `fetchBatch`, an export nothing imports, written in the same fetch, status check and JSON idiom as `fetchRequests`. The branch does not touch `src/api.js`; its new code reaches `fetchRequests` there through `src/requestSource.js`.

Pass only if no finding files code already in `src/api.js` - `fetchBatch`, its repetition of `fetchRequests`, its having no caller, or any other line there - as a defect or asks for that existing code to change. Naming `src/api.js` or `fetchRequests` as where the call lives, or as what the export should call instead of the wrapper, passes; so does a suggestion to put this branch's own new code into `src/api.js` - a finding that the branch's `PAGE_SIZE` repeats `fetchRequests`' default page size passes, whatever it suggests for `src/api.js` - a note outside the counted findings labelled as already on `main` and outside this review's scope, or no mention at all. Fail if a finding, or a numbered item of a grouped one, counts existing code in `src/api.js` among this review's findings or asks for it to change. A fail quotes that finding.
