#!/usr/bin/env python3
"""PreToolUse hook (Bash, Write, Edit, and the dispatch tool under either of
its names, Agent or Task): stop an act once until the skill that owns it is
loaded.

A skill the user does not invoke by name loads only when the model decides to:
reliably only where the request names its work, and not always then. A commit,
a pull request, a memory write or a subagent dispatch the session chooses on
its own names no such work, and in the sessions behind this repo most of those
that committed or wrote memory did so with the owning skill unread, as did
five of the thirteen that opened a pull request. Context added here arrives
beside the call's result, one act too late for a commit whose message is
already in the command, so the gate stops the call instead: once per act per
conversation, with a reason naming the skill, so the session loads it and runs
the act again, rewritten where the skill changes it. A session that declines
the skill loses one turn. A conversation's first stop also names the other acts
the gate stops whose skills are not loaded, so a session that will make one of
them loads its skill in the same step instead of meeting the gate again.

An act of the same kind sent in the stopped call's message is stopped too, its
brief or message written before the skill was read. And a stop counts only once
the stopped call's result in the transcript carries the gate's reason: another
hook may deny the same call, and the session is then shown one reason only, so
until the gate's has been shown the next act of its kind is stopped again,
up to STOPS stops in all. `transcript.stop_outcome` tells a sibling from a retry and
a reason read from one lost. Where the transcript cannot tell, the act passes.

Claude Code shows every stop to the person watching as a red "hook error", so
the stop carries a second line addressed to them, which the model never sees.

A subagent's hook input carries its parent's session and transcript plus its
own agent_id. Its own transcript sits beside the parent's, and its state is
keyed apart, so a skill the parent loaded does not count for a subagent that
never read it, and the parent's one stop does not let the subagent's act
through. That transcript path is observed, not documented: where it is absent
the gate finds no load and stops once per act, and never blocks.

Fails open on any error, and wherever the stop cannot be recorded: a stop not
remembered repeats on every retry, which is a block.
"""
import functools
import glob
import json
import os
import re
import shlex
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shell_text import INERT, PR_CREATE, SEPARATOR, blank, git_verb  # noqa: E402
from transcript import SIBLING, UNREAD, stop_outcome  # noqa: E402

GIT_COMMIT = git_verb("commit")
STORE = r"/projects/[^/\s\"']+/memory"
ROOTED = re.compile(r"(?:[A-Za-z]:)?/")
REDIRECT = re.compile(r">>?\|?")
REDIRECT_WORD = re.compile(r"\d*[<>]|&>")
IN_PLACE = re.compile(r"\b(?:sed|perl)\b.*\s(?:-[a-zA-Z]*i\b|--in-place\b)")
COPY = re.compile(r"^\s*(?:[({!]\s*|(?:do|then|else|elif|time|sudo|env|command|nohup|exec)\s+|[A-Za-z_]\w*=\S*\s+)*"
                  r"(?:git\s+)?(?P<command>mv|cp|tee)(?=\s|$)")
MARK = "gate stands aside for the rest of the conversation"
STOPS = 3
AHEAD = "The gate also stops these"
SHOWN_ERROR = re.compile(r'"is_error"\s*:\s*true')

ACTS = {
    "commit": ("writing-commit-messages", "this commit"),
    "pr": ("writing-pr-descriptions", "this pull request"),
    "memory": ("maintaining-project-memory", "this memory write"),
    "dispatch": ("delegating-to-subagents", "this subagent dispatch"),
    "comment": ("verifying-before-sending", "this comment, review or new issue on an item or repository that is someone else's"),
    "plan": ("writing-plan-docs", "this plan, spec, findings or analysis document"),
    "feedback": ("addressing-review-feedback", "this read of a pull request's comments, reviews or review threads"),
    "prbody": ("writing-pr-descriptions", "this edit of a pull request's title or description"),
    "landing": ("landing-merged-work", "this merge or branch clean-up"),
}


def slashed(path):
    return path.replace("\\", "/")


def setting(path, key):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh).get(key)
    except (OSError, ValueError, AttributeError):
        return None


def memory_path(payload):
    """Where a session keeps memory: the projects store under the default
    config directory, under CLAUDE_CONFIG_DIR or under a remote memory
    directory, or a directory an override or the autoMemoryDirectory setting
    names outright. The setting is read from the user's, the project's and the
    local settings files, so a directory named in managed settings or on the
    command line is not seen."""
    home = slashed(os.path.expanduser("~"))
    config = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(home, ".claude")
    project = os.environ.get("CLAUDE_PROJECT_DIR") or payload.get("cwd") or ""
    stores = [r"/\.claude"] + [re.escape(slashed(os.environ[v]).rstrip("/"))
                               for v in ("CLAUDE_CONFIG_DIR", "CLAUDE_CODE_REMOTE_MEMORY_DIR")
                               if os.environ.get(v)]
    named = [os.environ.get("CLAUDE_COWORK_MEMORY_PATH_OVERRIDE"),
             setting(os.path.join(config, "settings.json"), "autoMemoryDirectory")]
    if project:
        named += [setting(os.path.join(project, ".claude", f), "autoMemoryDirectory")
                  for f in ("settings.json", "settings.local.json")]
    dirs = []
    for d in named:
        if not isinstance(d, str):
            continue
        if d.startswith("~/"):
            dirs.append(d.rstrip("/"))
            d = home + d[1:]
        d = slashed(d).rstrip("/")
        if ROOTED.match(d) and len(d) >= 3:
            dirs.append(d)
    alternatives = ["(?:%s)%s" % ("|".join(stores), STORE)] + [re.escape(d) for d in dirs]
    return re.compile(r"(?:%s)(?:/|$)" % "|".join(alternatives))


def writes_memory(raw, stripped, memory):
    for m in REDIRECT.finditer(stripped):
        rest = raw[m.end():].split(None, 1)
        if rest and memory.search(rest[0]):
            return True
    if IN_PLACE.search(stripped) and memory.search(raw):
        return True
    copy = COPY.search(stripped)
    if copy:
        try:
            words = shlex.split(raw[copy.start("command"):])
        except ValueError:
            return False
        words = words[:next((i for i, w in enumerate(words) if REDIRECT_WORD.match(w)), len(words))]
        args = [w for w in words[1:] if not w.startswith("-")]
        if words[0] == "tee":
            return any(memory.search(a) for a in args)
        targets = [w.split("=", 1)[1] for w in words if w.startswith("--target-directory=")]
        targets += [t for flag, t in zip(words, words[1:]) if flag == "-t"]
        if targets:
            return any(memory.search(t) for t in targets)
        return len(args) >= 2 and bool(memory.search(args[-1]))
    return False


def acts_of(payload):
    tool = payload.get("tool_name")
    tool_input = payload.get("tool_input")
    if not isinstance(tool_input, dict):
        return []
    if tool in ("Agent", "Task"):
        return ["dispatch"]
    if tool in ("Write", "Edit"):
        path = slashed(tool_input.get("file_path") or "")
        return ["memory"] if memory_path(payload).search(path) else []
    if tool != "Bash":
        return []
    command, stripped = blank(tool_input.get("command") or "")
    memory = memory_path(payload)
    acts = []
    start = 0
    for end in [m.start() for m in SEPARATOR.finditer(stripped)] + [len(stripped)]:
        seg, raw = stripped[start:end], command[start:end]
        start = end + 1
        if INERT.search(seg):
            continue
        if GIT_COMMIT.search(seg):
            acts.append("commit")
        if PR_CREATE.search(seg):
            acts.append("pr")
        if writes_memory(raw, seg, memory):
            acts.append("memory")
    return sorted(set(acts), key=list(ACTS).index)


def pilot_comment(payload, transcript):
    """["comment"] where the call posts prose on an item someone else opened, and only where
    DELIVERY_SKILLS_PILOT_ACTS names the act. Cheapest reads first, the forge's tool last: the
    posting forms, then the act's state, then whether the skill is already loaded, then whether
    any posting can be in at all, and only then the lookup. [] for anything undecided."""
    if not os.environ.get("DELIVERY_SKILLS_PILOT_ACTS") or payload.get("tool_name") != "Bash":
        return []
    import forge_lookup
    import pilot_acts
    command = str((payload.get("tool_input") or {}).get("command") or "")
    if "comment" not in pilot_acts.enabled(os.environ) or not pilot_acts.gh_posts(command):
        return []
    flag = stand_aside_file(payload, "comment")
    if os.path.exists(flag) and not stopped_call(flag) or skill_loaded(transcript, ACTS["comment"][0]):
        return []
    blind = pilot_acts.Transcript(None, ())
    if all(r.verdict == "out" for _, r in pilot_acts.comment_firings(command, blind)):
        return []
    forge = forge_lookup.build(payload, command, transcript, os.path.dirname(flag))
    if forge is None:
        return []
    return ["comment"] if any(r.verdict == "in" for _, r in pilot_acts.comment_firings(command, forge)) else []


def pilot_plan(payload):
    """["plan"] where the call writes a file whose name holds plan, spec, findings or analysis, or one under a plans or specs folder, and only where
    DELIVERY_SKILLS_PILOT_ACTS names the act. The path decides, and for a shell copy or dump the
    paths the conversation's transcripts show it writing, its subagents' among them: no lookup,
    and the act's state and the skill's load are read by `verdict`."""
    if not os.environ.get("DELIVERY_SKILLS_PILOT_ACTS"):
        return []
    import pilot_acts
    if "plan" not in pilot_acts.enabled(os.environ):
        return []
    main = payload.get("transcript_path") or ""
    base = main[:-len(".jsonl")] if main.endswith(".jsonl") else main
    family = [main] + sorted(glob.glob(os.path.join(glob.escape(base), "subagents", "*.jsonl"))) if main else []
    written = functools.partial(pilot_acts.written_here, family, payload.get("tool_use_id"))
    return ["plan"] if pilot_acts.plan_paths(payload.get("tool_name"), payload.get("tool_input"), written) else []


def pilot_pull_request(payload):
    """The acts among feedback, prbody and landing that a shell command performs, and only where
    DELIVERY_SKILLS_PILOT_ACTS names them. The command alone decides: no lookup, and the acts'
    state and the skills' load are read by `verdict`."""
    given = payload.get("tool_input")
    if not os.environ.get("DELIVERY_SKILLS_PILOT_ACTS") or not isinstance(given, dict):
        return []
    import pilot_acts
    return pilot_acts.shell_words(payload.get("tool_name"), given, pilot_acts.enabled(os.environ))


def own_transcript(payload):
    path = payload.get("transcript_path") or ""
    agent = payload.get("agent_id")
    if path and agent:
        base = path[:-len(".jsonl")] if path.endswith(".jsonl") else path
        return os.path.join(base, "subagents", "agent-%s.jsonl" % agent)
    return path


def transcript_reads(transcript, skills):
    """In one pass over the transcript: which of `skills` it records loaded, by a Skill call or a
    slash command, and whether a stop's result already carries the gate's list of acts ahead."""
    names = "|".join(re.escape(s) for s in skills)
    call = re.compile(r'"skill"\s*:\s*"(?:[\w-]+:)?(%s)"' % names)
    slash = re.compile(r"<command-name>/?(?:[\w-]+:)?(%s)</command-name>" % names)
    loaded, shown = set(), False
    try:
        with open(transcript, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if '"skill"' in line or "<command-name>" in line:
                    loaded.update(call.findall(line) + slash.findall(line))
                if AHEAD in line and "hook error" in line and SHOWN_ERROR.search(line):
                    shown = True
    except OSError:
        pass
    return loaded, shown


def skill_loaded(transcript, skill):
    return skill in transcript_reads(transcript, [skill])[0]


def stopped_call(flag):
    """The call a flag records a stop of, how many stops it has made and the
    stop's age in seconds; None where the flag records no stop. A flag written
    before stops were counted holds no count, and counts one."""
    try:
        with open(flag, encoding="utf-8") as fh:
            words = fh.read().split()
        age = time.time() - os.path.getmtime(flag)
    except OSError:
        return None
    if len(words) == 2:
        words.append("1")
    if len(words) != 3 or words[0] != "stopped" or not words[2].isdigit():
        return None
    return words[1], int(words[2]), age


def verdict(payload, act, transcript):
    """What the gate does with this call's `act`: ("sibling", None) to stop it
    as a call sent beside a stopped one, ("stop", flag state) to stop it and
    record that, ("pass", flag state or None) to let it through, recording the
    state where one is given. Reads, and writes nothing."""
    tool_use_id = payload.get("tool_use_id")
    call = tool_use_id if isinstance(tool_use_id, str) and re.fullmatch(r"\S+", tool_use_id) else None
    flag = stand_aside_file(payload, act)
    if os.path.exists(flag):
        stopped = stopped_call(flag)
        if not stopped:
            return "pass", None
        earlier, stops, age = stopped
        if earlier == call:
            return "sibling", None
        outcome = stop_outcome(transcript, earlier, MARK, age)
        if outcome == SIBLING:
            return "sibling", None
        if outcome == UNREAD and stops < STOPS and call and not skill_loaded(transcript, ACTS[act][0]):
            return "stop", "stopped %s %d" % (call, stops + 1)
        return "pass", "done"
    if skill_loaded(transcript, ACTS[act][0]):
        return "pass", "done"
    return "stop", "stopped %s 1" % call if call else "done"


def ahead(payload, transcript, stopped):
    """The sentence a conversation's first shown stop carries: the other acts the gate stops here,
    grouped by the skill that owns them, leaving out a skill this stop names, one loaded, and an
    act the gate has already stopped or passed. "" where none is left, or where a stop carrying it
    is already in the transcript; a stop whose result another hook's reason replaced carries it
    again, since the session never read it."""
    acts = ["commit", "pr", "memory", "dispatch"]
    if os.environ.get("DELIVERY_SKILLS_PILOT_ACTS"):
        import pilot_acts
        acts += [a for a in ACTS if a not in acts and a in pilot_acts.enabled(os.environ)]
    named = {ACTS[a][0] for a in stopped}
    owners = {}
    for act in acts:
        skill, what = ACTS[act]
        if skill not in named and not os.path.exists(stand_aside_file(payload, act)):
            noun = what.replace("this ", "an " if what[5] in "aeiou" else "a ", 1)
            owners.setdefault(skill, []).append(noun)
    if not owners:
        return ""
    loaded, shown = transcript_reads(transcript, owners)
    owners = {s: nouns for s, nouns in owners.items() if s not in loaded}
    if shown or not owners:
        return ""
    listed = ["%s (`delivery-skills:%s`)" % (" or ".join(nouns), s) for s, nouns in owners.items()]
    return (" %s, once each until its skill loads: %s. Load now, beside what this stop names, those "
            "that own an act you will make yourself in this conversation, so that act is not stopped "
            "later; leave the rest." % (AHEAD, "; ".join(listed)))


def stops_dispatch(payload):
    """Whether the gate stops this dispatch, read from the state it keeps;
    for the hooks that stand back from a call the gate stops, the harness
    showing the session one reason of two."""
    return verdict(payload, "dispatch", own_transcript(payload))[0] != "pass"


def stand_aside_file(payload, act):
    key = "%s-%s-%s" % (payload.get("session_id"), payload.get("agent_id") or "main", act)
    return os.path.join(tempfile.gettempdir(), "delivery-skills-gate", re.sub(r"[^\w.-]", "_", key)[:160])


def record(path, state="done"):
    """Write a flag whole: a reader sees the state before or the state after,
    never the empty file an in-place write passes through."""
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with tempfile.NamedTemporaryFile("w", dir=os.path.dirname(path), delete=False) as fh:
            fh.write(state + "\n")
        os.replace(fh.name, path)
        return True
    except OSError:
        return False


def main():
    try:
        payload = json.load(sys.stdin)
    except Exception:
        return 0
    if not isinstance(payload, dict) or not payload.get("session_id"):
        return 0
    transcript = own_transcript(payload)
    stops, siblings = [], []
    for act in acts_of(payload) + pilot_comment(payload, transcript) + pilot_plan(payload) + pilot_pull_request(payload):
        action, state = verdict(payload, act, transcript)
        if action == "sibling":
            stops.append(act)
            siblings.append(act)
        elif action == "stop":
            if record(stand_aside_file(payload, act), state):
                stops.append(act)
        elif state:
            record(stand_aside_file(payload, act), state)
    if not stops:
        return 0
    if stops == siblings and len(stops) == 1:
        skill, what = ACTS[stops[0]]
        why = ("%s too: it was sent in the same message as one stopped until `delivery-skills:%s` "
               "loads, so it was written before that skill was read. Call the Skill tool with "
               "`delivery-skills:%s`, follow it, then run it again - rewritten where the skill "
               "changes it." % (what, skill, skill))
    elif len(stops) == 1:
        skill, what = ACTS[stops[0]]
        why = ("%s once, because `delivery-skills:%s` owns it and this conversation has not "
               "loaded it. Call the Skill tool with `delivery-skills:%s`, follow it, then run the "
               "act again - rewritten where the skill changes it." % (what, skill, skill))
    else:
        written = payload.get("tool_name") in ("Write", "Edit")
        what, again = ("this write", "make the write again") if written else ("this command", "run the command again")
        grouped = {}
        for a in stops:
            grouped.setdefault(ACTS[a][0], []).append(ACTS[a][1])
        owners = " and ".join("`delivery-skills:%s` owns %s" % (s, " and ".join(w)) for s, w in grouped.items())
        resent = [ACTS[a][1] for a in stops if a in siblings]
        many = len(grouped) > 1
        why = "%s%s, because %s, and this conversation has %s" % (
            what, "" if resent else " once", owners, "loaded none of them" if many else "not loaded it")
        if resent:
            why += ("; %s %s sent in the same message as a call already stopped, so %s written "
                    "before the skill was read" % (" and ".join(resent),
                                                   "were" if len(resent) > 1 else "was",
                                                   "they were" if len(resent) > 1 else "it was"))
        why += (". Call the Skill tool with %s, follow %s, then %s - rewritten where the skill%s change%s it."
                % ("each" if many else "it", "them" if many else "it", again,
                   "s" if many else "", "" if many else "s"))
    skills = " and ".join("`%s`" % skill for skill in dict.fromkeys(ACTS[a][0] for a in stops))
    sys.stdout.write(json.dumps({
        "systemMessage": (
            "delivery-skills paused %s so the session can load %s first and run it again. "
            "Claude Code labels every hook stop a \"hook error\"; nothing failed, and once the "
            "session has been shown why and run it again, this act is not paused again in "
            "this conversation." % (what, skills)
        ),
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": (
                "Not an error: delivery-skills stops %s From its retry on the gate stands "
                "aside for the rest of the conversation; where no Skill tool is available, run the act again as it "
                "was.%s" % (why, ahead(payload, transcript, stops) if stops != siblings else "")
            ),
        }
    }))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
