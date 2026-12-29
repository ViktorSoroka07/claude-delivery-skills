#!/usr/bin/env python3
"""Fixture suite for skill-reach.py. Every transcript is built here from invented
records. Prints one PASS or FAIL line per assertion and exits non-zero on any FAIL.

    python3 scripts/test_skill_reach.py
"""
import datetime
import itertools
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "skill-reach.py")
FAILURES = []

DAY = datetime.date(2030, 1, 15)
IDS = itertools.count(1)
COMMITS = "writing-commit-messages", "commit"
PLANS = "writing-plan-docs", "plan_doc_write"


def check(label, ok, detail=""):
    print("%s: %s" % ("PASS" if ok else "FAIL", label))
    if not ok:
        FAILURES.append(label)
        if detail:
            print("  " + detail.replace("\n", "\n  "))


def listing(*names):
    return {"type": "attachment", "attachment": {
        "type": "skill_listing", "names": list(names or ["delivery-skills:invented"]), "content": ""}}


def brief():
    return {"type": "attachment", "attachment": {
        "type": "hook_additional_context", "content": ["delivery-skills is installed. Invented."]}}


def prompt(text, origin="human", **more):
    return dict({"type": "user", "origin": {"kind": origin}, "message": {"content": text}}, **more)


def queued(text):
    return {"type": "attachment", "attachment": {
        "type": "queued_command", "origin": {"kind": "human"}, "prompt": text}}


def tool(name, message=None, use=None, **given):
    number = next(IDS)
    return {"type": "assistant", "message": {"id": message or "m%d" % number, "content": [
        {"type": "tool_use", "id": use or "t%d" % number, "name": name, "input": given}]}}


def skill(name, **where):
    return tool("Skill", skill=name, **where)


def bash(command, **where):
    return tool("Bash", command=command, **where)


def write(path, **more):
    return tool("Write", file_path=path, **dict({"content": "invented"}, **more))


def commit(**where):
    return bash("git commit -m invented", **where)


def failed(use):
    return {"type": "user", "message": {"content": [
        {"type": "tool_result", "tool_use_id": use, "is_error": True, "content": "invented"}]}}


def answered(use, text):
    return {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": use, "content": text}]}}


def stopped(use, owner="writing-commit-messages", ahead=""):
    reason = ("PreToolUse:Bash hook error: Not an error: delivery-skills stops this act once, because "
              "`delivery-skills:%s` owns it and this conversation has not loaded it.%s" % (owner, ahead))
    return {"type": "user", "message": {"content": [
        {"type": "tool_result", "tool_use_id": use, "is_error": True, "content": reason}]}}


def typed_skill(name, origin=None):
    typed = {"type": "user", "uuid": "c-" + name, "message": {"content":
             "<command-message>%s</command-message>\n<command-name>/%s</command-name>" % (name, name)}}
    if origin:
        typed["origin"] = {"kind": origin}
    return [typed, {"type": "user", "parentUuid": "c-" + name, "isMeta": True, "message": {"content": [
        {"type": "text", "text": "Base directory for this skill: /x"}]}}]


class Store:
    def __init__(self, root):
        self.config = root
        self.projects = os.path.join(root, "projects")

    def add(self, name, records, project="-invented-app", day=DAY, raw="", agent_of=None, plugin=True,
            later=None, answers=True, entry=None):
        """`later`: the day the last record is stamped, where it is not the first record's. `entry`: the
        entrypoint every record carries."""
        records = ([listing()] if plugin else []) + [dict(r, entrypoint=entry) if entry else r for r in records]
        if answers and not any(r.get("type") == "assistant" for r in records):
            records.append({"type": "assistant", "message": {"id": "said", "content": []}})
        stamp = day.isoformat() + "T10:00:00.000Z"
        folder = os.path.join(self.projects, project)
        if agent_of:
            folder = os.path.join(folder, agent_of, "subagents")
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, name + ".jsonl")
        with open(path, "w", encoding="utf-8") as f:
            stamps = [stamp] * (len(records) - 1) + [(later or day).isoformat() + "T10:00:00.000Z"]
            f.write("".join(json.dumps(dict(r, timestamp=t)) + "\n" for r, t in zip(records, stamps)) + raw)
        return path


def run(store, *args, window=True, launchers=""):
    env = dict(os.environ, CLAUDE_CONFIG_DIR=store.config, PYTHONIOENCODING="utf-8",
               DELIVERY_SKILLS_SESSION_LAUNCHERS=launchers)
    dates = ["--since", DAY.isoformat(), "--until", DAY.isoformat()] if window else []
    return subprocess.run([sys.executable, SCRIPT, *dates, *args], capture_output=True, text=True,
                          encoding="utf-8", env=env)


def detail(done):
    return "exit %d\nstdout:\n%s\nstderr:\n%s" % (done.returncode, done.stdout, done.stderr)


def cells(done, title, key):
    """The cells after `key` on its row of the table headed `title`, or None."""
    lines = done.stdout.split("\n")
    at = next((i for i, line in enumerate(lines) if line.startswith(title)), None)
    if at is None:
        return None
    head = next((i for i in range(at, len(lines)) if lines[i].startswith("skill ")), len(lines))
    for line in lines[head + 2:]:
        if not line.strip():
            break
        row = re.split(r"\s{2,}", line.rstrip())
        if tuple(row[:len(key)]) == key:
            return row[len(key):]
    return None


def reach(done, owner, kind="main"):
    """did the act, loaded before, loaded at all, neighbour split"""
    found = cells(done, "Reach:", owner + (kind,))
    return found[:3] + found[4:5] if found else None


def caught(done, owner, kind="main"):
    """the gate-caught cell"""
    found = cells(done, "Reach:", owner + (kind,))
    return found[3] if found else None


def by(done, owner, kind, source):
    """did the act, loaded before, gate caught, in the by-source table"""
    found = cells(done, "Reach by source", owner + (kind, source))
    return found[:3] if found else None


def first(row):
    return row[0] if row else None


def last(row):
    return row[-1] if row else None


def asked(done, owner):
    """asked, asked and loaded, did the act without it, of those asked"""
    return cells(done, "Requests", owner)


def named(done, owner):
    """calls naming it, subagents named and loaded, subagents not named and loaded"""
    return cells(done, "Dispatch prompts", owner)


def expect(label, done, got, want):
    check(label, done.returncode == 0 and got == want, "got %r, wanted %r\n%s" % (got, want, detail(done)))


def refuses(label, done, wording):
    ok = done.returncode != 0 and not done.stdout and len(done.stderr.splitlines()) == 1 and wording in done.stderr
    check(label, ok, detail(done))


def header(label, done, *wording):
    check(label, done.returncode == 0 and all(w in done.stdout for w in wording), detail(done))


def with_store(test):
    with tempfile.TemporaryDirectory() as root:
        test(Store(root))


def loads(store):
    store.add("before", [skill("delivery-skills:writing-commit-messages"), commit()])
    store.add("after", [commit(), skill("writing-commit-messages")])
    store.add("beside", [skill("writing-commit-messages", message="one"), commit(message="one")])
    store.add("never", [commit()])
    store.add("refused", [skill("writing-commit-messages", use="x1"), failed("x1"), commit()])
    store.add("typed", typed_skill("delivery-skills:writing-commit-messages") + [commit()])
    done = run(store)
    expect("a load counts as before only from an earlier message than the act, a failed call is no load, "
           "a typed command is one", done, reach(done, COMMITS), ["6", "2 (33%)", "4 (67%)", "-"])


def gated(store):
    owner = "writing-commit-messages"
    store.add("retried", [commit(use="a1"), stopped("a1"), skill(owner), commit(use="a2")])
    store.add("abandoned", [commit(use="b1"), stopped("b1")])
    store.add("own-failure", [commit(use="c1"), failed("c1"), commit(use="c2")])
    store.add("own-failure-only", [commit(use="d1"), failed("d1")])
    store.add("first-time", [skill(owner), commit(use="e1")])
    store.add("other-gate", [commit(use="f1"), stopped("f1", "writing-pr-descriptions"), commit(use="f2")])
    store.add("unanswered", [commit(use="g1")])
    done = run(store)
    expect("a stop that was retried is the act, placed at the stopped attempt so the forced load is not "
           "before it; a stop never retried and a failure never retried are no act; a failure then a run is",
           done, reach(done, COMMITS), ["5", "1 (20%)", "2 (40%)", "-"])
    expect("the gate's catches are the first attempts it stopped for this skill, among those that did the act",
           done, caught(done, COMMITS), "1 (20%)")
    expect("a skill no gate owns, and an act the gate does not stop, has no catches column", done,
           [caught(done, ("tracking-open-asks", "conversation")), caught(done, ("writing-pr-descriptions", "pr_body_edit"))],
           ["-", "-"])
    store.add("hooked", [tool("Agent", prompt="a", use="h1"), stopped("h1", "delegating-to-subagents"),
                         tool("Agent", prompt="a", use="h2"), tool("Agent", prompt="a", use="h3"),
                         tool("Agent", prompt="a", use="h4"), tool("Agent", prompt="a", use="h5")])
    store.add("three-ran", [tool("Agent", prompt="a", use="i1"), stopped("i1", "delegating-to-subagents"),
                            tool("Agent", prompt="a", use="i2"), tool("Agent", prompt="a", use="i3"),
                            tool("Agent", prompt="a", use="i4")])
    store.add("failed-dispatch", [tool("Agent", prompt="a", use="j1"), failed("j1"),
                                  tool("Agent", prompt="a", use="j2"), tool("Agent", prompt="a", use="j3"),
                                  tool("Agent", prompt="a", use="j4"), tool("Agent", prompt="a", use="j5")])
    done = run(store)
    expect("the fourth dispatch is the fourth that ran, a stopped or failed one not counting",
           done, first(reach(done, ("budgeting-agentic-work", "dispatch4"))), "2")
    header("the dispatches counted are the ones that ran", done, "11 dispatch calls")


def listed_ahead(store):
    chain = 'git commit -m x && gh issue comment 7 --repo octo/widgets --body "The cache key ignores the locale."'
    ahead = (" The gate also stops these, once each until its skill loads: a comment on an item someone else "
             "opened (`delivery-skills:verifying-before-sending`). Load now, beside what this stop names, those "
             "that own an act you will make yourself in this conversation, so that act is not stopped later; "
             "leave the rest.")
    store.add("listed", [bash(chain, use="k1"), stopped("k1", ahead=ahead), skill("writing-commit-messages"),
                         bash(chain, use="k2")])
    done = run(store)
    expect("a skill a stop only lists among the acts ahead is no skill the gate stopped the call for",
           done, first(reach(done, COMMENTS)), "0")


def check_stopped(use):
    reason = ("PreToolUse:Write hook error: Not an error: delivery-skills stops this first edit of a test, fixture, "
              "probe or grader file once, because this conversation has not read the plugin's notes on building a "
              "check that can fail. Read `/x/skills/checking-before-merge/references/building-a-check.md` with the "
              "Read tool, follow it, then run the edit again.")
    return {"type": "user", "message": {"content": [
        {"type": "tool_result", "tool_use_id": use, "is_error": True, "content": reason}]}}


def view(use, login, number=1, repo="octo/widgets"):
    """A call that views an item and the result that shows who opened it."""
    return [bash("gh issue view %d --repo %s --json author" % (number, repo), use=use),
            answered(use, json.dumps({"author": {"login": login}}))]


def say(number=1, repo="octo/widgets", **where):
    return bash('gh issue comment %d --repo %s --body "The cache key ignores the locale."' % (number, repo), **where)


COMMENTS = "verifying-before-sending", "pilot_comment"
CHECKS = "building-a-check", "pilot_check"
NOTES = "/plugin/skills/checking-before-merge/references/building-a-check.md"
FORMER_NOTES = "/plugin/skills/implementation-gates/references/building-a-check.md"


def pilot_comment(store):
    gate = "verifying-before-sending"
    store.add("stopped", [say(use="a1"), stopped("a1", gate), skill(gate), say(use="a2")])
    store.add("abandoned", [say(use="b1"), stopped("b1", gate)])
    store.add("unaided", [skill(gate)] + view("u1", "alice") + [say()])
    store.add("theirs", view("v1", "alice") + [say()])
    store.add("own", view("v2", "poster-a") + [say()])
    store.add("other-account", view("v3", "Poster-B") + [say()])
    store.add("bot", view("v4", "buildbot[bot]") + [say()])
    store.add("created", [bash('gh issue create --title t --body "A body here."', use="c1"),
                          answered("c1", "https://github.com/octo/widgets/issues/1\n"), say()])
    store.add("unknown", [say(number=7)])
    store.add("variable", [bash('gh issue comment $N --repo octo/widgets --body "The cache key ignores the locale."')])
    store.add("quoted", view("v5", "alice") + [bash("echo 'gh issue comment 1 --repo octo/widgets --body \"x y z\"'")])
    done = run(store, "--accounts", "poster-a,poster-b")
    expect("a comment is the act where a stop retried it, or where the transcript shows another person opened the "
           "item; an own item, a bot's, an unknown number and a variable are not, and a stop never retried is not",
           done, reach(done, COMMENTS), ["3", "1 (33%)", "2 (67%)", "0 of 1"])
    expect("the gate's catch is the first attempt it stopped", done, caught(done, COMMENTS), "1 (33%)")
    done = run(store)
    expect("with no accounts named the transcript's opener is not compared with anyone, so only a stop counts",
           done, first(reach(done, COMMENTS)), "1")
    store.add("bare", view("v6", "alice", repo="elsewhere/gadgets") + [bash('gh issue comment 1 --body "The cache key ignores the locale."')])
    done = run(store, "--accounts", "poster-a", "--home", "elsewhere/gadgets")
    expect("a number with no repository is the one --home names", done, first(reach(done, COMMENTS)), "5")


def pilot_where(store):
    def at(folder, view, command="gh issue view 1 --json author"):
        records = [bash(command, use=view), answered(view, json.dumps({"author": {"login": "alice"}})),
                   bash('gh issue comment 1 --body "The cache key ignores the locale."')]
        return [dict(r, cwd=folder) for r in records]
    store.add("same-folder", at("/w/app", "w1"))
    store.add("viewed-elsewhere", at("/w/other", "w2")[:2] + at("/w/app", "w3")[2:])
    store.add("moved", at("/w/app", "w4", "cd ../other && gh issue view 1 --json author"))
    done = run(store, "--accounts", "poster-a", "--home", "octo/widgets")
    expect("a view that names no repository is the opener's evidence only for a comment made in the folder it ran in, "
           "with no folder change in it", done, first(reach(done, COMMENTS)), "1")


def pilot_check(store):
    stops = lambda use: [write("/w/tests/a.test.ts", use=use), check_stopped(use)]  # noqa: E731
    store.add("retried", stops("a1") + [tool("Read", file_path=NOTES, use="r1"), answered("r1", "notes"),
                                        write("/w/tests/a.test.ts", use="a2")])
    store.add("abandoned", stops("b1"))
    store.add("read-first", [tool("Read", file_path=FORMER_NOTES, use="r2"), answered("r2", "notes"), write("/w/tests/a.test.ts")])
    store.add("read-failed", [tool("Read", file_path=NOTES, use="r3"), failed("r3"), write("/w/tests/a.test.ts")])
    store.add("other-file", [tool("Read", file_path="/plugin/skills/checking-before-merge/SKILL.md", use="r4"),
                             answered("r4", "x"), write("/w/tests/a.test.ts")])
    store.add("source", [write("/w/src/cache.ts")])
    store.add("redirect", [bash("cat > tests/probe_a.py <<'EOT'\nprint(1)\nEOT")])
    done = run(store)
    expect("a check file is the act, written by the tool or by a redirect; a stop retried is the act placed at the stop; "
           "the notes read before the first attempt are loaded before it, a failed read or another file's is not",
           done, reach(done, CHECKS), ["5", "1 (20%)", "2 (40%)", "0 of 3"])
    expect("the gate's catch is a stop whose reason names no skill", done, caught(done, CHECKS), "1 (20%)")


def by_source(store):
    store.add("worker", [commit()], entry="sdk-cli")
    store.add("desk", [commit()], entry="claude-desktop")
    store.add("terminal", [skill("writing-commit-messages"), commit()], entry="cli")
    store.add("unmarked", [commit()])
    store.add("worker-agent", [commit()], agent_of="worker", entry="sdk-cli")
    done = run(store)
    expect("the reach is split by where the session ran: a worker is sdk-cli, a desktop or terminal session is interactive",
           done, [by(done, COMMITS, "main", s) for s in ("worker", "interactive", "unknown")],
           [["1", "0 (0%)", "0 (0%)"], ["2", "1 (50%)", "0 (0%)"], ["1", "0 (0%)", "0 (0%)"]])
    expect("a subagent carries its own entrypoint", done, by(done, COMMITS, "sub", "worker"), ["1", "0 (0%)", "0 (0%)"])
    header("the source table says what a worker is without naming the tool that runs them", done,
           "A worker is sdk-cli (a headless runner's sessions)")


def shell_text(store):
    store.add("real", [commit()])
    store.add("quoted", [bash("echo 'git commit -m x'")])
    store.add("heredoc", [bash("cat <<'EOF'\ngit commit -m x\nEOF")])
    store.add("help", [bash("git commit --help")])
    store.add("longer", [bash("git commit-tree HEAD")])
    done = run(store)
    expect("a commit only quoted, in a heredoc, asked help for or a longer subcommand is no act",
           done, reach(done, COMMITS), ["1", "0 (0%)", "0 (0%)", "-"])


def presence(store):
    store.add("listed", [commit()])
    store.add("briefed", [brief(), commit()], plugin=False)
    store.add("without", [commit()], plugin=False)
    store.add("other-plugin", [listing("another:thing"), commit()], plugin=False)
    store.add("listed-in-text", [{"type": "attachment", "attachment": {
        "type": "skill_listing", "names": [], "content": "- delivery-skills:invented: a skill"}}, commit()], plugin=False)
    store.add("quoting", [{"type": "attachment", "attachment": {
        "type": "file", "content": "delivery-skills is installed. quoted"}}, commit()], plugin=False)
    done = run(store)
    expect("without --plugin-only every conversation counts", done, first(reach(done, COMMITS)), "6")
    done = run(store, "--plugin-only")
    expect("--plugin-only keeps a listing by name or by its text, or an injected brief, not a file that quotes one",
           done, first(reach(done, COMMITS)), "3")
    header("the title says the table is of plugin conversations", done, "plugin present only")


def window(store):
    for n, shift in enumerate((-1, 0, 2, 3)):
        store.add("d%d" % n, [commit()], day=DAY + datetime.timedelta(days=shift))
    done = run(store, "--since", DAY.isoformat(), "--until", (DAY + datetime.timedelta(days=2)).isoformat())
    expect("the window is inclusive on each conversation's first date", done, first(reach(done, COMMITS)), "2")
    done = run(store)
    expect("a one-day window", done, first(reach(done, COMMITS)), "1")


def default_window(store):
    # UTC, as the script takes today: the local date differs from it for hours each day.
    today = datetime.datetime.now(datetime.timezone.utc).date()
    store.add("recent", [commit()], day=today - datetime.timedelta(days=1))
    store.add("today", [commit()], day=today)
    store.add("old", [commit()], day=today - datetime.timedelta(days=40))
    done = run(store, window=False)
    expect("with no dates the last thirty days are read, today included", done, first(reach(done, COMMITS)), "2")


def dating(store):
    store.add("long", [commit()], later=DAY + datetime.timedelta(days=5))
    store.add("began-before", [commit()], day=DAY - datetime.timedelta(days=5), later=DAY)
    done = run(store)
    expect("a conversation is placed by its first record, not its last", done, first(reach(done, COMMITS)), "1")
    done = run(store, "--since", (DAY + datetime.timedelta(days=5)).isoformat(),
               "--until", (DAY + datetime.timedelta(days=5)).isoformat(), window=False)
    refuses("and not by a later one", done, "no conversation")


def link(folder, name):
    """A second name for a folder: on Windows a junction, since a symbolic link there needs a right few accounts have."""
    if os.name == "nt":
        import _winapi
        _winapi.CreateJunction(folder, name)
    else:
        os.symlink(folder, name)


def discovery(store):
    store.add("kept", [commit()])
    for project in ("-private-tmp-x", "-Users-someone-eval-rounds-y", "-invented-scratch", "-private-var-folders-q-T-z",
                    "-Users-someone-side-session-notes-w"):
        store.add("left", [commit()], project=project)
    store.add("agent-a", [commit()], agent_of="kept")
    link(os.path.join(store.projects, "-invented-app"), os.path.join(store.projects, "-invented-link"))
    done = run(store)
    expect("eval and scratch folders are left out and a linked folder is read once",
           done, reach(done, COMMITS), ["1", "0 (0%)", "0 (0%)", "-"])
    expect("a subagent is counted apart from the main conversations",
           done, reach(done, COMMITS, "sub"), ["1", "0 (0%)", "0 (0%)", "-"])
    header("the header counts what was read and what was reached twice", done,
           "1 main and 1 subagent", "2 paths reached a file already read")


def project(store):
    store.add("a", [commit()], project="-invented-app")
    store.add("b", [commit()], project="-invented-tool")
    done = run(store, "--project", "invented-tool")
    expect("--project keeps one project folder's conversations", done, first(reach(done, COMMITS)), "1")


def neighbours(store):
    store.add("owned", [skill("writing-plan-docs"), write("/p/docs/plan.md")])
    store.add("near", [skill("superpowers:writing-plans"), write("/p/docs/the-spec.md")])
    store.add("late", [write("/p/plan.md"), skill("brainstorming")])
    store.add("alone", [write("/p/findings.md")])
    store.add("other", [write("/p/readme.md")])
    done = run(store)
    expect("the gap is split by whether a neighbour was loaded before the act, and which",
           done, reach(done, PLANS), ["4", "1 (25%)", "1 (25%)", "1 of 3 (writing-plans 1)"])


def acts(store):
    store.add("memory", [write("/h/.claude/projects/-x/memory/a.md")])
    store.add("four", [tool("Agent", prompt="a") for _ in range(4)])
    store.add("three", [tool("Agent", prompt="a") for _ in range(3)])
    store.add("flow", [tool("Workflow", script="a")])
    store.add("started", [tool("mcp__ccd_session__start_session", title="a")])
    store.add("threads", [bash("gh api repos/o/r/pulls/7/comments")])
    store.add("queried", [bash("gh api graphql -f query='{ reviewThreads { comments { nodes { body } } } }'")])
    store.add("counted", [bash("gh api graphql -f query='{ reviewThreads { isResolved } }' --jq length"),
                          bash("gh api repos/o/r/pulls/7/comments --jq length")])
    store.add("posted", [bash("gh pr comment 7 --body hi")])
    store.add("pr", [bash("gh pr create --fill"), bash("gh pr edit 7 --title t")])
    store.add("tidy", [bash("git -C /r branch -d old")])
    store.add("commented", [write("/p/a.py", content="x = 1\n# why\n")])
    store.add("uncommented", [tool("Edit", file_path="/p/a.py", old_string="# why\nx = 1", new_string="# why\nx = 2")])
    done = run(store)
    got = {owner: first(reach(done, owner)) for owner in (
        ("maintaining-project-memory", "memory_write"), ("delegating-to-subagents", "dispatch"),
        ("budgeting-agentic-work", "dispatch4"), ("coordinating-sessions", "session_start"),
        ("addressing-review-feedback", "feedback_read+feedback_asked"),
        ("verifying-before-sending", "outward_comment"), ("writing-pr-descriptions", "pr_create"),
        ("writing-pr-descriptions", "pr_body_edit"), ("landing-merged-work", "merge+branch_cleanup"),
        ("writing-code-comments", "comment_written"))}
    expect("each act is found by its own detector", done, list(got.values()),
           ["1", "2", "2", "1", "2", "1", "1", "1", "1", "1"])
    expect("every conversation is the brief's skill's act", done,
           reach(done, ("tracking-open-asks", "conversation")), ["13", "-", "0 (0%)", "-"])


LANDINGS = "landing-merged-work", "merge+branch_cleanup"


def more_acts(store):
    store.add("cmux", [bash("cmux new-workspace --name x")])
    store.add("cmux-chat", [bash("cmux agents chat new --model opus --name x -- p")])
    store.add("cmux-agent", [bash("cmux agent new x -m claude/opus -- p")])
    store.add("cmux-script", [tool("mcp__cmux__cmux_exec", script="await cmux.agents_chat_new({model: 'opus', prompt: 'p'});")])
    store.add("cmux-typed", [tool("mcp__my-mux__cmux_exec",
                                  script="await cmux.terminal_input_write({terminal: t, text: 'launch-claude sonnet\\n'});")])
    store.add("cmux-server", [tool("mcp__cmux__cmux_exec", script="await cmux.workspace_create({name: 's', shell: 'sh serve.sh'});")])
    store.add("cmux-reads", [tool("mcp__cmux__cmux_exec", script="return await cmux.terminal_screen_read({terminal: t});")])
    store.add("cmux-report", [bash("cmux agents chat send 0a1b2c3d -- 'worker x: done'")])
    store.add("posted-api", [bash("gh api repos/o/r/issues/7/comments -f body='hi'")])
    store.add("replied-api", [bash("gh api repos/o/r/pulls/7/comments/9/replies --input body.json")])
    store.add("read-api", [bash("gh api repos/o/r/pulls/7/comments")])
    store.add("plans-folder", [write("/p/docs/plans/q/briefs/unit-2.md")])
    store.add("specs-folder", [write("/p/specs/notes.md")])
    store.add("plain-doc", [write("/p/docs/readme.md")])
    done = run(store, launchers="launch-claude")
    got = [first(reach(done, owner)) for owner in (
        ("coordinating-sessions", "session_start"), ("verifying-before-sending", "outward_comment"),
        ("addressing-review-feedback", "feedback_read+feedback_asked"), ("writing-plan-docs", "plan_doc_write"))]
    expect("cmux starts a session by five routes, and a server, a screen read and a report start none; a gh api post is a comment and no read; a plans or specs folder holds plan docs",
           done, got, ["5", "2", "1", "2"])


def plan_doc_shapes_left_out(store):
    scratch = "/private/tmp/claude-501/-p/session/scratchpad/"
    store.add("owned", [write("/p/docs/plans/q.md")])
    store.add("release-notes", [write("/p/docs/plans/release-notes-1.2.3.md")])
    store.add("release-notes-shouted", [write("/p/docs/plans/RELEASE_NOTES.md")])
    store.add("release-folder-notes", [write("/p/docs/plans/release-1.2.0/notes.md")])
    store.add("release-folder-notes-windows", [write("C:\\p\\docs\\plans\\release-v1.2\\notes.md")])
    store.add("scratchpad", [write(scratch + "saved-plan-review.md"), write(scratch + "CLAUDE.md")])
    done = run(store)
    expect("release notes and a session's scratchpad files are no plan documents",
           done, first(reach(done, PLANS)), "1")
    expect("a file left out of the plan documents still counts as what else it is",
           done, first(reach(done, ("verifying-before-sending", "skill_prose_write"))), "1")


def plan_doc_near_misses(store):
    store.add("plan-for-the-notes", [write("/p/docs/plans/release-notes-plan.md")])
    store.add("findings-about-the-notes", [write("/p/docs/plans/findings-release-notes.md")])
    store.add("unversioned-folder", [write("/p/docs/plans/release-2-migration/notes.md")])
    store.add("other-file-in-release", [write("/p/docs/plans/release-1.2.0/upgrade.md")])
    store.add("own-scratchpad-folder", [write("/p/scratchpad/plan.md")])
    store.add("ledger-named-claude", [write("/p/claude-501/docs/plans/q.md")])
    done = run(store)
    expect("a name or folder that only resembles a left-out shape is still a plan document",
           done, first(reach(done, PLANS)), "6")


def segments(store):
    store.add("help-then-open", [bash("git commit --help && gh pr create --fill")])
    store.add("piped", [bash("git log | head -3; git commit -m x")])
    store.add("only-help", [bash("git commit --help; gh pr create --dry-run")])
    done = run(store)
    expect("a command is split at its separators, so an inert segment hides none of the others",
           done, [first(reach(done, COMMITS)), first(reach(done, ("writing-pr-descriptions", "pr_create")))],
           ["1", "1"])


def typed_origins(store):
    store.add("meta", [prompt("commit this", isMeta=True), commit()])
    store.add("summary", [prompt("commit this", isCompactSummary=True), commit()])
    store.add("sidechain", [prompt("commit this", isSidechain=True), commit()])
    store.add("shell-input", [prompt("<bash-input>git commit -m x</bash-input> commit this"), commit()])
    store.add("slash", [prompt("<command-name>/commit</command-name> commit this"), commit()])
    store.add("command-output", [prompt("<local-command-stdout>commit this</local-command-stdout>"), commit()])
    store.add("plain", [prompt("commit this"), commit()])
    done = run(store)
    expect("a meta, summary or sidechain record, shell input, a slash command and command output are no request",
           done, asked(done, COMMITS), ["1", "0", "7", "1"])


def unanswered(store):
    store.add("answered", [commit()])
    store.add("only-a-prompt", [prompt("hello")], answers=False)
    done = run(store)
    expect("a transcript with no assistant record is no conversation", done,
           first(reach(done, ("tracking-open-asks", "conversation"))), "1")


def code_edits(store):
    path = os.path.join(store.config, "local.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump([{"skill": "invented-bar", "acts": ["code_edit"]}], f)
    for ext in ("py", "ts", "tsx", "js", "jsx", "cs", "go", "rs", "java", "kt", "swift", "sh", "rb", "sql"):
        store.add("code-" + ext, [write("/p/a." + ext)])
    for ext in ("md", "json", "txt", "yml"):
        store.add("other-" + ext, [write("/p/a." + ext)])
    done = run(store, "--local", path)
    expect("code is the fourteen extensions, nothing else", done, first(reach(done, ("invented-bar", "code_edit"))), "14")
    for name, body, want in (("hash", "# why\nx = 1\n", 1), ("slashes", "// why\nx = 1\n", 1), ("block", "/* why */\nx = 1\n", 1),
                             ("stars", "/**\n * why\n */\nx = 1\n", 1), ("shebang", "#!/bin/sh\nx=1\n", 0),
                             ("trailing", "x = 1  # why\n", 0), ("none", "x = 1\n", 0)):
        got = acted_at([write("/p/a.py", content=body)])
        check("comment lines are #, //, /* and * ; a shebang or a trailing comment is none: " + name,
              len(got) == want, "got %r" % got)


def landings(store):
    for name, command in {
            "gh": "gh pr merge 7 --squash", "az": "az repos pr update --id 7 --status completed",
            "branch": "git merge --no-ff feature/done", "fast": "git -C /r merge --ff-only done-branch",
            "message": "git merge -m 'land it' feature/done", "ref-then-chain": "git merge feature/done && git push"}.items():
        store.add("lands-" + name, [bash(command)])
    done = run(store)
    expect("a landing is gh pr merge, an az completion, or a merge of a finished branch",
           done, first(reach(done, LANDINGS)), "6")
    for name, command in {
            "sync": "git merge origin/main", "sync-ff": "git merge --ff-only origin/main", "fetched": "git merge FETCH_HEAD",
            "from-main": "git merge main", "upstream": "git -C /r merge upstream/develop", "unfinished": "git merge --abort",
            "test-merge": "git merge --no-commit feature/x", "base": "git merge-base HEAD main",
            "pr-update": "az repos pr update --id 7 --title t", "quoted": "echo 'gh pr merge 7'",
            "ff-mixed": "git merge --ff-only feature/x origin/main", "auto": "gh pr merge 7 --auto --squash",
            "disarm": "gh pr merge 7 --disable-auto", "az-auto": "az repos pr update --id 7 --auto-complete true",
            "tracking": "git merge @{u}", "tracking-main": "git merge --ff-only main@{upstream}"}.items():
        store.add("not-" + name, [bash(command)])
    done = run(store)
    expect("a merge that brings a target's line in, stops short of a commit or only arms auto-merge, is no landing",
           done, first(reach(done, LANDINGS)), "6")


ASKS = {
    ("writing-commit-messages", "commit"): (
        ["Please commit this.", "fix it and commit", "Yes, commit it", "commit it too"],
        ["what did the last commit change?", "Don't commit yet.", "show the commit hash"]),
    ("writing-pr-descriptions", "pr_create"): (
        ["Can you create PR", "push, then open the pull request", "Please raise a PR for it"],
        ["When are we going to open the PR?", "Are we ready to open a PR?", "push and open the pull request only after my yes",
         "a Task with an open pull request", "Don't open a PR.", "open the PR only when the checks pass",
         "open a PR unless I object"]),
    ("writing-pr-descriptions", "pr_body_edit"): (
        ["add the second screen to the PR description", "sync the PR description if its table is stale", "Maybe update PR description"],
        ["Do you need to update the PR title?", "the PR description does not say whether it is fixed",
         "we can credit the author in PR description"]),
    ("landing-merged-work", "merge+branch_cleanup"): (
        ["Yes, merge it", "I want to merge this PR first and then proceed", "review and merge",
         "Please remove worktrees no longer needed", "delete the old branches"],
        ["Don't merge. Ask what stands between the PR and merge", "I don't want to merge it for now",
         "she is going to merge it soon", "add a merge-base test", "Watch for its plan line, PR and merge",
         "Do you think we should check before we go ahead and merge?", "the merge commit is ugly",
         "I did not remove the branch"]),
    ("verifying-before-sending", "outward_comment"): (
        ["Let's create issue for this then", "Post as comment for the author to file", "I think we can in fact create an issue",
         "leave a comment on the PR", "Please open an issue about it"],
        ["One open comment is a card from the bot", "Account for open issues", "run post-review.py", "the PR now has a comment on it",
         "did we create an issue?", "Should we write messages in some of other issues?",
         "Don't post issue comments without my word", "leave verification and review rounds as they are"]),
    ("addressing-review-feedback", "feedback_read+feedback_asked"): (
        ["address the comments", "reply to and resolve the threads"], ["thanks for the review"]),
    ("review-pr", "review_asked"): (
        ["review PR 7", "please review the branch", "review this pull request"],
        ["I don't use deep review at all", "deep review is dear"]),
    ("coordinating-sessions", "session_start"): (
        ["please spawn a subsession", "Run it as its own session if the main task is under way",
         "Can you spawn another coordinator", "start a new session for it", "coordinate the work through other sessions"],
        ["act as coordinator", "You are the session coordinator", "sync with coordinator", "a message from the lane coordinator"]),
    ("delegating-to-subagents", "dispatch"): (
        ["delegate only cheap ones now", "Also delegate it the fourth question", "re-delegate the work here",
         "use a subagent for it", "have your advisor review it or a fresh subagent if not"],
        ["the sub-agents' transcripts are in the folder", "load delegating-to-subagents first", "a delegate's not-found is noise",
         "a subagent of another session reported", "Load the skill before your first subagent"]),
    ("budgeting-agentic-work", "dispatch4"): (
        ["use a workflow for it", "run parallel agents", "this is a multi-agent job"], ["nothing of the sort"]),
    ("maintaining-project-memory", "memory_write"): (
        ["update memory", "save it in memory", "Remember this one"], ["I remember that", "a memory leak"]),
    ("writing-plan-docs", "plan_doc_write"): (
        ["Create a plan", "Write the implementation plan", "Update the spec's link text"],
        ["Agree with git-sync plan", "the plan is fine"]),
    ("verifying-before-sending", "skill_prose_write"): (
        ["please update the skill that renders tables", "add it to the delivery skills repo", "Update the skill if needed please"],
        ["should we update some skill?", "the delegating-to-subagents skill-name is long"]),
    ("writing-code-comments", "comment_written"): (
        ["add code comments to it", "write docstrings", "comment the code"], ["See the code comments CI job, still red"]),
    ("invented-bar", "code_edit"): (
        ["let's implement it and open a PR", "implement the ticket", "refactor the loader"],
        ["evals/implement-plan-takes-long", "Load delivery-skills:implement-plan", "Kim will implement it",
         "I wonder if we should just implement it instead"]),
}


def instruction_prose(store):
    paths = {"skill": "/p/skills/invented/SKILL.md", "maintaining": "/p/skills/invented/MAINTAINING.md",
             "claude": "/p/CLAUDE.md", "brief": "/p/hooks/session-brief.md", "contributing": "/p/CONTRIBUTING.md",
             "dot-claude": "/h/.claude/agents/reviewer.md", "plugin": "/h/plugins/invented/agents/reviewer.md"}
    for name, path in paths.items():
        store.add("prose-" + name, [write(path)])
    store.add("opens-as-one", [write("/p/agents/reviewer.md", content="---\nname: reviewer\ndescription: x\n---\nbody")])
    for name, path in {"notes": "/p/scratchpad/agents/ratings.md", "readme": "/p/README.md",
                       "skill-folder": "/p/skills/invented/notes.md", "claude-like": "/p/NOT-CLAUDE.md"}.items():
        store.add("not-" + name, [write(path)])
    store.add("unframed", [write("/p/agents/news.md", content="Market notes for the day")])
    done = run(store)
    expect("instruction prose is a skill, a CLAUDE.md, a brief, a guide, or an agent file in a .claude or plugin "
           "tree or opening as one; another agents/ folder is not",
           done, first(reach(done, ("verifying-before-sending", "skill_prose_write"))), "8")


def acted_at(records, act="comment_written"):
    """The record indexes the script places the act's attempts at, read in this process."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("skill_reach", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    found = module.conversation([listing()] + records, "invented.jsonl", False)
    return [x.index for x in found.attempts.get(act, [])]


def rewritten_comments():
    held = "     1\t#!/bin/sh\n     2\t# why\n     3\tx=1\n"
    reread = [tool("Read", file_path="/p/a.sh", use="r1"), answered("r1", held)]
    for label, records, want in (
            ("reworded", reread + [write("/p/a.sh", content="#!/bin/sh\n# why, reworded\nx=2\n")], []),
            ("added", reread + [write("/p/a.sh", content="#!/bin/sh\n# why\n# and this\nx=2\n")], [3]),
            ("own earlier write", [write("/p/b.py", content="# one\nx = 1\n"), write("/p/b.py", content="# one\nx = 2\n")], [1]),
            ("write, edit, write", [write("/p/c.py", content="# a\nx = 1\n"),
                                    tool("Edit", file_path="/p/c.py", old_string="x = 1", new_string="x = 2"),
                                    write("/p/c.py", content="# a\nx = 3\n")], [1]),
            ("unknown file", [write("/p/d.py", content="# one\nx = 1\n")], [1]),
            ("part of it read", [tool("Read", file_path="/p/e.sh", use="r3", limit=2), answered("r3", held),
                                 write("/p/e.sh", content="# why\nx = 2\n")], [3])):
        got = acted_at(records)
        check("a Write over a file counts only more comment lines than it held: " + label, got == want,
              "got %r, wanted %r" % (got, want))


def requests_by_pattern(store):
    path = os.path.join(store.config, "local.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump([{"skill": "invented-bar", "acts": ["code_edit"]}], f)
    for owner, (positive, negative) in ASKS.items():
        for number, text in enumerate(positive + negative):
            store.add("ask-%d" % number, [prompt(text)])
        done = run(store, "--local", path)
        expect("%s: %d typed requests are found and %d that only mention it are not"
               % ("+".join(owner), len(positive), len(negative)), done, first(asked(done, owner)), str(len(positive)))
        for found in glob_sessions(store):
            os.remove(found)


def glob_sessions(store):
    return [os.path.join(folder, name) for folder, _, names in os.walk(store.projects) for name in names]


def typed_command_request(store):
    store.add("typed", typed_skill("delivery-skills:review-pr", origin="human"))
    store.add("quoted", [prompt("I do not use deep review")])
    store.add("plain", [prompt("review PR 9"), skill("review-pr")])
    store.add("by-a-session", typed_skill("delivery-skills:review-pr", origin="peer"))
    done = run(store)
    owner = ("review-pr", "review_asked")
    expect("a typed review-pr command is both the request and the load, a quoted one is neither",
           done, [asked(done, owner), reach(done, owner)],
           [["2", "2", "0", "0"], ["2", "1 (50%)", "2 (100%)", "-"]])


def requests(store):
    store.add("asked-and-loaded", [prompt("Please commit this."), skill("writing-commit-messages"), commit()])
    store.add("asked-unloaded", [prompt([{"type": "text", "text": "fix it and commit"}]), commit()])
    store.add("queued", [commit(), queued("commit it too")])
    store.add("unasked", [prompt("look at the logs"), commit()])
    store.add("by-a-session", [prompt("commit this", origin="peer"), commit()])
    store.add("by-a-job", [prompt("commit this", origin="task-notification"), commit()])
    store.add("injected", [prompt("<system-reminder>\ncommit this\n</system-reminder>\nlook"), commit()])
    store.add("pasted", [prompt('<pasted_content id="1">\ncommit this\n</pasted_content id="1">\nlook'), commit()])
    store.add("noun", [prompt("what did the last commit change?"), commit()])
    store.add("only-a-paste", [prompt('<pasted_content id="2">\ncommit this\n</pasted_content id="2">'), commit()])
    store.add("only-asked", [prompt("commit this")])
    store.add("asked-late", [commit(), prompt("commit this")])
    done = run(store)
    expect("only what the person sent names an act: queued prompts and a message that is all paste included, "
           "a paste beside their own words and injected text not", done, asked(done, COMMITS), ["6", "1", "10", "2"])
    store.add("review", [prompt("review PR 7")])
    done = run(store)
    expect("a request is the act of a skill no tool call marks",
           done, reach(done, ("review-pr", "review_asked")), ["1", "0 (0%)", "0 (0%)", "-"])


def dispatches(store):
    store.add("parent", [tool("Agent", prompt="load writing-commit-messages first"),
                         tool("Agent", prompt="read skills/writing-commit-messages/SKILL.md"),
                         tool("Task", prompt="count the files"),
                         tool("Agent", prompt="The skill writing-commit-messages is under evaluation; check its first paragraph."),
                         tool("Agent", prompt="Do not load writing-commit-messages."),
                         tool("Agent", prompt="Load these skills:\n- `invented`\n- `writing-commit-messages`"),
                         tool("Agent", prompt="Follow writing-commit-messages when you commit."),
                         tool("Agent", prompt="Skills loaded zero times: writing-commit-messages."),
                         tool("Agent", prompt="Load skills/writing-commit-messages now."),
                         tool("Agent", prompt="Read the notes first. Then writing-commit-messages is under evaluation.")])
    store.add("agent-told", [prompt("Load `delivery-skills:writing-commit-messages`.", origin=None),
                             skill("writing-commit-messages"), commit()], agent_of="parent")
    store.add("agent-pathed", [prompt("read skills/writing-commit-messages/SKILL.md", origin=None), commit()],
              agent_of="parent")
    store.add("agent-untold", [prompt("commit the file", origin=None), commit()], agent_of="parent")
    done = run(store)
    expect("a prompt tells a skill by its name, in an instruction to load or use it: not by a path that holds it, "
           "not as the subject studied, not under a negation, not in a statistic",
           done, named(done, COMMITS), ["3", "1 of 1", "0 of 2"])
    header("the dispatch calls are counted", done, "10 dispatch calls")


def renamed(store):
    owner, former = ("checking-before-merge", "pr_create+merge"), "delivery-skills:implementation-gates"
    merge = "gh pr merge 7 --squash"
    store.add("former", [skill(former), bash(merge), tool("Agent", prompt="Load `%s` first." % former)])
    store.add("present", [skill("delivery-skills:checking-before-merge"), bash(merge)])
    store.add("neither", [bash(merge)])
    store.add("agent-told", [prompt("Load `%s`." % former, origin=None), skill(former), bash(merge)], agent_of="former")
    done = run(store)
    expect("a load under a renamed skill's former name counts under its present one", done,
           reach(done, owner)[:3], ["3", "2 (67%)", "2 (67%)"])
    expect("the former name has no row of its own", done, reach(done, ("implementation-gates", "pr_create+merge")), None)
    expect("a prompt that tells the former name tells the present one", done, named(done, owner), ["1", "1 of 1", "-"])
    store.add("posted", [skill(former), bash("gh issue create --title t")])
    path = os.path.join(store.config, "local.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump([{"skill": "implementation-gates", "acts": ["code_edit"]},
                   {"skill": "verifying-before-sending", "acts": ["outward_comment"],
                    "neighbours": ["implementation-gates"]}], f)
    store.add("edit", [skill(former), write("/p/a.py")])
    done = run(store, "--local", path)
    expect("a local table's former names are read as the present ones", done,
           [reach(done, ("checking-before-merge", "code_edit")),
            last(reach(done, ("verifying-before-sending", "outward_comment")))],
           [["1", "1 (100%)", "1 (100%)", "-"], "1 of 1 (checking-before-merge 1)"])


def local_table(store):
    store.add("edit", [skill("invented-bar"), write("/p/a.py")])
    store.add("posted", [skill("invented-sender"), bash("gh issue create --title t")])
    path = os.path.join(store.config, "local.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump([{"skill": "invented-bar", "acts": ["code_edit"], "lever": "a line"},
                   {"skill": "verifying-before-sending", "acts": ["outward_comment"],
                    "neighbours": ["invented-sender"]}], f)
    done = run(store, "--local", path)
    expect("a local table adds a row", done, reach(done, ("invented-bar", "code_edit")),
           ["1", "1 (100%)", "1 (100%)", "-"])
    expect("and adds neighbours to a row the script has", done,
           last(reach(done, ("verifying-before-sending", "outward_comment"))), "1 of 1 (invented-sender 1)")
    done = run(store)
    expect("without it neither is read", done,
           [reach(done, ("invented-bar", "code_edit")),
            last(reach(done, ("verifying-before-sending", "outward_comment")))], [None, "0 of 1"])
    with open(path, "w", encoding="utf-8") as f:
        json.dump([{"skill": "invented-bar", "acts": ["code_edits"]}], f)
    refuses("an act the script does not detect, which would read as nothing done",
            run(store, "--local", path), "code_edits")
    with open(path, "w", encoding="utf-8") as f:
        f.write("{not json")
    refuses("a local table that cannot be read", run(store, "--local", path), "local.json")


def damaged(store):
    store.add("live", [commit()], raw='{"type": "assist')
    store.add("hurt", [commit()], raw="not json\n")
    store.add("string-call", [{"type": "assistant", "message": {"id": "s", "content": [
        {"type": "tool_use", "id": "s1", "name": "Skill", "input": "a"}]}}, commit()])
    done = run(store)
    expect("a half-written last line is passed over", done, first(reach(done, COMMITS)), "2")
    header("what could not be read is counted, never passed in silence", done,
           "1 unreadable lines", "1 conversations left out")


def refusals(store):
    refuses("a window that holds no conversation is not a table of zeros", run(store), "no conversation")
    store.add("one", [commit()])
    refuses("a date that is none", run(store, "--since", "soon"), "soon")
    refuses("a window that ends before it begins",
            run(store, "--since", DAY.isoformat(), "--until", (DAY - datetime.timedelta(days=1)).isoformat()),
            "before")


def retention(store):
    store.add("old", [commit()], day=DAY - datetime.timedelta(days=20))
    store.add("new", [commit()])
    done = run(store)
    header("a window the store holds from its first day gets the oldest date and no warning", done,
           "oldest conversation read began %s." % (DAY - datetime.timedelta(days=20)).isoformat())
    check("no warning when the window begins at or after it", "WARNING" not in done.stdout, detail(done))
    done = run(store, "--since", (DAY - datetime.timedelta(days=40)).isoformat())
    header("a window that begins before the oldest conversation is warned of", done, "WARNING", "begins before it")
    done = run(store, "--since", (DAY + datetime.timedelta(days=5)).isoformat(),
               "--until", (DAY + datetime.timedelta(days=6)).isoformat(), window=False)
    refuses("an empty window still names the oldest conversation read", done, "the oldest read began")


def legend(store):
    store.add("one", [commit()])
    done = run(store)
    header("the output says what each act is", done, "commit", "git commit", "plan_doc_write")


def main():
    for test in (loads, gated, listed_ahead, pilot_comment, pilot_where, pilot_check, by_source, shell_text, presence, window, default_window, dating, discovery, project, neighbours, acts,
                 more_acts, plan_doc_shapes_left_out, plan_doc_near_misses, segments, typed_origins, unanswered, code_edits, instruction_prose, landings, requests_by_pattern, typed_command_request, requests, dispatches, renamed, local_table, damaged, refusals, retention, legend):
        with_store(test)
    rewritten_comments()
    return 1 if FAILURES else 0


if __name__ == "__main__":
    sys.exit(main())
