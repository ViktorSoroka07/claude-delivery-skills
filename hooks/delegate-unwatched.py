#!/usr/bin/env python3
"""Stop hook: tell a session that started another session, and stops with no
wait armed on it, that nothing will wake it when the child finishes or asks.

A session started in a terminal pane reports to nobody: its turn ends, its
question waits on the screen, and the session that started it finds out when
the requester asks why nothing is tracking it. The rule that a coordinator
sets a wait on each child lives in coordinating-sessions, which a coordinator
loads before it starts a child and not at the moment it stops; so the check
sits on the stop, as start-without-model.py sits on the start.

Read from the transcript, in file order, main thread only:

- a start is a Bash call that types `claude` into a terminal multiplexer, read
  by start-without-model.py's own detector, or a command there whose first word
  DELIVERY_SKILLS_SESSION_LAUNCHERS names (space-separated: a launcher of the
  user's own, which only the user's shell can resolve), or the desktop app's start tool
  with a proposal id or a user's ask; a proposal card (no proposal id, initiation
  "own_initiative" or "offer") is no start. The call counts once its result
  did not fail: a shell call that ran and exited non-zero - a trailing grep
  that found nothing - still started its children, a call a hook refused did
  not. A start the harness reports on - the app's result says the
  session's turn end comes back as a note - is watched already and is not
  counted;
- a child leaves when a later call closes it: `close-workspace`
  or `workspace close` naming its workspace, `/exit` sent to that workspace
  (its answer says `OK` for the workspace, whatever else in the call failed), or
  the app's archive, stop or delete call for its session. The workspace a start
  was typed into is the one its `--workspace` word names, else the one its answer
  names;
- a wait is armed from a background shell call, a Monitor, a wake-up or a
  schedule until its notice says it ended, it is stopped, or the transcript ends.
  Any background command counts: the hook cannot tell a loop that reads the child
  from a build running in the background, and a wrong silence costs the
  requester a question, a wrong line one sentence.

The line is spoken once per child: a child the hook already named in this
transcript is not named again, and a stop with no child new to it, or with a wait
armed, or one that is itself a continuation of a stop hook, says nothing.

Fails open: any error emits nothing.
"""
import importlib.util
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MARK = "delivery-skills delegate watch"
LAUNCHERS = "DELIVERY_SKILLS_SESSION_LAUNCHERS"

START_TOOL = "mcp__ccd_session__start_session"
CLOSE_TOOLS = ("archive_session", "stop_session", "delete_session")
WAIT_TOOLS = ("Monitor", "ScheduleWakeup", "CronCreate")
END_TOOLS = ("TaskStop", "KillShell", "KillBash")
BACKGROUND_ID = re.compile(r"(?:with ID|task)[: ]+([A-Za-z0-9_-]+)")
HANDLE = re.compile(r"workspace:(\d+)|\b([0-9A-Fa-f]{8}-(?:[0-9A-Fa-f]{4}-){3}[0-9A-Fa-f]{12})\b")
WORD = re.compile(r"(?:workspace:)?(\d+)|([0-9A-Fa-f]{8}-(?:[0-9A-Fa-f]{4}-){3}[0-9A-Fa-f]{12})")
ASSIGNED = re.compile(r"\b([A-Za-z_]\w*)=(?!\()([^\s;&|\"')]+)")
NAME_WORD = r"(?:-n|--name)[ =]%s\b"
WORKSPACE_WORD = r"--workspace[ =]\s*\"?(\$\{?\w+\}?|[^\s\"';&|)]+)"
CLOSE_VERB = re.compile(r"(?:close-workspace|workspace\s+close)\b([^;&|\n]*)")
EXIT_SEND = re.compile(WORKSPACE_WORD + r"\"?\s+[\"']?/exit\b")
SESSION_ID = re.compile(r"session_id:\s*([\w-]+)")
NOTICE = re.compile(r"<task-id>([\w-]+)</task-id>(.{0,600}?)(?:</task-notification>|$)", re.S)
STATUS = re.compile(r"<status>(\w+)</status>")
TURN_END = re.compile(r'"subtype":\s*"(?:turn_duration|stop_hook_summary)"')
SIDECHAIN = re.compile(r'"isSidechain":\s*true')
REPORTS_BACK = "you get a note here when its turn ends"
TOLD_KEY = re.compile(r"`([^`]+)`")

LINE = (
    MARK + ": this session started %s (%s) and is stopping with no wait armed on %s. A session "
    "started in a pane reports to nobody: nothing wakes this session when the child finishes or "
    "stops on a question for the requester, which is found only when the requester asks why nothing "
    "is tracking it. Before this stop, arm one background command in this turn that ends on each "
    "event you would act on - the child's idle mark, a new line in its log that names a question, a "
    "status change - and on a quiet bound where none of them shows; or close the child where its "
    "work is done. Where this stop hands the work to a successor that will not report back, say so "
    "in one line and stop. Nothing here failed."
)


def handles(text):
    """The workspace numbers and ids a command or its answer names."""
    return {next(g for g in m.groups() if g) for m in HANDLE.finditer(text)}


def word_handles(word):
    """The handle a `--workspace` word is: a number, `workspace:N` or an id."""
    found = WORD.fullmatch(word.strip("\"'"))
    return {next(g for g in found.groups() if g)} if found else set()


def resolve(word, assigned):
    """A `--workspace` word read through the variable that holds it, where the
    command sets one."""
    return assigned.get(word.strip("${}"), "") if word.startswith("$") else word


def handle_of(label, command, answer):
    """The handles of the pane a start named `label` was typed into: the one its `--workspace`
    word names, read through the variable that holds it where the command sets one, else the
    workspaces and ids the answer names, else those the command spells out."""
    assigned = dict(ASSIGNED.findall(command))
    assigned.update(ASSIGNED.findall(answer))
    at = re.search(NAME_WORD % re.escape(label), command) if label else re.search(r"\bclaude\b", command)
    before = [m for m in re.finditer(WORKSPACE_WORD, command) if at and m.start() < at.start()]
    if before:
        named = word_handles(resolve(before[-1].group(1), assigned))
        if named:
            return named
    return handles(answer) or handles(command)


def closed_by(command):
    """The handles a terminal-multiplexer command closes: the workspace a
    `close-workspace` or `workspace close` names, and the one a `/exit` is
    sent to."""
    assigned = dict(ASSIGNED.findall(command))
    found = set()
    for verb in CLOSE_VERB.finditer(command):
        tail = verb.group(1)
        word = re.search(WORKSPACE_WORD, tail)
        words = [resolve(word.group(1), assigned)] if word else tail.split()[:1]
        for each in words:
            found |= word_handles(each)
    for sent in EXIT_SEND.finditer(command):
        found |= word_handles(resolve(sent.group(1), assigned))
    return found


def name_of(args):
    """The name a start gives its session (-n, --name), or None."""
    for i, arg in enumerate(args):
        if arg in ("-n", "--name") and i + 1 < len(args):
            return args[i + 1].rstrip(")")
        if arg.startswith("--name="):
            return arg.split("=", 1)[1].rstrip(")")
    return None


def load(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), os.path.join(HERE, name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def text_of(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(b.get("text") or "" for b in content if isinstance(b, dict))
    return ""


class Tracker:
    """The children a session started and the waits it armed, as the transcript
    shows them at the end of what has been fed."""

    def __init__(self, starts):
        self.starts = starts
        self.calls = {}      # tool_use id -> (kind, detail)
        self.children = {}   # key -> {"watched": bool}
        self.waits = {}      # background task id -> command
        self.told = set()
        self.seen = 0

    def feed(self, raw):
        """Take one transcript line; True where it ends a turn. A line none of
        MARKERS names, and a result for no call waiting on one, is not parsed."""
        self.seen += 1
        if not any(m in raw for m in MARKERS) or SIDECHAIN.search(raw):
            return False
        if MARK in raw and "hook_additional_context" in raw:
            self.told.update(TOLD_KEY.findall(raw[raw.index(MARK):]))
        if "task-notification" in raw:
            for task, body in NOTICE.findall(raw.replace("\\n", "\n")):
                status = STATUS.search(body)
                if (status and status.group(1) != "running") or "expired" in body:
                    self.waits.pop(task, None)
        if TURN_END.search(raw):
            return True
        if '"assistant"' in raw[:400] or '"tool_use"' in raw:
            self.calls_of(raw)
        if '"tool_result"' in raw and any(call in raw for call in self.calls):
            self.results_of(raw)
        return False

    def calls_of(self, raw):
        try:
            event = json.loads(raw)
        except Exception:
            return
        if event.get("type") != "assistant":
            return
        content = (event.get("message") or {}).get("content")
        for block in content if isinstance(content, list) else []:
            if not isinstance(block, dict) or block.get("type") != "tool_use":
                continue
            name, data, call = block.get("name"), block.get("input") or {}, block.get("id")
            if not isinstance(data, dict):
                continue
            if name == START_TOOL:
                if data.get("proposal_id") or data.get("initiation") == "user_asked":
                    self.calls[call] = ("app-start", data)
            elif name and name.endswith(CLOSE_TOOLS):
                self.close(data.get("session_id") or data.get("id") or "")
            elif name == "Bash" and isinstance(data.get("command"), str):
                command = data["command"]
                effect = {"command": command, "begun": self.starts(command),
                          "closed": closed_by(command) if "cmux" in command else set(),
                          "background": bool(data.get("run_in_background"))}
                if effect["begun"] or effect["closed"] or effect["background"]:
                    self.calls[call] = ("shell", effect)
            elif name in WAIT_TOOLS:
                self.calls[call] = ("wait", json.dumps(data)[:200])
            elif name in END_TOOLS:
                self.waits.pop(str(data.get("task_id") or data.get("shell_id") or ""), None)

    def results_of(self, raw):
        try:
            event = json.loads(raw)
        except Exception:
            return
        content = (event.get("message") or {}).get("content")
        for block in content if isinstance(content, list) else []:
            if not isinstance(block, dict) or block.get("type") != "tool_result":
                continue
            kind = self.calls.pop(block.get("tool_use_id"), None)
            if kind is None:
                continue
            what, detail = kind
            text = text_of(block.get("content"))
            if block.get("is_error") and not text.startswith("Exit code"):
                continue
            if what == "app-start":
                found = SESSION_ID.search(text)
                if found and "Started session" in text:
                    self.children[found.group(1)] = {"watched": REPORTS_BACK in text, "at": self.seen}
            elif what == "shell":
                self.shell_result(block, detail, text, event)
            else:
                task = (event.get("toolUseResult") or {}).get("taskId") if isinstance(event.get("toolUseResult"), dict) else None
                found = BACKGROUND_ID.search(text)
                self.waits[task or (found.group(1) if found else block.get("tool_use_id"))] = detail

    def shell_result(self, block, effect, text, event):
        """What a shell call did, as its result tells it: the children it started
        (a start whose shell call ended non-zero still started them), the
        workspaces it closed (only where the call did not fail), and the wait it
        armed in the background."""
        for i, start in enumerate(effect["begun"]):
            label = name_of(start[1])
            numbers = handle_of(label or "", effect["command"], text)
            label = label or next(iter(sorted(numbers)), "%s-%d" % (block.get("tool_use_id")[-6:], i + 1))
            self.children[label] = {"watched": False, "numbers": numbers, "at": self.seen}
        if effect["closed"]:
            done = effect["closed"]
            if block.get("is_error"):
                done = {h for h in done if re.search(r"^OK\b[^\n]*\b%s\b" % re.escape(h), text, re.M)}
            self.close_handles(done)
        if effect["background"]:
            task = (event.get("toolUseResult") or {}).get("taskId") if isinstance(event.get("toolUseResult"), dict) else None
            found = BACKGROUND_ID.search(text)
            self.waits[task or (found.group(1) if found else block.get("tool_use_id"))] = effect["command"]

    def close(self, key):
        self.children.pop(key, None)

    def close_handles(self, found):
        for key in [k for k, v in self.children.items() if v.get("numbers", set()) & found]:
            del self.children[key]

    def unwatched(self):
        return sorted(k for k, v in self.children.items() if not v["watched"])


def scan(lines, starts):
    """Yield (line number, unwatched children) at each turn end where the check
    would speak: a child open, no wait armed, a child new to the hook."""
    tracker = Tracker(starts)
    for number, raw in enumerate(lines):
        if tracker.feed(raw):
            open_children = tracker.unwatched()
            fresh = [k for k in open_children if k not in tracker.told]
            if fresh and not tracker.waits:
                tracker.told.update(fresh)
                yield number, open_children, fresh


def say(fresh, count):
    return LINE % ("another session" if len(fresh) == 1 else "%d sessions" % len(fresh),
                   ", ".join("`%s`" % k for k in fresh), "it" if count == 1 else "them")


def child_start(module, launchers, words):
    """A session start as start-without-model reads one, or a command whose first word, past any
    variables set in front and an `exec`, is a launcher the user named."""
    start = module.session_start(words)
    if start is not None or not launchers:
        return start
    while words and module.ASSIGNMENT.match(words[0]):
        words = words[1:]
    if words and words[0] == "exec":
        words = words[1:]
    return (False, words[1:]) if words and os.path.basename(words[0]) in launchers else None


def main():
    payload = json.load(sys.stdin)
    path = payload.get("transcript_path") or ""
    if payload.get("stop_hook_active") or not os.path.isfile(path):
        return
    module = load("start-without-model")
    launchers = set(os.environ.get(LAUNCHERS, "").split())
    starts = lambda command: module.bash_starts(  # noqa: E731
        command, lambda words: child_start(module, launchers, words))
    tracker = Tracker(starts)
    with open(path, encoding="utf-8", errors="replace") as fh:
        for raw in fh:
            tracker.feed(raw)
    open_children = tracker.unwatched()
    fresh = [k for k in open_children if k not in tracker.told]
    if not fresh or tracker.waits:
        return
    sys.stdout.write(json.dumps({"hookSpecificOutput": {
        "hookEventName": "Stop", "additionalContext": say(fresh, len(open_children))}}))


MARKERS = ("start_session", "cmux", "run_in_background", "Monitor", "ScheduleWakeup", "CronCreate",
           "task-notification", "tool_result", "TaskStop", "KillShell", "KillBash", "turn_duration",
           "stop_hook_summary", "hook_additional_context") + tuple(CLOSE_TOOLS)

if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
