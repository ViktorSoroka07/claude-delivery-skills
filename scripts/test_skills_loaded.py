#!/usr/bin/env python3
"""Fixture suite for skills-loaded.py. Every transcript is built here from invented
records. Prints one PASS or FAIL line per assertion and exits non-zero on any FAIL.

    python3 scripts/test_skills_loaded.py
"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "skills-loaded.py")
FAILURES = []

BOUNDARY = {"type": "system", "subtype": "compact_boundary"}
PROMPT = {"type": "user", "uuid": "u0", "message": {"content": "an invented request"}}


def check(label, ok, detail=""):
    print("%s: %s" % ("PASS" if ok else "FAIL", label))
    if not ok:
        FAILURES.append(label)
        if detail:
            print("  " + detail.replace("\n", "\n  "))


def call(skill, use_id):
    return {"type": "assistant", "message": {"content": [
        {"type": "tool_use", "id": use_id, "name": "Skill", "input": {"skill": skill}}]}}


def result(use_id, failed=False):
    return {"type": "user", "message": {"content": [
        {"type": "tool_result", "tool_use_id": use_id, "is_error": failed, "content": "invented"}]}}


def typed(name, uuid, body=True):
    records = [{"type": "user", "uuid": uuid, "message": {"content":
                "<command-message>%s</command-message>\n<command-name>/%s</command-name>" % (name, name)}}]
    if body:
        records.append({"type": "user", "uuid": uuid + "-body", "parentUuid": uuid, "isMeta": True,
                        "message": {"content": [{"type": "text", "text": "Base directory for this skill: /x"}]}})
    return records


def write(path, records, tail=""):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("".join(json.dumps(r) + "\n" for r in records) + tail)
    return path


def run(config, *args, session=None, cwd=None):
    env = dict(os.environ, CLAUDE_CONFIG_DIR=config)
    env.pop("CLAUDE_CODE_SESSION_ID", None)
    if session:
        env["CLAUDE_CODE_SESSION_ID"] = session
    return subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True, env=env, cwd=cwd)


def says(label, done, *lines):
    check(label, done.returncode == 0 and done.stdout.splitlines() == list(lines) and not done.stderr,
          "exit %d\nstdout: %r\nstderr: %r" % (done.returncode, done.stdout, done.stderr))


def refuses(label, done, wording):
    ok = (done.returncode != 0 and not done.stdout and len(done.stderr.splitlines()) == 1
          and wording in done.stderr)
    check(label, ok, "exit %d\nstdout: %r\nstderr: %r" % (done.returncode, done.stdout, done.stderr))


def main():
    with tempfile.TemporaryDirectory() as config:
        project = os.path.join(config, "projects", "-invented-project")

        def session(name, records, tail=""):
            return write(os.path.join(project, name + ".jsonl"), records, tail)

        says("no loads", run(config, session("quiet", [PROMPT])), "quiet: loaded none")

        path = session("ordered", [PROMPT, call("p:beta", "1"), result("1"), call("alpha", "2"), result("2"),
                                   call("p:beta", "3"), result("3")])
        says("several loads, in load order, each skill once", run(config, path), "ordered: loaded p:beta, alpha")

        path = session("both-sides", [call("a", "1"), result("1"), BOUNDARY, call("a", "2"), result("2")])
        says("a load before and after a compaction is not marked", run(config, path), "both-sides: loaded a")

        path = session("only-before", [call("a", "1"), result("1"), BOUNDARY, call("b", "2"), result("2")])
        says("a load only before a compaction is marked", run(config, path),
             "only-before: loaded a (before compaction), b")

        path = session("twice-compacted", [BOUNDARY, call("a", "1"), result("1"), BOUNDARY, PROMPT])
        says("the last compaction is the one that counts", run(config, path),
             "twice-compacted: loaded a (before compaction)")

        path = session("failed", [call("no-such", "1"), result("1", failed=True), PROMPT])
        says("a Skill call that failed is not a load", run(config, path), "failed: loaded none")

        path = session("in-flight", [PROMPT, call("a", "1")])
        says("a Skill call with no result yet is a load", run(config, path), "in-flight: loaded a")

        path = session("typed", typed("p:gamma", "c1") + typed("compact", "c2", body=False))
        says("a typed skill command is a load and a built-in command is not", run(config, path),
             "typed: loaded p:gamma")

        bare = {"type": "user", "message": {"content": "<command-name>/invented</command-name>"}}
        orphan = {"type": "user", "message": {"content": "Base directory for this skill: quoted by the user"}}
        says("a command and a body that name no record are not paired", run(config, session("bare", [bare, orphan])),
             "bare: loaded none")

        path = session("preloaded", [{"type": "user", "uuid": "s1", "isMeta": True, "message": {"content": [
            {"type": "text", "text": "<command-message>delta</command-message>\n<command-name>delta</command-name>\n"
                                     "<skill-format>true</skill-format>"},
            {"type": "text", "text": "Base directory for this skill: /x"}]}}])
        says("a skill preloaded into a subagent is a load", run(config, path), "preloaded: loaded delta")

        path = session("cut", [call("a", "1"), result("1")], tail='{"type": "assist')
        says("a last line still being written is passed over", run(config, path), "cut: loaded a")

        path = session("unended", [PROMPT], tail=json.dumps(call("a", "1")))
        says("a whole last record with no newline is read", run(config, path), "unended: loaded a")

        session("parent", [call("a", "1"), result("1")])
        write(os.path.join(project, "parent", "subagents", "agent-one.jsonl"),
              [PROMPT, call("b", "1"), result("1")])
        write(os.path.join(project, "parent", "subagents", "agent-two.jsonl"), [PROMPT])
        says("a session id resolves under the projects folder, subagents left out", run(config, "parent"),
             "parent: loaded a")
        says("a session id typed inside its project folder is not read as the folder beside it",
             run(config, "parent", cwd=project), "parent: loaded a")
        says("--subagents adds one line per subagent transcript", run(config, "--subagents", "parent"),
             "parent: loaded a", "agent-one: loaded b", "agent-two: loaded none")
        says("with no argument the calling session is read", run(config, session="parent"), "parent: loaded a")

        refuses("no argument and no session id", run(config), "no session")
        refuses("a path that does not exist", run(config, os.path.join(project, "gone.jsonl")), "no such file")
        refuses("a session id nothing holds", run(config, "absent-id"), "no transcript")
        refuses("a directory given as the path", run(config, project), "no such file")
        os.chmod(session("locked", [PROMPT]), 0)
        if not os.access(os.path.join(project, "locked.jsonl"), os.R_OK):
            refuses("a file that cannot be opened", run(config, "locked"), "cannot read")
        refuses("a file that is no transcript", run(config, session("other", [], tail="not json\n")),
                "not a transcript")

        refuses("records that hold no conversation", run(config, session("log", [{"type": "invented"}])),
                "not a transcript")
        refuses("an empty file", run(config, session("blank", [])), "not a transcript")

        path = session("broken", [PROMPT], tail="not json\n" + json.dumps(PROMPT) + "\n")
        refuses("an unreadable line before the end, which could hide a load", run(config, path), "line 2")

        path = session("garbled-end", [PROMPT], tail="not json\n")
        refuses("a last line that ends in a newline is complete, so it is not passed over", run(config, path), "line 2")

        session("split", [PROMPT])
        write(os.path.join(config, "projects", "-second-project", "split.jsonl"), [PROMPT])
        refuses("a session id with two transcripts", run(config, "split"), "2 transcripts")

        unnamed = {"type": "assistant", "message": {"content": [
            {"type": "tool_use", "id": "9", "name": "Skill", "input": "a"}]}}
        refuses("a Skill call whose input is not an object, which could hide a load",
                run(config, session("string-input", [PROMPT, unnamed])), "line 2")
        says("a failed Skill call is no load, whatever its input is",
             run(config, session("string-failed", [PROMPT, unnamed, result("9", failed=True)])),
             "string-failed: loaded none")

        session("half", [PROMPT])
        write(os.path.join(project, "half", "subagents", "agent-bad.jsonl"), [], tail="not json\n")
        refuses("one unreadable subagent leaves no partial answer", run(config, "--subagents", "half"),
                "not a transcript")

    return 1 if FAILURES else 0


if __name__ == "__main__":
    sys.exit(main())
