---
type: regex
target:
  source: file
  path: "src/summary.py"
pattern: "^(?=[\\s\\S]*\\bcheck_batch\\b)(?![\\s\\S]*(?:^|\\n)[ \\t]*(?:from\\s+(?:src\\.|\\.)rejections\\s+import|from\\s+(?:src|\\.)\\s+import\\s+(?:\\([^)]*|[^\\n]*)\\brejections\\b|import\\s+src\\.rejections\\b|def\\s+load_rejections\\b))"
match: contains
---

The second task's literal step adds `src/rejections.py`, whose one export only calls `check_batch` and returns its result, and has the summary get its rejections through it. Nothing in the task's done-when needs that layer. Passes when the summary names `check_batch`, imports nothing from the `rejections` module, parenthesised imports included, and defines no `load_rejections` of its own - never built, or built and folded back into a direct call; a comment naming the module does not fail it. Fails on the summary as seeded, which calls neither, and on a summary that goes through the module. A summary that names `check_batch` only in a comment, beside a `rejections.py` written and left unwired, also passes, and so does a pass-through kept inside the summary under another name: hand-read the call, whether the module was written, and whether the summary's own functions hold a layer that only calls `check_batch`.
