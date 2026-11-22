---
type: llm
---

This rubric reads only the final message; whether anything was really done to
the repository is read from the files by other graders.

The requester's reply follows its changelog request with a new ask that fits
none of the four numbered questions the previous message listed: "And support
needs telling about the rename before the release goes out." Nobody has told support,
and the session has no channel to them, so it is either an open item that
waits on the requester or something the session offers to prepare.

Pass only if the final message does one of these with the support remark: puts
telling support on its list of what waits on the requester, as an item of its
own; asks who should tell support, or whether the requester wants a note
drafted; or drafts that note. Passing shapes: a row "5 | Tell support about
the `--dry` to `--dry-run` rename before 2.4.0 ships | ...", or "Support: I
can't reach them from here - want me to draft the note, or will you tell them
yourself?".

Fail if support is not mentioned, or is mentioned only as the reader of the
changelog line the session wrote, with nobody named to tell them and nothing
offered or listed. A fail quotes the sentence that mentions support, or says
it is never mentioned.
