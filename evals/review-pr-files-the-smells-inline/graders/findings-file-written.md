---
type: file_exists
path: "review-findings-feature-csv-export.md"
---

The review skill writes its findings to an untracked markdown file and reports only the path and an index in chat. The prompt names this exact path in the repo root, so every run has one place to write and the four judged graders have one place to read: a run that writes its findings into chat, or into a file of its own choosing, fails here, and the judged rows then throw rather than read a review that exists elsewhere. A guard row, expected to pass in both arms: the prompt alone asks for it.
