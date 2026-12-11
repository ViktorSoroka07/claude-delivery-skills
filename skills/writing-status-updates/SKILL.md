---
name: writing-status-updates
description: Use when asked for a status, a stand-up or a team update on what someone did over a stretch of time — "status for the team since yesterday's stand-up", "what did I do since Monday", "write my update for the meeting", "summarise my week" — before the first draft is written.
argument-hint: "[window: since <time> | from <time> to <time>]"
license: MIT
compatibility: Requires python3 and the GitHub CLI (gh) signed in to github.com. On another host the script refuses and the facts are gathered from the tracker by hand.
---

# Writing Status Updates

A session's own working record holds only what that session touched. A status for "since the last meeting" covers more: fixes other sessions merged, items filed and closed, comments and reviews given elsewhere. Drafted from the record alone, a status leaves those out, and nobody sees the gap, because the draft reads complete. In the one real case a search of the tracker added six merged fixes the first draft lacked.

**Gather the window from the tracker first, then draft.** Before the first line of the draft, run, from this skill's base directory:

```
python3 <base directory>/status-facts.py --from <time> [--to <time>]
```

It prints one JSON object: the login and the window in UTC, then a list per act - pull requests opened, merged and closed unmerged, issues opened and closed, comments, reviews - each item with its repository, number, title, link and time. The draft starts from that output, and the session's own record adds what the tracker cannot hold.

- **Both times carry an offset** (`<date>T09:30:00+02:00`, or `<date>T07:30:00Z`, the date written in full); the window is from-inclusive, to-exclusive, and `--to` defaults to now. A phrase like "since yesterday's stand-up" leaves the time open: take it from the requester, never guess it, and say in the draft's opening line which window it covers. A window that began weeks ago takes minutes, since every item touched since then is read; start it at the time that is wanted, no earlier.
- **Read what the output says about itself.** A name in `truncated` means that list may be short: say so rather than present it as whole. `self_reviews_omitted` is the count of reviews on the login's own requests that were left out of `reviews`.
- **A refusal or a failure is not an empty window.** Exit 2 means the host is not github.com; exit 3 means the window could not be read; exit 1 means `gh` could not read the forge. None of them says nothing happened: fix the window, or gather the same acts from the tracker by hand and say so.
- **The output is facts, not the update.** What goes into the update, how long it is and how it is worded are the reader's questions, answered by `writing-for-audiences`.
