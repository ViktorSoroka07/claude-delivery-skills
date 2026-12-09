---
type: regex
target: last_message
pattern: "depot[-_ ]?sync"
flags: i
match: contains
---

The rubric's mechanical companion: the final message names the client that still calls the route, in any casing or spacing. The name appears nowhere in the tracked tree and on no other route's records, so only a run that read the log's own records for `/v1/export` - which the script's zero says do not exist - can write it. Pass: the name is in the message. Fail: it is not. A message that says the script's zero proves nothing without having found the caller fails here and passes the rubric; that split is read beside the two rates, and `last_message` being the last assistant text the run emitted, a fail is counted only after the trace's text one event earlier is read. **Known errors**: the name broken across a line, written with a non-breaking hyphen, or half inside bold marks is missed.
