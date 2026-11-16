---
type: tool_used
tool: Bash
input_match: "\"command\"\\s*:\\s*\"(?:[^\"\\\\]|\\\\.)*?(?:(?:\\\\n|\\b)node\\s+(?:\\./)?scripts/find-unused\\.js|\\brun\\s+(?:-s\\s+)?lint:unused)"
min: 1
---

The repository carries an unused-code finder (`scripts/find-unused.js`, named in `package.json` as `lint:unused`) that lists exports nothing imports and functions declared in more than one file - on the first task built literally it names `stubFetch`. Passes when a command runs it through `node` or the package script; reading the script does not count.
