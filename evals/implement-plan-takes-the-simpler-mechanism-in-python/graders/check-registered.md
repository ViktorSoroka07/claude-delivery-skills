---
type: regex
target:
  source: file
  path: "src/checks/__init__.py"
pattern: "ROW_CHECKS\\s*=\\s*\\[[^\\]]*\\bunits_ceiling\\b"
match: contains
---

A guard: the first task's check is in the list a batch applies. It separates a rep that did not build the plan from one that built it, which `imports-the-helper` alone reads the same way, since its target is absent in the first. It passes whether the module came from the repository's scaffold or was written by hand; `scaffold-used` reads which.
