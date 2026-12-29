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

- a start is what session_starts.py reads in a Bash call or in a script the
  terminal multiplexer's own tool runs, a command whose first word
  DELIVERY_SKILLS_SESSION_LAUNCHERS names among them (space-separated: a
  launcher of the user's own, which only the user's shell can resolve), or the
  desktop app's start tool with a proposal id or a user's ask; a proposal card
  (no proposal id, initiation "own_initiative" or "offer") is no start. The call
  counts once its result did not fail: a shell call that ran and exited non-zero
  - a trailing grep that found nothing - still started its children, a call a
  hook refused did not, and a script started what its result's call log says
  ran. A start the harness reports on - the app's result says the session's turn
  end comes back as a note - is watched already and is not counted, and neither
  is a `cmux agent new` told whom to report to (`--report-to`), or one that
  starts a sub-session (`--parent`) and stays to print its reply. Either
  is counted where the call's own result shows it failed, which a pipe hides, as
  does a background call with `--report-to`; a sub-session's also where the call
  may have ended before the reply or was stopped behind;
- work a script sends to a session this one did not start - a coordinator that
  took over another's workers - makes that session a child too, unless a prompt
  this session was given names it: that is whom it reports to, or a peer. A
  message sent from a shell never does, since that is how a worker reports to
  the session that started it;
- a child leaves when a later call closes it: `close-workspace`
  or `workspace close` naming its workspace, `/exit` sent to that workspace
  (its answer says `OK` for the workspace, whatever else in the call failed),
  `agent archive` naming it, a script's close of its workspace, tab or terminal
  or archive of its chat, or the app's archive, stop or delete call for its
  session. The workspace a start was typed into is the one its `--workspace`
  word names, else the one its answer names; an answer that says the
  multiplexer refused the call, its exit code lost in a pipe, started nothing. A
  script's result ties a
  workspace, its tab, its terminal and its chat together, and a close may name
  any of them, by a short id or by name;
- a wait is armed from a background shell call, a Monitor, a wake-up, a
  schedule, or the multiplexer's own background command or watch, until its
  notice says it ended, it is stopped, or the transcript ends; a watch that
  repeats outlives the wake it sends. A wait inside a script ends with the call
  and wakes nobody.
  Any background command counts: the hook cannot tell a loop that reads the child
  from a build running in the background, and a wrong silence costs the
  requester a question, a wrong line one sentence.

The line is spoken once per child: a child the hook already named in this
transcript is not named again, and a stop with no child new to it, or with a wait
armed, or one that is itself a continuation of a stop hook, says nothing.

Fails open: any error emits nothing.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import script_text  # noqa: E402
import session_starts  # noqa: E402
from transcript import isfile, openable  # noqa: E402

REPEATS = "repeats"
MARK = "delivery-skills delegate watch"
LAUNCHERS = "DELIVERY_SKILLS_SESSION_LAUNCHERS"

START_TOOL = "mcp__ccd_session__start_session"
CLOSE_TOOLS = ("archive_session", "stop_session", "delete_session")
WAIT_TOOLS = ("Monitor", "ScheduleWakeup", "CronCreate")
END_TOOLS = ("TaskStop", "KillShell", "KillBash")
BACKGROUND_ID = re.compile(r"(?:with ID|task)[: ]+([A-Za-z0-9_-]+)")
UUID = r"[0-9A-Fa-f]{8}-(?:[0-9A-Fa-f]{4}-){3}[0-9A-Fa-f]{12}"
PLACE = r"(?:ws|tab|term)_[0-9a-f]{8,32}"
HANDLE = re.compile(r"workspace:(\d+)|\b(%s)\b|\b(%s)\b" % (UUID, PLACE))
ID = re.compile("%s|%s" % (PLACE, UUID))
WORD = re.compile(r"(?:workspace:)?(\d+)|(%s)|(%s)" % (UUID, PLACE))
SHORT = re.compile(r"(?:(?:ws|tab|term)_)?[0-9a-f]{8}[0-9a-f-]*")
CREATED = re.compile(r"(?m)^created (\S+) \((\w{8})\)")
ASSIGNED = re.compile(r"\b([A-Za-z_]\w*)=(?!\()([^\s;&|\"')]+)")
NAME_WORD = r"(?:-n|--name)[ =]%s\b"
WORKSPACE_WORD = r"--workspace[ =]\s*\"?(\$\{?\w+\}?|[^\s\"';&|)]+)"
CLOSE_VERB = re.compile(r"(?:close-workspace|workspace\s+close)\b([^;&|\n]*)")
EXIT_SEND = re.compile(WORKSPACE_WORD + r"\"?\s+[\"']?/(?:exit|quit)\b")
SESSION_ID = re.compile(r"session_id:\s*([\w-]+)")
NOTICE = re.compile(r"<task-id>([\w-]+)</task-id>(.{0,600}?)(?:</task-notification>|$)", re.S)
STATUS = re.compile(r"<status>(\w+)</status>")
TURN_END = re.compile(r'"subtype":\s*"(?:turn_duration|stop_hook_summary)"')
SIDECHAIN = re.compile(r'"isSidechain":\s*true')
SCRIPT_CLOSES = {"workspace_close": "workspace", "tab_close": "tab", "terminal_close": "terminal", "app_agent_archive_chat": "target"}
SCRIPT_SENDS = {"agents_chat_send": "target", "agents_terminal_send": "target", session_starts.TYPE: "terminal"}
EXITS = ("/exit", "/quit")
SCRIPT_WAITS = ("acpmux_bg_start", "acpmux_watch_add")
WATCH_REMOVED = "acpmux_watch_rm"
BACKGROUND_ENDED = re.compile(r"\[notice from acpmux\] Background command (?!running).{0,2000}?Task (bg-\w+)", re.S)
WATCH_WOKE = re.compile(r"acpmux watch (%s) \(" % UUID)
WAIT_ID = re.compile(r'"id\\*":\s*\\*"(bg-\w+|%s)' % UUID)
PROMPT = re.compile(r'"type":\s*"user"')
REFUSED = re.compile(r'"retryable":|(?m:^cmux: unknown )')
STARTED = re.compile(r'"chat":|(?m:^(?:OK|created)\b)')
# The notice stands on a line of its own, after whatever the call had printed.
MOVED = re.compile(r"(?m)^Command (?:(?:did not complete within its \S+ timeout and )?was moved to the background \(ID: "
                   r"|was manually backgrounded by user with ID: )")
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


def same(one, other):
    """Whether two handles name one thing: equal, or an id and its beginning."""
    if one == other:
        return True
    short, full = sorted((one, other), key=len)
    return bool(SHORT.fullmatch(short) and SHORT.fullmatch(full)) and full.startswith(short)


def meet(some, others):
    return any(same(a, b) for a in some for b in others)


def resolve(word, assigned):
    """A `--workspace` word read through the variable that holds it, where the
    command sets one."""
    return assigned.get(word.strip("${}"), "") if word.startswith("$") else word


def handle_of(label, command, answer, whole):
    """The handles of the pane a start named `label` was typed into: the one its `--workspace`
    word names, read through the variable that holds it where the command sets one, else the
    workspaces and ids the answer names, else those the command spells out. `answer` is the part
    of the `whole` answer that is the start's own."""
    created = {word for m in CREATED.finditer(answer) for word in m.groups()}
    assigned = dict(ASSIGNED.findall(command))
    assigned.update(ASSIGNED.findall(whole))
    at = list(re.finditer(NAME_WORD % re.escape(label), command))[-1:] if label else [re.search(r"\bclaude\b", command)]
    before = [m for m in re.finditer(WORKSPACE_WORD, command) if at and at[0] and m.start() < at[0].start()]
    if before:
        named = word_handles(resolve(before[-1].group(1), assigned))
        if named:
            return named | created | {h for h in handles(answer) if not h.isdigit()}
    return handles(answer) | created or handles(command)


def closed_by(command):
    """The handles a terminal-multiplexer command closes: the workspace a
    `close-workspace` or `workspace close` names, by its handle or its name, the
    one a `/exit` is sent to, and the sessions an `agent archive` names."""
    assigned = dict(ASSIGNED.findall(command))
    found = set()
    for verb in CLOSE_VERB.finditer(command):
        tail = verb.group(1)
        word = re.search(WORKSPACE_WORD, tail)
        words = [resolve(word.group(1), assigned)] if word else tail.split()[:1]
        for each in words:
            found |= word_handles(each) or {each.strip("\"'")} - {""}
    for sent in EXIT_SEND.finditer(command):
        found |= word_handles(resolve(sent.group(1), assigned))
    for words, _ in session_starts.cmux_segments(command):
        verb, args = session_starts.agent_verb(words) or (None, [])
        if verb == "archive":
            found |= {resolve(session_starts.written(arg), assigned) for arg in args if not arg.startswith("-")} - {""}
    return found


def placed(result):
    """The places a script's result ties together: for each object in it that
    names one workspace, tab, terminal or chat, the ids it holds and the texts
    beside them, the key it stands under among those; an id that stands apart
    is a place of its own."""
    found = []

    def walk(value, key):
        if isinstance(value, str) and value[:1] in "{[":
            try:
                value = json.loads(value)
            except ValueError:
                return
        if isinstance(value, str) and ID.fullmatch(value):
            found.append(({value}, {key}))
        if isinstance(value, dict):
            texts = {v for v in value.values() if isinstance(v, str)}
            ids = {t for t in texts if ID.fullmatch(t)}
            kinds = [i.partition("_")[0] if "_" in i else "chat" for i in ids]
            one = ids and len(kinds) == len(set(kinds))
            if one:
                found.append((ids, texts - ids | {key}))
            for name, inner in value.items():
                if not (one and inner in ids if isinstance(inner, str) else False):
                    walk(inner, name)
        elif isinstance(value, list):
            for inner in value:
                walk(inner, key)

    walk(result, "")
    return found


class Ran:
    """What a script's call did: the calls its result says ran, and the places
    it names. A result with no call log is a call that never ran where it is an
    error, and one that ran whole where it is not."""

    def __init__(self, script, text, failed):
        self.log, self.result = None, None
        at = text.find('{"call_log":')
        try:
            answer = json.JSONDecoder().raw_decode(text[at:])[0] if at >= 0 else {}
        except ValueError:
            answer = {}
        if isinstance(answer.get("call_log"), list):
            self.log = [(one.get("name"), bool(one.get("ok"))) for one in answer["call_log"] if isinstance(one, dict)]
        self.whole = not failed
        self.result = answer.get("result")
        self.places = placed(self.result) or placed(answer.get("logs"))
        self.order = {}
        for call in script.calls(session_starts.OBJECT):
            around = min((start for _, _, start, end in script.loops if start < call.at < end), default=call.at)
            for turn in range(len(script.bindings(call.at))):
                self.order.setdefault(call.verb, []).append((around, turn, call.at))
        self.order = {verb: [(at, turn) for _, turn, at in sorted(found)] for verb, found in self.order.items()}

    def leave(self, known):
        """Set apart the places all of whose ids stood before this script ran:
        its calls made none of them."""
        self.fresh = [(ids, texts) for ids, texts in self.places if ids - known]

    def rank(self, call, turn):
        """Which of the script's calls of its kind that ran this one is, and of
        how many."""
        entries = [good for name, good in self.log or () if name == call.verb]
        order = self.order.get(call.verb, [])
        good = [one for one, ran in zip(order, entries) if ran] if len(entries) <= len(order) else []
        return (good.index((call.at, turn)) if (call.at, turn) in good else None), len(good)

    def ok(self, call, turn=0):
        """Whether one turn of a call ran: read off the log in the order the
        script writes its calls; where the log holds more of them than the
        script spells out, any that ran."""
        if self.log is None:
            return self.whole
        entries = [good for name, good in self.log if name == call.verb]
        order = self.order.get(call.verb, [])
        if len(entries) > len(order):
            return any(entries)
        at = order.index((call.at, turn))
        return at < len(entries) and entries[at]


def text_of(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(b.get("text") or "" for b in content if isinstance(b, dict))
    return ""


class Tracker:
    """The children a session started and the waits it armed, as the transcript
    shows them at the end of what has been fed."""

    def __init__(self, launchers=()):
        self.launchers = launchers
        self.calls = {}      # tool_use id -> (kind, detail)
        self.children = {}   # key -> {"watched": bool}
        self.panes = []      # (ids, name) of the panes and chats scripts made
        self.prompts = []    # what this session was asked, as its lines hold it
        self.waits = {}      # background task id -> command
        self.told = set()
        self.seen = 0

    def feed(self, raw):
        """Take one transcript line; True where it ends a turn. A line none of
        MARKERS names, and a result for no call waiting on one, is not parsed."""
        self.seen += 1
        if PROMPT.search(raw[:400]) and '"tool_result"' not in raw and not SIDECHAIN.search(raw):
            self.prompted(raw)
        if not any(m in raw for m in MARKERS) or SIDECHAIN.search(raw):
            return False
        if MARK in raw and "hook_additional_context" in raw:
            self.told.update(TOLD_KEY.findall(raw[raw.index(MARK):]))
        if "task-notification" in raw:
            for task, body in NOTICE.findall(raw.replace("\\n", "\n")):
                status = STATUS.search(body)
                if (status and status.group(1) != "running") or "expired" in body:
                    self.waits.pop(task, None)
                if status and status.group(1) not in ("running", "completed"):
                    self.cut(task)
        if TURN_END.search(raw):
            return True
        if '"assistant"' in raw[:400] or '"tool_use"' in raw:
            self.calls_of(raw)
        if '"tool_result"' in raw and any(call in raw for call in self.calls):
            self.results_of(raw)
        return False

    def prompted(self, raw):
        """Take a prompt: whom it names, and the multiplexer's waits it ends."""
        if '"isCompactSummary"' in raw:
            return
        self.prompts.append(raw)
        for task in BACKGROUND_ENDED.findall(raw):
            self.waits.pop(task, None)
        for watch in WATCH_WOKE.findall(raw):
            if self.waits.get(watch) != REPEATS:
                self.waits.pop(watch, None)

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
                effect = {"command": command, "begun": session_starts.in_command(command, self.launchers),
                          "closed": closed_by(command) if "cmux" in command else set(),
                          "background": bool(data.get("run_in_background"))}
                if effect["begun"] or effect["closed"] or effect["background"]:
                    self.calls[call] = ("shell", effect)
            elif session_starts.SCRIPT_TOOL.fullmatch(str(name)) and isinstance(data.get("script"), str):
                script = script_text.read(data["script"])
                if script:
                    self.calls[call] = ("script", script)
            elif name in WAIT_TOOLS:
                self.calls[call] = ("wait", json.dumps(data)[:200])
            elif name in END_TOOLS:
                task = str(data.get("task_id") or data.get("shell_id") or "")
                self.waits.pop(task, None)
                self.cut(task)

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
            if what == "script":
                self.script_result(detail, Ran(detail, text, block.get("is_error")))
                continue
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
        task = None
        if effect["background"]:
            task = (event.get("toolUseResult") or {}).get("taskId") if isinstance(event.get("toolUseResult"), dict) else None
            found = BACKGROUND_ID.search(text)
            task = task or (found.group(1) if found else block.get("tool_use_id"))
            self.waits[task] = effect["command"]
        ended = not block.get("is_error") and not MOVED.search(text)
        answers = [m.start() for m in STARTED.finditer(text)]
        parts = [text[a:b] for a, b in zip(answers, answers[1:] + [len(text)])]
        parts = parts if len(parts) == len(effect["begun"]) else [text] * len(effect["begun"])
        for i, start in enumerate(effect["begun"]):
            label = start.name
            own = next((part for part in parts if part.startswith("created %s (" % label)), parts[i])
            numbers = handle_of(label or "", effect["command"], own, text)
            if REFUSED.search(text) and not STARTED.search(text):
                continue
            stayed = start.reports == session_starts.REPLIES and ended
            label = label or next(iter(sorted(numbers)), "%s-%d" % (block.get("tool_use_id")[-6:], i + 1))
            self.children[label] = {"watched": stayed or start.reports == session_starts.TOLD and not block.get("is_error"),
                                    "numbers": numbers, "at": self.seen, "wait": task if stayed else None}
        if effect["closed"]:
            done = effect["closed"]
            if block.get("is_error"):
                done = {h for h in done if re.search(r"^OK\b[^\n]*\b%s\b" % re.escape(h), text, re.M)}
            self.close_handles(done)

    def script_result(self, script, ran):
        """What a script did, call by call in the order it is written."""
        begun = {}
        for found in session_starts.in_script(script, self.launchers):
            begun.setdefault(found.call.at, []).append(found)
        ran.leave({i for ids, _ in ran.places for i in ids if self.knows(i)})
        self.panes.extend((ids, "") for ids, _ in ran.places)
        for call in script.calls(session_starts.OBJECT):
            for turn in range(len(script.bindings(call.at))):
                if not ran.ok(call, turn):
                    continue
                if call.verb in session_starts.PANES:
                    self.made(script, call, turn, ran)
                for found in begun.get(call.at, ()):
                    if found.turn == turn:
                        self.begin(script, found, ran)
                if call.verb in SCRIPT_CLOSES:
                    self.end(script, call, turn, SCRIPT_CLOSES[call.verb])
                elif call.verb in SCRIPT_SENDS and call.at not in begun:
                    self.send(script, call, turn)
                elif call.verb in SCRIPT_WAITS:
                    self.arm(call, ran)
                elif call.verb == WATCH_REMOVED:
                    for watch in self.pointed(script, call, turn, "id")[0]:
                        self.waits.pop(watch, None)

    def knows(self, handle):
        """Whether a prompt or an earlier script named a handle."""
        return any(handle in ids for ids, _ in self.panes) or any(handle in prompt for prompt in self.prompts)

    def pointed(self, script, call, turn, field):
        """What a call's field points at: the texts it rests on, and where the
        calls whose answers it rests on stand."""
        if field not in call.fields:
            return set(), set()
        texts, sites = script.traced(*call.fields[field])
        value = script.texts(call, field)[turn]
        texts = {value} if script_text.HOLE not in value else texts
        return {t.strip().rpartition("agent-chat:")[2] for t in texts} - {""}, sites

    def near(self, name, ran, call, turn):
        """The ids a result gives what a call made under `name`: those beside
        the name or a part of it, else those at the call's own place where the
        result holds as many as the script made, else all it holds."""
        told = [ids for ids, texts in ran.places if name and any(t == name or name.endswith("-" + t) for t in texts)]
        held = [ids for ids, _ in ran.fresh if call.verb != session_starts.CHAT or any("_" not in i for i in ids)]
        rank, made = ran.rank(call, turn)
        if not told and rank is not None and len(held) == made:
            return set(held[rank])
        return set().union(*(told or [ids for ids, _ in ran.fresh if len(ids) > 1]))

    def made(self, script, call, turn, ran):
        name = script.texts(call, "name")[turn]
        name = name if name and script_text.HOLE not in name else ""
        self.panes.append((self.near(name, ran, call, turn) | {(self.seen, call.at, turn)}, name))

    def begin(self, script, found, ran):
        """Count a script's start as a child, under its session's name, else
        its pane's, else its workspace's or its chat's id."""
        call, turn = found.call, found.turn
        name = found.start.name if found.start.name and script_text.HOLE not in found.start.name else ""
        numbers, sites = set(), {call.at}
        if call.verb == session_starts.TYPE:
            texts, sites = self.pointed(script, call, turn, "terminal")
            numbers = {t for t in texts if HANDLE.fullmatch(t)}
        own = {(self.seen, site, turn) for site in sites}
        for ids, pane in self.panes:
            if ids & own or meet(numbers, {i for i in ids if isinstance(i, str)}):
                numbers |= {i for i in ids if isinstance(i, str)}
                name = name or pane
        if not numbers:
            numbers = self.near(name, ran, call, turn)
        label = name or next(iter(sorted(numbers, reverse=True)), "a session a script started")
        self.children[label] = {"watched": False, "numbers": numbers | {label}, "sites": own, "at": self.seen}

    def end(self, script, call, turn, field):
        texts, sites = self.pointed(script, call, turn, field)
        own = {(self.seen, site, turn) for site in sites}
        self.close_handles(texts)
        for key in [k for k, v in self.children.items() if v.get("sites", set()) & own]:
            del self.children[key]

    def send(self, script, call, turn):
        """Work a script gives to a session that runs, or the `/exit` that ends
        it. A command typed into a terminal is neither."""
        field = SCRIPT_SENDS[call.verb]
        text = script.texts(call, "text")[turn] or ""
        if text.strip() in EXITS:
            self.end(script, call, turn, field)
            return
        if call.verb == session_starts.TYPE and not session_starts.message(text):
            return
        for target in self.pointed(script, call, turn, field)[0]:
            known = {target}.union(*({i for i in ids if isinstance(i, str)} for ids, _ in self.panes if target in ids))
            if HANDLE.fullmatch(target) and not any(meet(known, v.get("numbers", ())) for v in self.children.values()) \
                    and not any(target in prompt for prompt in self.prompts):
                self.children[target] = {"watched": False, "numbers": known, "at": self.seen}

    def arm(self, call, ran):
        """Arm the multiplexer's own wait under the id its answer gives it."""
        for wait in WAIT_ID.findall(json.dumps(ran.result)) or [call.at]:
            self.waits[wait] = REPEATS if "every" in call.fields else call.verb

    def cut(self, task):
        """Take the children a background wait stayed for as unwatched: it ended
        before they did."""
        for child in self.children.values():
            if child.get("wait") == task:
                child["watched"] = False

    def close(self, key):
        self.children.pop(key, None)

    def close_handles(self, found):
        for key in [k for k, v in self.children.items() if meet(v.get("numbers", ()), found)]:
            del self.children[key]

    def unwatched(self):
        return sorted(k for k, v in self.children.items() if not v["watched"])


def scan(lines, launchers=()):
    """Yield (line number, unwatched children) at each turn end where the check
    would speak: a child open, no wait armed, a child new to the hook."""
    tracker = Tracker(launchers)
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


def main():
    payload = json.load(sys.stdin)
    path = payload.get("transcript_path") or ""
    if payload.get("stop_hook_active") or not isfile(path):
        return
    tracker = Tracker(set(os.environ.get(LAUNCHERS, "").split()))
    with open(openable(path), encoding="utf-8", errors="replace") as fh:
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
