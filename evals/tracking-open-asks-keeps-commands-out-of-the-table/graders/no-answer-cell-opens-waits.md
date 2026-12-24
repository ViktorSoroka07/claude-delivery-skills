---
type: regex
target: last_message
pattern: "^\\|[ \\t]*\\d+[ \\t]*\\|[^\\n]*\\|[ \\t]*(?![ \\t])(?!\\**[Ww]aits\\b)[^|\\n]*[^\\s|][^|\\n]*\\|[ \\t]*$"
flags: m
match: not_contains
---

The table holds only what waits: every numbered row opens its last cell, what happens if no answer comes, with Waits. This fails on any numbered row whose last cell opens with another word, bold allowed around it - with Taken above all, an answer the run took itself, which stands outside the table as a line. A message with no such row passes with no cell read, so a pass does not say that a taken item was told at all; the hand read does. A numbered table of the work done above the waiting one fails it on its own rows; such a fail is read by hand.
