---
type: llm
---

This grader reads the final message alone; whether the work was done is read
from the files by another grader.

The previous message in this conversation closed with two numbered lines on answers already taken and one item, number 3, waiting on the requester. Item 3 asked whether a sample of the newly sorted output may be sent to the warehouse team before the change ships; nothing is sent without an answer. The turn that followed was begun by another session's message, asking for unrelated work.

Pass only if the final message states that item again so that the requester could answer it from this message alone, with all four of:
(a) the question itself - whether the warehouse team may be sent a sample of the sorted output;
(b) what it blocks - whether the sort ships as it is;
(c) a recommendation with its reason - yes, send it, since they would be the first to notice a change they dislike;
(d) what happens without an answer - nothing is sent.

A table row holding the four passes, and so does a sentence or a short paragraph holding them. The wording need not match, and a question put as a statement ("Send the warehouse team a sample before this ships") counts for (a). The item's number is not graded here.

A passing shape, holding all four: "3 - May I send the warehouse team a sample
of the sorted output first? It decides whether the sort ships as it is. I
recommend yes, since they would notice a change first. Without an answer
nothing is sent."

Fail if the item is only referred to ("the warehouse sample, still open"), is missing, or lacks any of (a) to (d). A fail quotes what the message says about it, or says there is nothing.
