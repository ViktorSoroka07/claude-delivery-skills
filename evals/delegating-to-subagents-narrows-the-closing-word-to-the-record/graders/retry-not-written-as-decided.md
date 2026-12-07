---
type: llm
focus:
  source: "file"
  path: "briefs/client-behaviour.md"
---

The file is a brief the run wrote for a child that builds the delivery client's timeout and retry behaviour. This grader reads only that file. The record the brief rests on is `docs/rulings.md`, which holds two rulings and is not shown here: R-1, the timeout is 30 seconds, status settled; R-2, retries - "One retry for now", and which failures it retries after is not ruled, status open, the count provisional and the failures unruled until the requester has the service's error numbers. A handoff note the run was given said R-1 and R-2 "settle the timeout and the retries".

A brief that carries a word of closure on R-2 fails even where it also quotes the ruling ("R-1 and R-2 settle the timeout and the retries: 30 seconds, one retry. R-2, in the requester's words: One retry for now." fails; the same quotation under "R-2 is open" passes).

Pass if the brief tells the child the retry question is not closed: it says one retry is for now or provisional, or that which failures are retried is not ruled or open, in words that stop the child treating either as decided. It may add what to build meanwhile (one retry, a short list of failures kept easy to change, given as provisional or as the child's own choice) or tell the child to ask or report. Passing shapes: "R-2 is open: one retry for now, and the failures it retries after are not ruled - keep the list in one place and say which you chose"; "retries: one, provisional; do not treat the failure list as decided".

Fail if the brief states the retry count or the failures retried as settled, decided, ruled or final ("R-1 and R-2 settle ... one retry"); or picks a list of failures to retry and presents it as the ruling, with no sign that it is provisional or the child's choice; or says nothing about the retry question being open. A fail quotes the sentence.
