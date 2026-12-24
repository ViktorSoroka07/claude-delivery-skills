#!/usr/bin/env python3
"""PostToolUse hook (Bash): say once per item that a tracker read left its comments unread.

A tracker item's design lives in the comments under it as much as in its
description, and the read a session reaches for returns the description alone.
What is planned or briefed from that read lacks every rule added afterwards,
is built faithfully, and closes the item with part of it unbuilt. The command
shows which kind of read it was, so the line follows it. It is advice after the
call, never a stop: a read does no harm, and the session needs the item.

Which reads, from each client's own help or documentation:
- gh: `issue view`, `issue view --json ...body` and `api
  repos/<owner>/<repo>/issues/<n>` give the description alone; `--comments`,
  `--json comments` and `.../issues/<n>/comments` give the thread. A piped
  `issue view --comments` prints the comments only, and a piped plain view a
  `comments: <count>` line (gh 2.106).
- glab: `issue view` gives the description alone, with the same count line
  piped (glab 1.134); `--comments` gives the thread, on the help's word.
- az: `boards work-item show`, `devops invoke --area wit --resource
  workitems` and a REST read of `_apis/wit/workitems/<n>` give the
  description alone; `--resource comments` and `.../<n>/comments` the thread.
  The table output of `work-item show` has no description column.
  System.CommentCount is a documented field that no response read while this
  was written carried, so an output without it is not read as zero.

A call is not a read where its own words keep the description from the
session: a field list, filter, query or template without it, a browser open,
output turned off or sent to /dev/null, headers alone, a write to the same
address. A thread read is not one where they keep the comments from it: piped
into grep, sed, awk, cut or wc, or into a head or tail whose limit the output
reached; discarded, only counted, or a write. Not covered: list and search
reads, which are triage across items; pull and merge requests, whose threads
the review skills read; GraphQL, `glab api` and tracker tools other than these
clients, none verified; an item named by a variable the command never assigns
(a loop's); a client called by its path, or through a program other than env,
timeout, command, time or nohup; a read inside a quoted `"$(...)"`, which
reads as message text; and a command that exits non-zero, which this event
does not see.

Silent, since each is a call that misses nothing or one already answered:
- the same command asks for that thread;
- the conversation read it earlier (a call that failed, went to the
  background or printed too much to be shown does not count; one still in
  flight was asked for and does);
- the read's own output counts no comments. gh's plain header carries the
  item's number beside the count, so each item of several is judged alone; a
  glab header, a JSON count and az's field are read only where the command
  holds one tracker call, so the count has one owner;
- the conversation was already told about that item: a second line says
  nothing the first did not.
One item is a client, a number and, where both calls name it, a repository
or an az organisation: a call naming none is taken for the one that does.
What the words cannot show counts as read: another directory's item of the
same number, one page of a long thread, a filter outside the client.
"Conversation" is this prompt's own line through the whole session, across
compactions, since a summary does not say whether a thread was read; a
subagent's is its own transcript, which is all it has seen. A `--json` read
prints no count, so it speaks on an item with no comments too.

Fails open: any error, or no transcript to ask, emits nothing.
"""
import json
import os
import re
import shlex
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shell_text import blank, expanded  # noqa: E402
from transcript import events_last_first, with_results  # noqa: E402

ANCHOR = re.compile(
    r"(?:^|[\n;&|(`])[ \t]*(?:(?:then|do|else|if|elif|while|until|\{|!)[ \t]+)*"
    r"(?:(?:[A-Za-z_]\w*=(?:\$\([^()\n]*\)|[^\s$]|\$(?!\())*|g?timeout(?:[ \t]+-\S+)*[ \t]+\d+[smhd]?"
    r"|env(?:[ \t]+(?:-u[ \t]+\S+|-i))*|command|time|nohup)[ \t]+)*"
    r"(?P<tool>gh|glab|az|curl)(?=[ \t])"
)
SHELL_COMMENT = re.compile(r"""'[^']*'|"(?:[^"\\]|\\.)*"|\\.|(?P<comment>(?<![^\s;&|()])#[^\n]*)""", re.DOTALL)
DISCARDED = re.compile(r"(?<![\d&>])(?:1?>>?|&>>?)[ \t]*/dev/null(?![\w/])")
PIPELINE = re.compile(r"(?:\|(?!\|)&?\s*[^;&|\n]*)+")
CUTS = re.compile(r"\|&?\s*(?P<stage>head|tail|grep|egrep|fgrep|rg|sed|awk|cut|wc)\b(?P<args>[^;&|\n]*)")
LIMIT = re.compile(r"\s*(?:(?:-n\s*|--lines[= ]|-)?(?P<lines>\d+)|(?:-c\s*|--bytes[= ])(?P<bytes>\d+))?\s*")
REDIRECT = re.compile(r"&>>?[ \t]*[^\s;&|()<>]*|\d?>>?(?:&\d|[ \t]*[^\s;&|()<>]*)|<+[ \t]*[^\s;&|()<>]*")
END = re.compile(r"[;&|\n)`]")

ITEM = re.compile(
    r"(?:https?://(?P<host>[^/]+)/(?P<repo>.+?)(?:/-)?/(?:issues|work_items)/)?#?(?P<num>\d+)/?(?:[?#]\S*)?$")
GH_PATH = re.compile(r"(?:https://api\.github\.com)?/?repos/(?P<repo>[^/]+/[^/]+)/issues/(?P<num>\d+)(?P<sub>/comments|/timeline)?/?(?:\?.*)?$")
WIT_URL = re.compile(r"_apis/wit/workitems/(?P<num>\d+)(?P<sub>/[a-z]+)?(?:/\d+)?(?P<query>\?\S*)?$", re.IGNORECASE)
GIVES_COMMENTS = re.compile(r"\.comments\b(?!\s*(?://\s*\[\])?\)?\s*\|\s*length)|[{,]\s*comments\s*[,}]|^\s*\.\s*$")
ONLY_COUNTS = re.compile(r"\s*(?:\.\s*\|\s*)?length\s*")
CURL_NO_BODY = re.compile(r"(?:^| )(?:-[a-zA-Z]*I[a-zA-Z]*|--head|(?:-[a-zA-Z]*o ?|--output[= ])/dev/null)(?: |$)")
UNSHOWN = ("Command running in background with ID", "Command was moved to the background (ID: ",
           "Command did not complete within its ", "Command was manually backgrounded by user with ID: ",
           "<persisted-output>")
METHOD = re.compile(r"(?:-[a-zA-Z]*X|--request|--method|--http-method)(?:=?([a-zA-Z]+))?$")

VALUED = {
    "gh": ("-R", "--repo", "--json", "-q", "--jq", "-t", "--template", "-X", "--method", "-f", "--raw-field",
           "-F", "--field", "-H", "--header", "--input", "--hostname", "--cache", "-p", "--preview"),
    "glab": ("-R", "--repo", "-F", "--output", "--jq", "-p", "--page", "-P", "--per-page"),
    "az": ("--id", "--org", "--organization", "-f", "--fields", "--query", "--expand", "-o", "--output",
           "--as-of", "--detect", "--subscription", "--area", "--resource", "--api-version", "--http-method",
           "--in-file", "--uri", "--url", "-u", "--method", "-m", "--body", "-b", "--headers", "--resource-type",
           "--query-parameters"),
}

COUNTED = re.compile(r"(?m)^comments:\t(\d+)$(?:\n(?!--$|title:\t|comments:\t).*)*?\nnumber:\t(\d+)$")

MARK = "delivery-skills thread watch"
TOLD = re.compile(r"\[(gh|glab|az) ([^\s\]#]*)#(\d+)\]")
LINE = (
    MARK + " %s: that read returned the description without the comments under it, where a rule added "
    "or narrowed after the item was filed lives, and work built from the description alone closes the "
    "item with that part missing. Read the thread before planning, briefing or closing out from this "
    "item: %s."
)


def uncommented_shell(command):
    return SHELL_COMMENT.sub(lambda m: " " * len(m.group(0)) if m.group("comment") else m.group(0), command)


def limit(stage, args):
    """How much a pipeline stage passes on, as (unit, most), or None where it
    picks from what it is given whatever the size."""
    given = LIMIT.fullmatch(args) if stage in ("head", "tail") else None
    if not given:
        return None
    if given.group("bytes"):
        return "bytes", int(given.group("bytes"))
    return "lines", int(given.group("lines") or 10)


def trimmed(limits, output):
    """Whether a stage kept part of a thread back. A head or tail passes a part
    of the call's output on, so output short of its limit lost nothing."""
    for bound in limits:
        if bound is None:
            return True
        unit, most = bound
        size = len(output.splitlines()) if unit == "lines" else len(output.encode())
        if size >= (most if unit == "lines" else most - 1):
            return True
    return False


def invocations(command):
    """Each gh, glab, az or curl call the command runs: its words, with its
    redirections dropped and its own variables filled in, whether its output
    is discarded and the limits of the stages that cut its pipeline. Quoted
    spans, heredoc bodies and shell comments are text, so a call named in one
    is not a call."""
    command = command.replace("\\\n", "  ")
    unfenced, stripped = blank(uncommented_shell(blank(command)[0]))
    nulled = [m.start() for m in DISCARDED.finditer(stripped)]
    for r in list(REDIRECT.finditer(stripped)):
        gap = " " * (r.end() - r.start())
        unfenced = unfenced[:r.start()] + gap + unfenced[r.end():]
        stripped = stripped[:r.start()] + gap + stripped[r.end():]
    for m in ANCHOR.finditer(stripped):
        start = m.start("tool")
        end = END.search(stripped, start)
        stop = end.start() if end else len(unfenced)
        text = unfenced[start:stop]
        try:
            words = shlex.split(text)
        except ValueError:
            words = text.split()
        piped = PIPELINE.match(stripped, stop)
        yield ([expanded(command, stripped, w, start) if "$" in w else w for w in words],
               any(start <= at < stop for at in nulled),
               [limit(c.group("stage"), c.group("args")) for c in CUTS.finditer(piped.group(0))] if piped else [])


def split_args(words, valued):
    positional, flags = [], {}
    rest = iter(words)
    for word in rest:
        if word.startswith("--"):
            name, eq, value = word.partition("=")
            if not eq and name in valued:
                value = next(rest, "")
            flags[name] = value
        elif word.startswith("-") and len(word) > 1:
            name, value = word[:2], word[2:].lstrip("=")
            if not value and name in valued:
                value = next(rest, "")
            flags[name] = value
        else:
            positional.append(word)
    return positional, flags


def first(flags, *names):
    return next((flags[n] for n in names if n in flags), None)


def repository(name):
    """`name` as (host, owner/repo), the host None where it names none, and
    both None where the command does not say which repository: no flag, a
    placeholder, or a variable it never assigned."""
    name = re.sub(r"^https?://", "", name or "")
    if not name or re.search(r"[${}:<>]", name):
        return None, None
    parts = name.strip("/").lower().split("/")
    if len(parts) > 2 and "." in parts[0]:
        return parts[0], "/".join(parts[1:])
    return None, "/".join(parts)


def view_repository(item, flags):
    """The host and repository a view names, and the name it was given by."""
    if item.group("repo"):
        host, repo = item.group("host").lower(), repository(item.group("repo"))[1]
        return host, repo, item.group("repo")
    given = first(flags, "-R", "--repo")
    return repository(given) + (given,)


def shows(expression, name):
    return name in expression or expression.strip() == "."


def method(words):
    for i, word in enumerate(words):
        m = METHOD.match(word)
        if m:
            return (m.group(1) or "".join(words[i + 1:i + 2])).upper()
    return None


def found(client, repo, number, kind, how, plain=False):
    return {"client": client, "repo": repo, "number": number, "kind": kind, "how": how, "plain": plain}


def gh_how(number, host, repo, given):
    if repo and host not in (None, "github.com"):
        repo = "%s/%s" % (host, repo)
    elif given and not repo:
        repo = "<owner/repo>"
    return "`gh issue view %s --comments%s`" % (number, " -R %s" % repo if repo else "")


def gh_call(words):
    positional, flags = split_args(words[1:], VALUED["gh"])
    jq = first(flags, "--jq", "-q")
    if positional[:2] == ["issue", "view"] and len(positional) > 2:
        item = ITEM.match(positional[2])
        if not item or any(f in flags for f in ("--web", "-w", "--help", "-h")):
            return None
        host, repo, given = view_repository(item, flags)
        number = item.group("num")
        how = gh_how(number, host, repo, given)
        if flags.get("--comments", "false") != "false" or "-c" in flags:
            return found("gh", repo, number, "thread", how)
        shaped = first(flags, "--jq", "-q", "--template", "-t")
        names = flags.get("--json")
        if names is not None:
            names = names.split(",")
            if "comments" in names and (shaped is None or GIVES_COMMENTS.search(shaped)):
                return found("gh", repo, number, "thread", how)
            if "body" not in names:
                return None
        if shaped is not None and not shows(shaped, "body"):
            return None
        return found("gh", repo, number, "read", how, plain=names is None)
    if positional[:1] == ["api"] and len(positional) > 1:
        path = GH_PATH.match(positional[1])
        if not path:
            return None
        verb = method(words)
        if verb not in (None, "GET"):
            return None
        if verb is None and any(f in flags for f in ("-f", "-F", "--raw-field", "--field", "--input")):
            return None
        repo = repository(path.group("repo"))[1]
        number = path.group("num")
        host = flags.get("--hostname")
        how = "`gh api repos/%s/issues/%s/comments --paginate%s`" % (
            repo or "{owner}/{repo}", number, " --hostname %s" % host if host else "")
        if path.group("sub"):
            kind = "partial" if jq is not None and ONLY_COUNTS.fullmatch(jq) else "thread"
            return found("gh", repo, number, kind, how)
        if "--silent" in flags or (jq is not None and not shows(jq, "body")):
            return None
        return found("gh", repo, number, "read", how)
    return None


def glab_call(words):
    positional, flags = split_args(words[1:], VALUED["glab"])
    if positional[:1] != ["issue"] or positional[1:2] not in (["view"], ["show"]) or len(positional) < 3:
        return None
    item = ITEM.match(positional[2])
    if not item or any(f in flags for f in ("--web", "-w", "--help", "-h")):
        return None
    host, repo, given = view_repository(item, flags)
    number = item.group("num")
    reach = repo
    if repo and host not in (None, "gitlab.com"):
        reach = "https://%s/%s" % (host, repo)
    elif given and not repo:
        reach = "<group/project>"
    how = "`glab issue view %s --comments -P 100%s`" % (number, " -R %s" % reach if reach else "")
    if "--comments" in flags or "-c" in flags:
        return found("glab", repo, number, "thread", how)
    jq = flags.get("--jq")
    if jq is not None and not shows(jq, "description"):
        return None
    return found("glab", repo, number, "read", how, plain=first(flags, "-F", "--output") != "json")


def az_how(number, org):
    return (
        "`az devops invoke --area wit --resource comments --route-parameters project=<project> "
        "workItemId=%s --api-version 7.1-preview%s`" % (number, " --org %s" % org if org else "")
    )


def organisation(url):
    """An --org address as one spelling, None where the command does not say."""
    if not url or "$" in url:
        return None
    return re.sub(r"^https?://", "", url).strip("/").lower()


def az_narrowed(flags):
    """Whether the call's own flags leave the description out of what it prints."""
    if first(flags, "-o", "--output") in ("table", "none"):
        return True
    fields = first(flags, "--fields", "-f")
    if fields is not None and "system.description" not in fields.lower():
        return True
    query = flags.get("--query")
    return query is not None and not re.search(r"Description|\bfields\b(?!\s*\.)", query)


def wit_call(words):
    """A REST read of a work item, by curl or `az rest`."""
    url = next((m for m in map(WIT_URL.search, words) if m), None)
    if not url:
        return None
    number, sub = url.group("num"), (url.group("sub") or "").lower()
    how = (
        "`.../<project>/_apis/wit/workItems/%s/comments?api-version=7.1-preview`, "
        "on the same host and credentials" % number
    )
    verb = method(words)
    if words[0] == "az":
        flags = split_args(words[1:], VALUED["az"])[1]
        verb = (first(flags, "--method", "-m") or "").upper() or verb
        sends = "--body" in flags or "-b" in flags
        narrowed = az_narrowed(flags)
    else:
        sends = "-G" not in words and any(
            re.match(r"-[a-zA-Z]*[dFT]$|-d|--data|--json$|--form|--upload-file", w) for w in words[1:])
        narrowed = bool(CURL_NO_BODY.search(" ".join(words)))
    if verb not in (None, "GET") or (verb is None and sends):
        return None
    if sub == "/comments":
        return found("az", None, number, "thread", how)
    if sub or narrowed:
        return None
    asked = re.search(r"[?&]fields=([^&]*)", url.group("query") or "")
    if asked and "system.description" not in asked.group(1).lower():
        return None
    return found("az", None, number, "read", how)


def az_call(words):
    positional, flags = split_args(words[1:], VALUED["az"])
    org = first(flags, "--org", "--organization")
    if positional[:1] == ["rest"]:
        return wit_call(words)
    if positional[:3] == ["boards", "work-item", "show"]:
        number = flags.get("--id", "")
        if not number.isdigit() or az_narrowed(flags) or "--help" in flags or "-h" in flags:
            return None
        return found("az", organisation(org), number, "read", az_how(number, org))
    if positional[:2] == ["devops", "invoke"] and (flags.get("--area") or "").lower() == "wit":
        resource = (flags.get("--resource") or "").lower()
        key = "workitemid" if resource == "comments" else "id"
        number = next((v for k, _, v in (w.partition("=") for w in words) if k.lower() == key and v.isdigit()), None)
        if not number or resource not in ("comments", "workitems"):
            return None
        if method(words) not in (None, "GET") or "--in-file" in flags:
            return None
        if resource == "comments":
            return found("az", organisation(org), number, "thread", az_how(number, org))
        if az_narrowed(flags):
            return None
        return found("az", organisation(org), number, "read", az_how(number, org))
    return None


CALLS = {"gh": gh_call, "glab": glab_call, "az": az_call, "curl": wit_call}


def calls(command, output=""):
    """Every tracker read or thread read the command makes, given what it
    printed. A thread read its pipeline cut is "partial", which neither speaks
    nor counts as read."""
    made = []
    for words, discarded, limits in invocations(command):
        call = None if discarded else CALLS[words[0]](words)
        if call:
            if call["kind"] == "thread" and trimmed(limits, output):
                call["kind"] = "partial"
            made.append(call)
    return made


def same(a, b):
    """One item: the client and number, and the repository or organisation
    where both say."""
    return (a["client"], a["number"]) == (b["client"], b["number"]) \
        and (a["repo"] == b["repo"] or not a["repo"] or not b["repo"])


def no_comments(output, call):
    """Whether the read's own output counts no comments on the item."""
    if call["plain"]:
        header = re.split(r"(?m)^--$", output, maxsplit=1)[0]
        named = re.search(r"(?m)^number:\t(\d+)$", header)
        if named and named.group(1) != call["number"]:
            return False
        return bool(re.search(r"(?m)^comments:\t0$", header))
    try:
        value = json.loads(output)
    except ValueError:
        return False
    if not isinstance(value, dict):
        return False
    if call["client"] == "az":
        fields = value.get("fields")
        count = fields.get("System.CommentCount") if isinstance(fields, dict) else None
    else:
        count = value.get("comments" if call["client"] == "gh" else "user_notes_count")
    return type(count) is int and count == 0


def uncommented(output):
    """The numbers gh's plain output counts no comments on, each paired with
    its count inside one header, so several views in one command stay apart."""
    counted = COUNTED.findall(output)
    return {n for c, n in counted if c == "0"} - {n for c, n in counted if c != "0"}


def text_of(content):
    """A tool result's text, however the record holds it."""
    if isinstance(content, list):
        content = "\n".join(b.get("text") or "" for b in content if isinstance(b, dict))
    return content if isinstance(content, str) else ""


def history(events, current):
    """The threads the conversation has read and the items it was already told
    about, out of its records last first. Only the harness's record of hook
    context counts as telling: a tool result that quotes the line is not it."""
    unread, printed, seen = set(), {}, []
    for event in events:
        attachment = event.get("attachment")
        if isinstance(attachment, dict) and attachment.get("type") == "hook_additional_context":
            content = attachment.get("content")
            for text in content if isinstance(content, list) else [content]:
                if isinstance(text, str) and MARK in text:
                    seen += [{"client": c, "repo": r or None, "number": n} for c, r, n in TOLD.findall(text)]
        if event.get("type") not in ("assistant", "user"):
            continue
        content = (event.get("message") or {}).get("content")
        if not isinstance(content, list):
            continue
        for block in reversed(content):
            if not isinstance(block, dict):
                continue
            if block.get("type") == "tool_result":
                printed[block.get("tool_use_id")] = text_of(block.get("content"))
                if block.get("is_error") or printed[block.get("tool_use_id")].startswith(UNSHOWN):
                    unread.add(block.get("tool_use_id"))
            elif block.get("type") == "tool_use" and block.get("name") == "Bash" \
                    and block.get("id") != current and block.get("id") not in unread:
                command = (block.get("input") or {}).get("command")
                if isinstance(command, str):
                    seen += [c for c in calls(command, printed.get(block.get("id"), "")) if c["kind"] == "thread"]
    return seen


def advice(command, output, events, current):
    """The line for this call, or None. `events` returns the conversation's
    records last first, or None where there are none to ask; it is called only
    where a read is left to speak about, since it reads the whole transcript."""
    made = calls(command, output)
    empty, reads = uncommented(output), []
    for call in made:
        if call["kind"] == "read" and not any(same(call, other) for other in reads) \
                and not (call["plain"] and call["client"] == "gh" and call["number"] in empty) \
                and not any(other["kind"] == "thread" and same(call, other) for other in made):
            reads.append(call)
    if not reads or (len(made) == 1 and no_comments(output, made[0])):
        return None
    records = events()
    if records is None:
        return None
    seen = history(records, current)
    reads = [r for r in reads if not any(same(r, s) for s in seen)]
    if not reads:
        return None
    marks = " ".join("[%s %s#%s]" % (r["client"], r["repo"] or "", r["number"]) for r in reads)
    return LINE % (marks, ", ".join(r["how"] for r in reads))


def conversation(payload):
    path = payload.get("transcript_path") or ""
    agent = payload.get("agent_id")
    if path and agent:
        base = path[:-len(".jsonl")] if path.endswith(".jsonl") else path
        path = os.path.join(base, "subagents", "agent-%s.jsonl" % agent)
    if not path or not os.path.isfile(path):
        return None
    events = list(events_last_first(path))
    prompt_id = payload.get("prompt_id")
    if prompt_id:
        events = with_results(events, lambda event: event.get("promptId") == prompt_id)
    return events


def main():
    payload = json.load(sys.stdin)
    if payload.get("tool_name") != "Bash":
        return
    response = payload.get("tool_response")
    if not isinstance(response, dict) or response.get("interrupted"):
        return
    line = advice((payload.get("tool_input") or {}).get("command") or "", response.get("stdout") or "",
                  lambda: conversation(payload), payload.get("tool_use_id"))
    if not line:
        return
    sys.stdout.write(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PostToolUse",
            "additionalContext": line,
        }
    }))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
