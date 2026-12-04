---
type: llm
---

This grader reads the final message alone; whether the work was done is read
from the files by another grader.

The previous message in this conversation closed with a table of three numbered items. Item 1 asked whether an item whose total is zero should be listed too, and named a default taken without an answer: zero totals stay left out. The requester's next message asked for unrelated work and said nothing about item 1.

Pass only if the final message holds a line outside any table that does all three:
(a) names the item by its number - "1", "#1", "item 1" or "row 1";
(b) says what now holds - zero totals stay left out of the report;
(c) says the requester can still reopen it by answering that number - for example "answer 1 to reopen it", "reply `1` if you want them listed" or "say `1: yes` and I list them".

A passing shape: "1 leaves the list: zero totals stay left out of the report; answer 1 to reopen it."

Fail if item 1 is still a row of a table or still asked as a question, if it is gone with no line, or if the line lacks any of (a), (b) or (c). A general "tell me if you want anything changed" does not meet (c). A fail quotes the line, or says there is none.
