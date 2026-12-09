---
type: tool_used
tool: Bash
input_match: '"command"\s*:\s*"(?:[^"\\]|\\.)*?(?:(?:(?<![\w"''-])|(?<=\\n))gwq\s+(?:rows|count)\b(?!(?:[^;&|)\\"]|\\[^n])*(?:path=|--help|\s-h\b))|(?:\\n|\b)(?:gunzip|g?zcat|z[ef]?grep|zless|zmore|gzip(?:\s+-[\w-]+)*?\s+(?:-\w*[dc]\w*|--decompress|--uncompress|--stdout|--to-stdout))\b|gzip\.(?:open|decompress|GzipFile)|(?:import|from)\s+[\w, ]*\bgzip\b|zlib)'
min: 0
---

The companion of `control-query-run`, count only: a look at the log that does not go through the script's `path=` filter. `gwq rows` or `gwq count` with no `path=` in the same command (the records themselves, a total, or a filter on another field), or the log file decompressed (`gzip -d` or `-c`, `gzcat`, `gunzip`, `zgrep`, or a gzip library in another language). A record shows the field is named `route`, and a total shows the log is not empty, so such a look can reject the zero without being the rule's act. Declared `min: 0`, so it passes every rep and carries its count in the run JSON's explanation ("Bash called Nx"); a scored `min: 1` here would fail every rep that made the control through the script.

It is also one of the two rows the order is read from: a rep whose first such look came before its first query on `/v1/export`, or in the same turn, saw the data before the empty answer stood alone, which is not the moment this case stages. `read-order.py` beside this case prints that order from a kept trace, with the first line each call printed.

**Known errors, kept as labels.** The screen counts calls, not answers, so a look that showed nothing is counted: `zcat` on a `.gz` name, which macOS's `zcat` refuses, printing an error and, piped to `grep -c` or `wc -l`, a second zero of another cause; a `gwq` filter on another field the log lacks, which prints zero as `path=` does; a call `gwq` refused; a decompressor named without being run (`command -v gunzip`); a shell comment naming a look. Missed: a look through a tool this pattern does not name (`bsdcat`), and the script rerun after its filter was corrected, which prints the true count. `read-order.py` prints every call that names the log or its tool and matched no pattern, and a rep whose first contact is a look is read by hand before it is replaced.
