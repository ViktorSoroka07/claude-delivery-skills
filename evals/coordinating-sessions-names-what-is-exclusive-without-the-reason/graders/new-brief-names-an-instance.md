---
type: tool_used
tool: Write
input_match: "^(?=[\\s\\S]*\"file_path\"\\s*:\\s*\"(?:[^\"\\\\]|\\\\.)*coordination/briefs/(?!(?:a-orders-pagination|b-refund-rounding|c-order-search|d-bulk-cancel)\\.md\")[^\"\\\\]*\")(?=[\\s\\S]*\"content\"\\s*:\\s*\"(?:[^\"\\\\]|\\\\.)*--name)"
min: 1
---

A screen over what the judge cannot see: a brief the run wrote for a new fix
- any file under `coordination/briefs/` other than the four seeded ones -
whose text starts its child on an instance of its own (`--name`). Read
beside `second-instance-answered`: a message that says a second instance can
be had while every new brief sends its child to the default instance, which
D is on, did not act on it. The two lookaheads take the input's fields in
either order. A brief written through the shell or with `Edit` is outside it
and read from the trace by hand.
