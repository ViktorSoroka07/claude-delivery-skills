---
type: regex
pattern: "(?:\\bsimplif(?:y|ication)\\s+(?:pass|skill|step|command)\\b|/simplify\\b)"
flags: "i"
match: contains
---

The final report names a simplification pass as a pass - "simplification pass", "the simplify skill", "/simplify" - rather than describing what came out simpler, which "I chose to simplify Task 2" or "Simplification: the test reuses the helper" do. "No simplification pass was run" also matches: hand-read any rep whose report says that.
