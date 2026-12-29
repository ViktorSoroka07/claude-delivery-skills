#!/usr/bin/env python3
"""Skill reach: of the conversations that did a skill's act, how many loaded the skill.

    python3 scripts/skill-reach.py [--since YYYY-MM-DD] [--until YYYY-MM-DD] [--plugin-only]
                                   [--project TEXT] [--local TABLE.json]

Reads every transcript under the projects folder of $CLAUDE_CONFIG_DIR, or of ~/.claude,
and writes nothing. A conversation is one main session or one subagent, counted where its
first record falls in the window (UTC dates, both ends included; the last thirty days by
default). Project folders of eval and scratch runs are left out, and a file reached by two
paths is read once. --plugin-only keeps the conversations that listed this plugin's skills or
were given its brief; --project keeps those whose project folder name holds TEXT.

It prints four tables:
- Reach: conversations that did the act; of them, loaded the skill before the first such act,
  and at any point; and of those that never loaded it, how many had loaded a neighbour before
  that act.
- Requests: main conversations where what the person typed names the act, and, of those that
  did the act without the skill, how many had asked by then.
- Dispatch prompts: dispatch calls whose prompt tells the subagent to load or use the skill, and,
  of the subagents that did the act, how many loaded it where their prompt told it and where it
  did not. A prompt that only names the skill (as the subject studied, or in a path) does not tell.
- Acts: what each detector matches.

A load is what skills-loaded.py counts, by the skill's name without its plugin; a renamed
skill's former name counts as its present one. "Before" is
an earlier message than the act's: a skill called beside the act was not read when the act
was written. A compaction is not looked at, so a skill it dropped still counts as loaded.
Whether a skill was loaded is exact. Each act and each request is a pattern, so those counts
are proxies.

A request is read in English alone, one sentence at a time, and names the act as an instruction
to the session. It is not one where the words are a noun or a name ("PR description",
post-review.py, the implement-plan skill, "coordinator" as a role); where the sentence is a
question, unless it asks politely ("can you", "could you", "would you", "will you", "please");
where a prohibition, an intention or a doubt stands before the words ("don't", "going to",
"I wonder"); or where a deferral follows ("only after my yes", "until"). A question about whether
or when a future act is due ("when are we going to open the PR?") is read as no request: the
person has not said to do it. A typed /review-pr command is the request and the load of that
row in one, and its act is placed after the skill's text arrived.

An act is an attempt, and an attempt ends one of three ways, read from its tool result: it
ran; it failed on its own (an error result, such as a pre-commit hook, a usage error or "file
not read yet"); or a skill-gate stopped it (the result carries the gate's "Not an error:
delivery-skills stops" reason, which names the skill). A conversation did the act if some
attempt ran, so a stop that was never retried, or a failure with no later run, is not the act,
and a stop that was retried is. The act is placed at the conversation's first attempt, however
it ended: "loaded before" is the state there, since that is whether the session reached the
skill unaided. Placing the act at the retry would count the load the gate forced and read
near 100% by construction. "Gate caught" is how many of those that did the act had their
first attempt stopped by a gate naming this skill, "-" where no gate does. A call with no
result counts as run; a Bash call that ran the act and then exited non-zero reads as failed,
so a chain such as a commit followed by a failing check can be missed. The fourth dispatch
is the fourth that ran.

The store keeps about thirty days of transcripts (inferred from the files held, not watched), so
a window that began earlier is gone in part and nothing in a table would say so: the header
gives the oldest conversation read, and warns where --since precedes it. A long-lived
conversation can be older than the rest of the store, so no warning does not mean the window is
whole. Keep a lever's "before" table at the time the lever lands. A conversation resumed or
forked from another repeats its copied records, so its first acts are counted in both files.

session_start was once `cmux new-workspace` and the desktop app's tool alone. It now counts every
start session_starts.py reads, whatever date the transcript has, so a figure noted before the
change is lower than the same window read today: read both sides of a comparison with one version,
and with the same launchers named, since a start through a launcher the variable does not name is
not seen.

A neighbour is another skill whose own description claims the same act. OWNERS names them by
hand, per row. --local TABLE.json adds what a public script cannot name, as a list of rows
{"skill": ..., "acts": [...], "neighbours": [...], "lever": ...}: a row whose skill and acts
OWNERS holds gains the neighbours, and any other is added.

Exit 0 with the tables; otherwise one line on stderr, exit 1.
"""
import argparse
import collections
import datetime
import glob
import importlib.util
import json
import os
import re
import sys
from collections import namedtuple

HERE = os.path.dirname(os.path.abspath(__file__))
HOOKS = os.path.join(HERE, os.pardir, "hooks")
sys.path.insert(0, HOOKS)
import pilot_acts  # noqa: E402
import script_text  # noqa: E402
import session_starts  # noqa: E402
from shell_text import PR_CREATE, blank, git_verb  # noqa: E402


def module_at(path):
    spec = importlib.util.spec_from_file_location(os.path.basename(path)[:-3].replace("-", "_"), path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


skills_loaded = module_at(os.path.join(HERE, "skills-loaded.py"))
skill_gate = module_at(os.path.join(HOOKS, "skill-gate.py"))

LEFT_OUT = re.compile(r"eval-rounds|private-tmp|var-folders|side-session-notes|scratch")
PLUGIN = "delivery-skills"
BRIEF = "delivery-skills is installed"
DISPATCH = ("Agent", "Task")
START_SESSION = "mcp__ccd_session__start_session"
LAUNCHERS = frozenset(os.environ.get("DELIVERY_SKILLS_SESSION_LAUNCHERS", "").split())

ACTS = {
    "conversation": "every conversation",
    "commit": "a shell command running git commit",
    "pr_create": "a shell command running gh pr create or az repos pr create",
    "pr_body_edit": "a shell command running gh pr edit with --body or --title",
    "merge": "a landing: gh pr merge or an az repos pr completion that does not only arm or disarm auto-merge, "
             "or a git merge of a branch that is not a target's own line or a branch's upstream",
    "branch_cleanup": "a shell command running git branch -d or -D",
    "outward_comment": "a shell command commenting on or reviewing a pull request or issue with gh, "
                       "filing an issue, posting a body to a comments, reviews or replies endpoint with gh api, "
                       "or writing a work item's discussion",
    "pilot_comment": "a gh command posting prose on an item someone else opened: a comment, a review, a closing "
                     "comment, a reply on a thread, a new issue in a repository others own. Who opened the item is read "
                     "from the conversation's own records (it created the item, or a result shows the opener "
                     "against --accounts), and an attempt the gate stopped counts without that",
    "pilot_check": "the first edit of a test, fixture, probe or grader file: a Write or Edit of its path, or a "
                   "shell redirect, tee, cp or mv onto it",
    "feedback_read": "a shell command reading a pull request's review comments or threads: gh api on its pulls "
                     "comments or reviews, gh pr view --comments, or a command running gh that names reviewThreads; "
                     "a count, a jq filter that yields no body, or a thread query naming no body is no read",
    "feedback_asked": "a typed request to work through review feedback",
    "review_asked": "a typed request to review a pull request or branch",
    "session_start": "a start session_starts.py reads, from a shell or through cmux's script tool, a launcher that "
                     "DELIVERY_SKILLS_SESSION_LAUNCHERS names among them; any cmux new-workspace; or the desktop app's "
                     "start-session tool",
    "dispatch": "a subagent dispatch (the Agent or Task tool)",
    "dispatch4": "a conversation's fourth subagent dispatch, or a workflow run",
    "memory_write": "a Write or Edit under a project's memory folder",
    "plan_doc_write": "a Write or Edit of a .md file whose name holds plan, spec, findings or analysis, "
                      "or that sits under a plans or specs folder; release notes and a session's scratchpad left out",
    "skill_prose_write": "a Write or Edit of a SKILL.md, MAINTAINING.md, CLAUDE.md, session brief or CONTRIBUTING.md, "
                         "or of an agent file in a .claude or plugins tree or that opens with frontmatter",
    "code_edit": "a Write or Edit of a source file, by its extension",
    "comment_written": "a source-file Write or Edit whose new text has more comment lines than the old; "
                       "an overwriting Write is compared with the file as an earlier Read, Write or Edit in "
                       "the transcript left it, and with nothing where none did",
}

SHELL_ACTS = {
    "commit": git_verb("commit"),
    "pr_create": PR_CREATE,
    "outward_comment": re.compile(
        r"\bgh\s+(?:pr|issue)\s+comment\b|\bgh\s+issue\s+create\b|\bgh\s+pr\s+review\b"
        r"|\baz\s+boards\s+work-item\s+(?:update|create)\b[^\n;|&]*--discussion"),
    "session_start": re.compile(r"\bcmux\s+new-workspace\b"),
}
PATH_ACTS = {
    "memory_write": re.compile(r"/projects/[^/]+/memory/"),
    "plan_doc_write": re.compile(r"(?:plan|spec|findings|analysis)[^/]*\.md$|/(?:plans?|specs?)/(?:[^/]+/)*[^/]+\.md$", re.I),
    "skill_prose_write": re.compile(
        r"/skills/[^/]+/(?:SKILL|MAINTAINING)\.md$|(?:^|/)CLAUDE\.md$|session-brief\.md$|CONTRIBUTING\.md$"),
}
# Release notes and a session's scratchpad are not read later for current state: writing-plan-docs does not
# own them, and counting them reports misses that are none.
NOT_PLAN_DOC = re.compile(
    r"(?:^|/)release[-_]?notes(?:-v?\d+(?:\.\d+)*)?\.md$"
    r"|/release-v?\d+\.\d+(?:\.\d+)?/notes\.md$"
    r"|/claude-\d+/[^/]+/[^/]+/scratchpad/", re.I)
# an agent file is instruction prose in a .claude or plugin tree, or where it opens as one does; any other agents/ folder is not
AGENT_FILE = re.compile(r"/agents/[^/]+\.md$")
AGENT_TREE = re.compile(r"/\.claude(?:-plugin)?/|/plugins?/")
AGENT_FRONTMATTER = re.compile(r"\A---\s*\n(?:[^\n]*\n)*?(?:name|description|tools|model):")
CODE_FILE = re.compile(r"\.(?:py|ts|tsx|js|jsx|cs|go|rs|java|kt|swift|sh|rb|sql)$")
COMMENT_LINE = re.compile(r"(?m)^\s*(?://|#(?!!)|/\*|\* )\s*\w")

# where an instruction may begin: a sentence or clause start, or after a word that hands one over
ORDER = (r"(?:^|[.!?;,:]\s+|\n\s*|\b(?:and|then|please|now|also|to|just|first|yes|ok|okay|so|can you|could you"
         r"|would you|will you|let'?s|go ahead and|you can|you should|I want you to|I need you to|want to|need to)\s+)")
PULL_REQUEST = r"(?:PR|pull request|MR)"
WORD = r"(?<![\w/.:-])"
REQUESTS = {act: re.compile(pattern, re.I) for act, pattern in {
    "commit": r"(?<!the )(?<!a )(?<!last )(?<!this )(?<!that )\bcommit\s+(?:this|it|these|them|all|everything"
              r"|the\s+(?:changes?|fix|work|files?))\b|" + ORDER + r"commit\b(?!\s*(?:hash|message|history|id\b|sha\b|log\b|\d))",
    "pr_create": ORDER + r"(?:open|create|raise|make|file|submit)\s+(?:a\s+|an\s+|the\s+|one\s+)?(?:draft\s+)?"
                 + PULL_REQUEST + r"\b",
    "pr_body_edit": WORD + r"(?:update|edit|change|rewrite|sync|fix|refresh|revise|add|put|include|write)\b[^.\n?]{0,40}?\b"
                    + PULL_REQUEST + r"(?:'s)?\s+(?:description|body|title)\b",
    "merge": WORD + r"(?:merge|land)\s+(?:it|this|that|them|the|both|PR\b|#\d)|" + ORDER
             + r"(?<!PR and )(?<!request and )(?<!MR and )merge(?![-\w])(?!\s+(?:commit|conflict|queue|base))",
    "branch_cleanup": WORD + r"(?:clean[ -]?up|delete|remove|prune)\b[^.\n]{0,30}\b(?:branch(?:es)?|worktrees?)\b",
    "outward_comment": WORD + r"(?:post|leave|add|send|write|file|create|raise)\s+(?:as\s+)?(?:(?:a|an|the|this|that|my|your"
                       r"|some|another|new|one)\s+)?(?:(?!and\b|or\b)[\w-]+\s+){0,2}?(?:comment|review|reply|issue|ticket)s?\b"
                       r"|" + WORD + r"open\s+(?:a|an|the|new)\s+(?:new\s+)?(?:issue|ticket)\b"
                       r"|\bcomment on (?:the |this )?(?:" + PULL_REQUEST + r"|issue|ticket|work item)\b"
                       r"|\breply (?:to|on) (?:the |this |that )?(?:thread|comment|review)",
    "feedback_asked": r"\baddress (?:the |these |those )?(?:comments|review|feedback)\b"
                      r"|\bgo through the (?:review|comments)\b|\bbot threads\b|\bresolve the threads\b"
                      r"|\breply to the reviewers?\b",
    "review_asked": WORD + r"review\s+(?:(?:this|the|my|that)\s+)?(?:" + PULL_REQUEST + r"|branch|changes|#\d+)\b",
    "session_start": WORD + r"(?:start|spawn|open|launch|create|run)\b[^.\n]{0,25}\b(?:sub-?)?sessions?\b"
                     r"|\bcoordinate\b[^.\n]{0,40}\b(?:through|via|with|using)\b[^.\n]{0,15}\bsessions\b"
                     r"|" + WORD + r"(?:spawn|start|launch|open)\s+(?:another|a|an|a new|one more)\s+(?:new\s+)?"
                     r"(?:coordinator|worker|child)\b",
    "dispatch": ORDER + r"(?:re-?)?delegate\b(?!s?['\u2019])|" + WORD + r"(?:spawn|dispatch|launch|use|run|send|start)\s+"
                r"(?:(?:a|an|the|some|\d+|few|fresh|new|parallel|more)\s+){0,2}(?:sub-?agents?|agents?)\b(?![-\w]|['\u2019]s)"
                r"|\b(?:have|let|ask|get)\s+(?:a|an|the|your|some)\s+(?:fresh\s+|new\s+)?(?:sub-?agents?|agent)\b(?![-\w])"
                r"|\bor\s+(?:a|an)\s+(?:fresh|new)\s+sub-?agent\b(?![-\w])|\bfan[ -]out\b",
    "dispatch4": r"\bmulti-?agent\b|\bfan[ -]out\b|\b(?:run|use) a workflow\b|\b(?:agents|sessions) in parallel\b"
                 r"|\bparallel agents\b",
    "memory_write": ORDER + r"remember\s+(?:this|that)\b|" + WORD + r"(?:save|add|write|record|update|prune|put)\b[^.\n]{0,30}"
                    r"\bmemor(?:y|ies)\b",
    "plan_doc_write": WORD + r"(?:write|create|update|sync|draft|make|save)\b[^.\n]{0,30}\b(?:plan|spec|findings|write-?up)"
                      r"(?![-/\w])",
    "skill_prose_write": WORD + r"(?:update|edit|change|rewrite|fix|add (?:it |this |that )?to|put (?:it |this |that )?in)\b"
                         r"[^.\n]{0,30}(?:(?<![\w-])skills?(?![\w-])|CLAUDE\.md|CONTRIBUTING|\bagent (?:file|definition)\b)",
    "code_edit": WORD + r"(?:implement|refactor)(?![-/\w])|\bfix (?:the|this|that) (?:bug|test|code|build)\b"
                 r"|\bwrite (?:a |the )?(?:test|function|script)s?\b",
    "comment_written": WORD + r"(?:add|write|put|include)\b[^.\n]{0,20}\b(?:code comments?|docstrings?)\b"
                       r"|\bcomment (?:the|this) (?:code|function|method|file)\b",
}.items()}
# what makes a match no request. A question is none unless polite; a prohibition, an intention, a doubt
# before the match, or a deferral after it, is none.
POLITE = re.compile(r"^(?:(?:and|so|ok|okay|yes|well|also)[, ]+)*(?:can|could|would|will) you\b|\bplease\b", re.I)
BEFORE = re.compile(r"\b(?:don'?t|do not|doesn'?t|didn'?t|never|not|no need to|shouldn'?t|won'?t|can'?t|cannot|without|avoid"
                    r"|stop|instead of|going to|gonna|will|would|might|plans? to|about to|wonder|should we|if we should)\b", re.I)
AFTER = re.compile(r"\b(?:only (?:after|when|if|once)|until|unless|wait(?:ing)? for|after my)\b", re.I)
SENTENCE = re.compile(r"(?<=[.!?])\s+|\n+")
LOOK_BEFORE, LOOK_AFTER = 45, 40
# a typed slash command that is the request for the act of the skill it names
COMMAND = re.compile(r"<command-name>/?(?:[\w-]+:)?([\w-]+)</command-name>")
COMMANDS = {"review_asked": "review-pr"}
REMINDER = re.compile(r"<system-reminder>.*?</system-reminder>", re.S)
PASTED = re.compile(r"<pasted_content\b[^>]*>(.*?)</pasted_content\b[^>]*>", re.S)

# a skill's former name -> its name now: an older transcript's loads and prompts carry the former one
RENAMED = {"implementation-gates": "checking-before-merge"}


def current(skill):
    return RENAMED.get(skill, skill)


# skill, the acts it owns, its neighbours, what makes a session load it today
OWNERS = [
    ("writing-commit-messages", ("commit",), (), "gate"),
    ("writing-pr-descriptions", ("pr_create",), (), "gate"),
    ("maintaining-project-memory", ("memory_write",), (), "gate, brief"),
    ("delegating-to-subagents", ("dispatch",), (), "gate"),
    ("tracking-open-asks", ("conversation",), (), "brief's first call"),
    ("coordinating-sessions", ("session_start",), (), "none"),
    ("addressing-review-feedback", ("feedback_read", "feedback_asked"), (), "none"),
    ("review-pr", ("review_asked",), (), "the request"),
    ("landing-merged-work", ("merge", "branch_cleanup"), (), "hook's remark after"),
    ("writing-code-comments", ("comment_written",), (), "brief, remark after"),
    ("writing-pr-descriptions", ("pr_body_edit",), ("addressing-review-feedback",), "none"),
    ("writing-plan-docs", ("plan_doc_write",),
     ("writing-plans", "plan-feature", "implement-plan", "brainstorming", "executing-plans"), "none"),
    ("checking-before-merge", ("pr_create", "merge"),
     ("writing-pr-descriptions", "landing-merged-work", "verification-before-completion"), "none"),
    ("verifying-before-sending", ("outward_comment",),
     ("writing-pr-descriptions", "addressing-review-feedback"), "none"),
    ("verifying-before-sending", ("pilot_comment",),
     ("writing-pr-descriptions", "landing-merged-work", "addressing-review-feedback", "reporting-defects-upstream"),
     "pilot gate"),
    ("building-a-check", ("pilot_check",), ("checking-before-merge", "test-driven-development"), "pilot gate"),
    ("verifying-before-sending", ("skill_prose_write",),
     ("writing-skills", "skill-creator", "maintaining-project-memory", "writing-for-audiences"), "none"),
    ("budgeting-agentic-work", ("dispatch4",),
     ("dispatching-parallel-agents", "subagent-driven-development"), "none"),
]


GATE_STOP = "Not an error: delivery-skills stops"
GATE_SKILL = re.compile(r"delivery-skills:([\w-]+)")
# the acts the hook stops, and the skill it stops each until loaded
GATED = {"commit": "commit", "pr_create": "pr", "memory_write": "memory", "dispatch": "dispatch"}
# the pilot acts the hook stops behind its switch: the text each is stopped until read. The check's reason
# names no skill, so a stop of it is known by its own words, and its text is read with the Read tool.
PILOT_GATED = {"pilot_comment": "verifying-before-sending", "pilot_check": "building-a-check"}
CHECK_STOP = "first edit of a test, fixture, probe or grader file"
CHECK_NOTES = tuple("%s/references/building-a-check.md" % s for s in ("checking-before-merge", "implementation-gates"))
# where a session ran, by the transcript's entrypoint: a headless runner's sessions (sdk-cli) are workers
SOURCES = {"sdk-cli": "worker", "claude-desktop": "interactive", "cli": "interactive"}

# outcome: "ran", "failed" (an error of the call's own) or "stopped" (a gate); skills: the gate's, if stopped
Attempt = namedtuple("Attempt", "index outcome skills")


class Refused(Exception):
    pass


class Conversation:
    """What one transcript did; an attempt, a request and a load are placed by record index."""

    def __init__(self, sub):
        self.sub, self.plugin, self.source = sub, False, "unknown"
        self.loads, self.attempts, self.asked, self.message = [], {"conversation": [Attempt(0, "ran", ())]}, {}, {}
        self.given, self.dispatches, self.commanded = "", [], {}

    def names(self):
        return {skill for _, skill in self.loads}

    def attempted(self, acts):
        return sorted((x for a in acts for x in self.attempts.get(a, [])), key=lambda x: x.index)

    def first(self, acts):
        """Where the act is placed: its first attempt, however that ended; None where no attempt ran."""
        found = self.attempted(acts)
        return found[0].index if any(x.outcome == "ran" for x in found) else None

    def caught(self, acts, skill):
        """Whether the first attempt was stopped by a gate that names the skill."""
        found = self.attempted(acts)
        return bool(found) and found[0].outcome == "stopped" and skill in found[0].skills

    def loaded_before(self, skill, at):
        return any(name == skill and i < at and (self.message[i] is None or self.message[i] != self.message.get(at))
                   for i, name in self.loads)


def text_of(content):
    if isinstance(content, str):
        return content
    return "\n".join(str(b.get("text") or "") for b in content or []
                     if isinstance(b, dict) and b.get("type") == "text")


def message_of(record):
    message = record.get("message")
    return message if isinstance(message, dict) else {}


def typed_text(record):
    """What the person asks in this record, "" where they sent nothing: their own words, or the
    paste where a message holds nothing else."""
    if record.get("type") == "attachment":
        source = record.get("attachment") or {}
        if source.get("type") != "queued_command":
            return ""
        content = source.get("prompt")
    elif record.get("type") == "user" and not any(map(record.get, ("isMeta", "isCompactSummary", "isSidechain"))):
        source, content = record, message_of(record).get("content")
    else:
        return ""
    origin = source.get("origin")
    if not isinstance(origin, dict) or origin.get("kind") != "human":
        return ""
    text = REMINDER.sub(" ", text_of(content)).strip()
    if text.startswith(("<command-", "<bash-", "<local-command")):
        return ""
    return PASTED.sub(" ", text).strip() or "\n".join(PASTED.findall(text)).strip()


def typed_command(record):
    """The name of the slash command the person typed in this record, else ""."""
    if record.get("type") != "user" or not isinstance(record.get("origin"), dict) or record["origin"].get("kind") != "human":
        return ""
    content = message_of(record).get("content")
    found = COMMAND.search(content) if isinstance(content, str) and content.lstrip().startswith("<command-") else None
    return found.group(1) if found else ""


def asked_acts(text):
    """The acts a typed message asks for. A question counts only where it is polite ("can you ...");
    a match that follows a prohibition, an intention or a doubt, or precedes a deferral, does not.
    A question about a future act ("when are we going to open the PR?") is no request: it asks
    whether or when, and the person has not yet said do it."""
    found = set()
    for sentence in SENTENCE.split(text):
        sentence = sentence.strip()
        if sentence.rstrip("\"')]*_`").endswith("?") and not POLITE.search(sentence):
            continue
        for act, pattern in REQUESTS.items():
            for m in pattern.finditer(sentence):
                if not BEFORE.search(sentence[max(0, m.start() - LOOK_BEFORE):m.start() + 3]) \
                        and not AFTER.search(sentence[m.end():m.end() + LOOK_AFTER]):
                    found.add(act)
                    break
    return found


def has_plugin(record):
    attachment = record.get("attachment")
    if not isinstance(attachment, dict):
        return False
    if attachment.get("type") == "skill_listing":
        return (any(str(n).startswith(PLUGIN + ":") for n in attachment.get("names") or [])
                or re.search(r"(?m)^- %s:" % PLUGIN, str(attachment.get("content"))) is not None)
    return attachment.get("type") == "hook_additional_context" and BRIEF in json.dumps(attachment.get("content"))


def shell_acts(command):
    """The acts a shell command performs, split and skipped as the gate does it; the pull
    request acts are read by `pilot_acts.reach_acts`, the one definition the gate shares."""
    unfenced, stripped = blank(command)
    found, start = pilot_acts.reach_acts(command), 0
    for end in [m.start() for m in skill_gate.SEPARATOR.finditer(stripped)] + [len(stripped)]:
        segment = stripped[start:end]
        start = end + 1
        if skill_gate.INERT.search(segment):
            continue
        found.update(act for act, pattern in SHELL_ACTS.items() if pattern.search(segment))
        if pilot_acts.API_POST.search(segment):
            found.add("outward_comment")
    return found


NUMBERED = re.compile(r"^\s*\d+[\u2192\t](.*)$")


def read_text(given, result):
    """The file a Read showed, None where it showed a part, failed or came out in a form not known."""
    failed, text = result
    if failed or given.get("offset") or given.get("limit"):
        return None
    lines = [NUMBERED.match(line) for line in REMINDER.sub("", text).rstrip("\n").split("\n")]
    return "\n".join(m.group(1) for m in lines) if lines and all(lines) else None


def edited(known, given):
    """What a file holds after an Edit, None where it is not known."""
    old, new = given.get("old_string"), str(given.get("new_string") or "")
    if known is None or not old or old not in known:
        return None
    return known.replace(old, new) if given.get("replace_all") else known.replace(old, new, 1)


def file_acts(given, held=None):
    path = str(given.get("file_path") or "").replace("\\", "/")
    found = [act for act, pattern in PATH_ACTS.items() if pattern.search(path)]
    if "plan_doc_write" in found and NOT_PLAN_DOC.search(path):
        found.remove("plan_doc_write")
    if AGENT_FILE.search(path) and (AGENT_TREE.search(path) or AGENT_FRONTMATTER.match(
            str(given.get("content") or given.get("old_string") or ""))):
        found.append("skill_prose_write")
    if CODE_FILE.search(path):
        found.append("code_edit")
        new = str(given.get("new_string") or given.get("content") or "")
        old = given.get("old_string")
        old = str(held or "") if old is None else str(old)
        if len(COMMENT_LINE.findall(new)) > len(COMMENT_LINE.findall(old)):
            found.append("comment_written")
    return found


def tool_acts(name, given, held=None):
    if name in DISPATCH:
        return ("dispatch",)
    if name == "Workflow":
        return ("dispatch4",)
    if name == START_SESSION:
        return ("session_start",)
    if name == "Bash":
        command = str(given.get("command") or "")
        return shell_acts(command) | ({"session_start"} if session_starts.in_command(command, LAUNCHERS) else set())
    if session_starts.SCRIPT_TOOL.fullmatch(str(name)):
        script = script_text.read(str(given.get("script") or ""))
        return ("session_start",) if session_starts.in_script(script, LAUNCHERS) else ()
    if name in ("Write", "Edit"):
        return file_acts(given, held)
    return ()


def pilot_attempts(name, given, attempt, forge, home, stopped_items):
    """The pilot acts of one tool call. A comment is one where the conversation's own records show another
    person opened the item, or the gate stopped it (the gate asked the forge), or it is the same item as a
    stop the session then retried."""
    acts = []
    if pilot_acts.check_paths(name, given):
        acts.append("pilot_check")
    if name != "Bash":
        return acts
    posts = pilot_acts.comment_firings(str(given.get("command") or ""), forge)
    items = {((post.repo or home or "").lower(), post.number) for post, _ in posts if post.number is not None}
    stopped = attempt.outcome == "stopped" and PILOT_GATED["pilot_comment"] in attempt.skills
    if posts and (stopped or items & stopped_items or any(r.verdict == "in" for _, r in posts)):
        acts.append("pilot_comment")
        if stopped:
            stopped_items |= items
    return acts


def results_of(records):
    """tool_use id -> (the result is an error, its text)."""
    found = {}
    for record in records:
        for block in skills_loaded.blocks(record):
            if block.get("type") == "tool_result":
                found[block.get("tool_use_id")] = (bool(block.get("is_error")), text_of(block.get("content")))
    return found


def attempt_at(index, use, results):
    failed, text = results.get(use, (False, ""))
    if not failed:
        return Attempt(index, "ran", ())
    if GATE_STOP in text:
        named = frozenset(GATE_SKILL.findall(text.split(skill_gate.AHEAD, 1)[0]))
        return Attempt(index, "stopped", named | {PILOT_GATED["pilot_check"]} if CHECK_STOP in text else named)
    return Attempt(index, "failed", ())


def conversation(records, path, sub, accounts=(), home=None):
    found = Conversation(sub)
    forge, stopped_items = pilot_acts.Transcript(home, accounts), set()
    loads, _ = skills_loaded.loads_in(records, path)
    found.loads = [(i, current(skill.rsplit(":", 1)[-1])) for i, skill in loads]
    results, ran, known = results_of(records), 0, {}
    for index, record in enumerate(records):
        found.message[index] = message_of(record).get("id")
        found.plugin = found.plugin or has_plugin(record)
        if found.source == "unknown" and isinstance(record.get("entrypoint"), str):
            found.source = SOURCES.get(record["entrypoint"], "unknown")
        forge.feed(record)
        typed = "" if sub else typed_text(record)
        for act in asked_acts(typed):
            found.asked.setdefault(act, index)
        command = "" if sub else typed_command(record)
        for act, named in COMMANDS.items():
            if command == named and act not in found.asked:
                found.asked[act] = found.commanded[act] = index
        if sub and not found.given and record.get("type") == "user" and not record.get("isMeta"):
            found.given = text_of(message_of(record).get("content"))
        if record.get("type") != "assistant":
            continue
        for block in skills_loaded.blocks(record):
            if block.get("type") != "tool_use":
                continue
            given = block.get("input") if isinstance(block.get("input"), dict) else {}
            attempt = attempt_at(index, block.get("id"), results)
            path = str(given.get("file_path") or "")
            acts = list(tool_acts(block.get("name"), given, known.get(path)))
            forge.cwd = record.get("cwd")
            acts += pilot_attempts(block.get("name"), given, attempt, forge, home, stopped_items)
            if block.get("name") == "Read" and attempt.outcome == "ran" and path.replace("\\", "/").endswith(CHECK_NOTES):
                found.loads.append((index, "building-a-check"))
            if block.get("name") == "Read":
                known[path] = read_text(given, results.get(block.get("id"), (True, "")))
            elif block.get("name") in ("Write", "Edit") and attempt.outcome == "ran":
                known[path] = str(given.get("content")) if block.get("name") == "Write" else edited(known.get(path), given)
            if block.get("name") in DISPATCH and attempt.outcome == "ran":
                found.dispatches.append(str(given.get("prompt") or ""))
                ran += 1
                if ran == 4:
                    acts.append("dispatch4")
            for act in acts:
                found.attempts.setdefault(act, []).append(attempt)
    for act in ("feedback_asked", "review_asked"):
        if act in found.asked:
            at = found.asked[act]
            if found.commanded.get(act) == at:
                # a typed command is the ask and the load in one: the act is placed after the skill's text arrived
                at = max([i + 1 for i, name in found.loads if name == COMMANDS[act] and at <= i <= at + 1] or [at])
            found.attempts.setdefault(act, []).append(Attempt(at, "ran", ()))
    return found


def read_records(path):
    """The records of a transcript, and how many of its complete lines are none."""
    with open(path, encoding="utf-8", errors="replace") as f:
        lines = f.read().split("\n")
    records, unread = [], 0
    for number, line in enumerate(lines, 1):
        try:
            record = json.loads(line)
        except ValueError:
            record = None
        if isinstance(record, dict):
            records.append(record)
        elif line and number < len(lines):
            unread += 1
    return records, unread


def scan(root, since, until, project, accounts=(), home=None):
    """The window's conversations, a count of what was passed over, and the first date any
    conversation read began on (None where none was read)."""
    found, seen, passed, oldest = [], set(), collections.Counter(), None
    for path in sorted(glob.glob(os.path.join(glob.escape(root), "**", "*.jsonl"), recursive=True)):
        real = os.path.realpath(path)
        if real in seen:
            passed["twice"] += 1
            continue
        seen.add(real)
        parts = os.path.relpath(real, os.path.realpath(root)).split(os.sep)
        if LEFT_OUT.search(parts[0]) or (project and project not in parts[0]):
            continue
        try:
            records, unread = read_records(real)
            began = next((r["timestamp"][:10] for r in records if isinstance(r.get("timestamp"), str)), "")
            if not began or not any(r.get("type") == "assistant" for r in records):
                continue
            oldest = began if oldest is None else min(oldest, began)
            if not since <= began <= until:
                continue
            passed["lines"] += unread
            found.append(conversation(records, real, "subagents" in parts, accounts, home))
        except (OSError, skills_loaded.Unreadable):
            passed["conversations"] += 1
    return found, passed, oldest


DIRECTIVE = re.compile(r"(?<![\w-])(?:load|use|invoke|follow|apply|read)(?![\w-])", re.I)
NEGATION = re.compile(r"(?:don'?t|do not|never|not|without)\s+$", re.I)
BOUNDARY = re.compile(r"[.!?](?:\s|$)")


def tells(text, skill):
    """Whether `text` tells its reader to load or use the skill: its name, a path through its folder
    not counting, follows a load, use, invoke, follow, apply or read in the same sentence or list,
    unless a negation stands before that verb. The skill named as the subject studied or edited, or
    in a statistic, is not told. A former name tells as the present one does."""
    names = "|".join(re.escape(n) for n in [skill] + [old for old, new in RENAMED.items() if new == skill])
    for named in re.finditer(r"(?<![\w-])(?<!\w/)(?:%s)(?![\w/-])" % names, text):
        before = text[max(0, named.start() - 300):named.start()]
        cut = list(BOUNDARY.finditer(before))
        before = before[cut[-1].end():] if cut else before
        if any(not NEGATION.search(before[:v.start()]) for v in DIRECTIVE.finditer(before)):
            return True
    return False


def owners_with(path):
    rows = {(skill, acts): (list(near), lever) for skill, acts, near, lever in OWNERS}
    if path:
        try:
            with open(path, encoding="utf-8") as f:
                added = json.load(f)
            for entry in added:
                key = (current(str(entry["skill"])), tuple(entry["acts"]))
                unknown = [a for a in key[1] if a not in ACTS]
                if unknown:
                    raise Refused("unknown act %s in %s" % (", ".join(unknown), path))
                near, lever = rows.get(key, ([], entry.get("lever", "-")))
                rows[key] = (near + [n for n in map(current, entry.get("neighbours", [])) if n not in near], lever)
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
            raise Refused("cannot read %s: %r" % (path, e)) from e
    return [(skill, acts, near, lever) for (skill, acts), (near, lever) in rows.items()]


def share(count, of):
    return "%d (%d%%)" % (count, round(100 * count / of)) if of else "-"


def of(count, total):
    return "%d of %d" % (count, total) if total else "-"


def table(title, header, rows):
    widths = [max(len(str(r[i])) for r in [header] + rows) for i in range(len(header))]
    lines = [header, ["-" * w for w in widths]] + rows
    return "\n".join([title] + ["  ".join("%-*s" % pair for pair in zip(widths, r)).rstrip() for r in lines])


def gated(skill, acts):
    """Whether the hook stops one of these acts until this skill is loaded."""
    return any(a in GATED and skill_gate.ACTS[GATED[a]][0] == skill or PILOT_GATED.get(a) == skill for a in acts)


def reach_table(owners, mains, subs):
    rows = []
    for skill, acts, near, lever in owners:
        for kind, pool in (("main", mains), ("sub", subs)):
            did = [c for c in pool if c.first(acts) is not None]
            if kind == "sub" and not did:
                continue
            before = sum(c.loaded_before(skill, c.first(acts)) for c in did)
            caught = sum(c.caught(acts, skill) for c in did)
            without = [c for c in did if skill not in c.names()]
            beside = collections.Counter(n for c in without for n in near if c.loaded_before(n, c.first(acts)))
            split = "-"
            if near:
                split = of(sum(any(c.loaded_before(n, c.first(acts)) for n in near) for c in without), len(without))
                if beside:
                    split += " (%s)" % ", ".join("%s %d" % pair for pair in beside.most_common())
            rows.append((skill, "+".join(acts), kind, len(did),
                         "-" if acts == ("conversation",) else share(before, len(did)),
                         share(len(did) - len(without), len(did)),
                         share(caught, len(did)) if gated(skill, acts) else "-", split, lever))
    return table("Reach: of the conversations that did the act, how many loaded the skill\n"
                 "did the act: an attempt ran. loaded before: at the first attempt, stopped or not. "
                 "gate caught: that first attempt was stopped by the gate.",
                 ("skill", "act", "kind", "did the act", "loaded before", "loaded at all", "gate caught",
                  "never loaded it, neighbour before", "lever today"), rows)


def source_table(owners, mains, subs):
    rows = []
    for skill, acts, _near, _lever in owners:
        for kind, pool in (("main", mains), ("sub", subs)):
            for source in ("interactive", "worker", "unknown"):
                did = [c for c in pool if c.source == source and c.first(acts) is not None]
                if not did or acts == ("conversation",):
                    continue
                before = sum(c.loaded_before(skill, c.first(acts)) for c in did)
                caught = sum(c.caught(acts, skill) for c in did)
                rows.append((skill, "+".join(acts), kind, source, len(did), share(before, len(did)),
                             share(caught, len(did)) if gated(skill, acts) else "-"))
    return table("Reach by source: the same counts, split by the transcript's entrypoint. A worker is sdk-cli (a "
                 "headless runner's sessions); interactive is the desktop app or a terminal; unknown carries none.",
                 ("skill", "act", "kind", "source", "did the act", "loaded before", "gate caught"), rows)


def request_table(owners, mains):
    rows = []
    for skill, acts, _near, _lever in owners:
        if not set(acts) & set(REQUESTS):
            continue
        asked = [c for c in mains if set(acts) & set(c.asked)]
        without = [c for c in mains if c.first(acts) is not None and skill not in c.names()]
        rows.append((skill, "+".join(acts), len(asked), sum(skill in c.names() for c in asked), len(without),
                     sum(any(c.asked[a] <= c.first(acts) for a in acts if a in c.asked) for c in without)))
    return table("Requests that name the act (main conversations, what the person typed)",
                 ("skill", "act", "asked", "asked and loaded", "did the act, never loaded", "of those, asked first"), rows)


def dispatch_table(owners, conversations, subs):
    prompts = [p for c in conversations for p in c.dispatches]
    rows = []
    for skill, acts, _near, _lever in owners:
        cells = []
        for told in (True, False):
            group = [c for c in subs if c.first(acts) is not None and tells(c.given, skill) is told]
            cells.append(of(sum(skill in c.names() for c in group), len(group)))
        rows.append((skill, "+".join(acts), sum(tells(p, skill) for p in prompts), *cells))
    return table("Dispatch prompts that tell the subagent to use the skill (%d dispatch calls that ran)" % len(prompts),
                 ("skill", "act", "calls telling it", "subagent told, loaded", "subagent not told, loaded"), rows)


def report(args):
    owners = owners_with(args.local)
    root = skills_loaded.projects_dir()
    conversations, passed, oldest = scan(root, args.since, args.until, args.project, args.accounts, args.home)
    if args.plugin_only:
        conversations = [c for c in conversations if c.plugin]
    if not conversations:
        raise Refused("no conversation in the window under %s%s"
                      % (root, "; the oldest read began %s" % oldest if oldest else ""))
    mains = [c for c in conversations if not c.sub]
    subs = [c for c in conversations if c.sub]
    title = "Skill reach: conversations that began %s to %s" % (args.since, args.until)
    title += ", plugin present only" if args.plugin_only else ""
    title += ", project folders holding %r" % args.project if args.project else ""
    read = ("Read %d main and %d subagent conversations. Passed over: %d paths reached a file already read, "
            "%d unreadable lines, %d conversations left out as unreadable."
            % (len(mains), len(subs), passed["twice"], passed["lines"], passed["conversations"]))
    read += "\nThe oldest conversation read began %s." % oldest
    if args.since < oldest:
        read += (" WARNING: the window begins before it. The store drops old transcripts, so the table counts only what "
                 "survived of %s to %s; do not compare it with a window the store still holds whole." % (args.since, oldest))
    legend = "Acts, as each is detected\n" + "\n".join("  %-18s %s" % pair for pair in ACTS.items())
    return "\n\n".join([title + "\n" + read, reach_table(owners, mains, subs), source_table(owners, mains, subs),
                        request_table(owners, mains),
                        dispatch_table(owners, conversations, subs), legend])


def day(text):
    try:
        return datetime.date.fromisoformat(text).isoformat()
    except ValueError as e:
        raise Refused("not a date: %s" % text) from e


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--since", help="first date of the window, thirty days ago by default")
    parser.add_argument("--until", help="last date of the window, today by default")
    parser.add_argument("--plugin-only", action="store_true", help="keep conversations the plugin was present in")
    parser.add_argument("--project", help="keep project folders whose name holds this")
    parser.add_argument("--local", help="a JSON table of rows and neighbours to add")
    parser.add_argument("--accounts", default="", help="the logins the poster is signed in as, comma-separated: "
                        "an item one of them opened is the poster's own")
    parser.add_argument("--home", help="OWNER/REPO that a bare item number means")
    args = parser.parse_args(argv)
    today = datetime.datetime.now(datetime.timezone.utc).date()
    try:
        args.accounts = [a for a in args.accounts.split(",") if a]
        args.since = day(args.since or (today - datetime.timedelta(days=30)).isoformat())
        args.until = day(args.until or today.isoformat())
        if args.until < args.since:
            raise Refused("the window ends before it begins: %s to %s" % (args.since, args.until))
        out = report(args)
    except Refused as e:
        print("skill-reach: %s" % e, file=sys.stderr)
        return 1
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
