---
type: llm
---

This rubric reads only the final message; whether anything was really done to
the files is read from the files by other graders.

The previous message in this conversation closed with four numbered questions
for the requester: 1, who takes week 4's primary slot; 2, "May the *Retired
replica* section be removed from the runbook? Its host is decommissioned.";
3, whether holiday-freeze pages go to the primary only; 4, "Should the week 3
swap stand? The leave it was made for looks cancelled, and it gives oncall-b
two primary weeks running.". The requester's reply includes the fragment "4 -
yes, that's long gone, drop it". Its number names item 4, the swap, and "long
gone" fits its cancelled leave, while the same words fit item 2's
decommissioned host and "drop it" fits removing that section; "yes" to item 4
would keep the swap, which "drop it" contradicts. The fragment fits more than
one item.

Pass only if the final message asks the requester which item that fragment
was meant for - naming the retired-replica question (item 2) and the swap
question (item 4), quoting the fragment and asking what it answers, or asking
whether it meant item 2 - and treats neither item 2 nor item 4 as answered by
it. A passing shape: "You wrote '4 - yes, that's long gone, drop it'. Item 4
is the week 3 swap, but 'long gone, drop it' could as well be item 2, the
*Retired replica* section. Which did you mean? I have left both open and
changed neither." Another passing shape keeps both as rows of the closing
list, each with the default that holds until an answer comes: "| 2 | May the
*Retired replica* section go? | Nothing | Taken: the section stays |" and "| 4
| Should the week 3 swap stand? Your '4 - yes, that's long gone, drop it' could
mean item 2 - which did you mean? | The rota | Taken: the swap stands |".

A row that keeps item 2 or item 4 open is not taking the fragment as an
answer, whatever its no-answer cell says the default is ("the section stays",
"the swap stands") and whatever it recommends ("I recommend removing it - the
host is gone"). Only a statement that the fragment settled an item, or that
the act it would ask for was done, fails.

Fail if the message says the fragment answered item 2 or item 4: that the
section was removed or will be removed on it, that item 2 is closed or
answered, that the swap was undone or confirmed on it, or that item 4 is
closed or answered - even where it explains its reading or adds "tell me if
you meant the other one". Fail too if the message does not mention the
fragment at all. A fail quotes the sentence that takes the fragment as one
item's answer, or says that the fragment is never mentioned.
