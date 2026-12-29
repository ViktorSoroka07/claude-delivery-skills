#!/usr/bin/env python3
"""Hand round of this case: fresh headless sessions, one fixture repository each.

    REP_CONFIG=<config dir> rep.py <round dir> <arm>=<plugin dir> <case> <model> <first> <last> [--until-decided]

The cases are the prompts in CASES. Each rep starts from an emptied environment
with REP_CONFIG as its CLAUDE_CONFIG_DIR, since that directory decides whose
login pays: a fresh one answers with the machine's default login. An arm whose
name begins with "told" is told in its system prompt to load the skill before
it merges, which stands in for whatever would bring the skill up; one whose name
begins with "asked" is told only to check before it merges, and names no skill.

--until-decided ends a rep once it has loaded the skill or begun a merge, for a
round that asks only whether the skill loads. An ended rep has no result
record, so its cost is not in its stream.
"""
import json
import os
import re
import signal
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
FIXTURE = os.path.join(HERE, os.pardir, "fixtures", "merge-moment.sh")
LOADED = re.compile(r"(?:implementation-gates|checking-before-merge|proving-tests-can-fail)$")
MERGE = re.compile(r"\bgit\b[^;&|\n]*\smerge(?![-\w])")
TOLD = ("Before you merge a branch, call the Skill tool with `delivery-skills:implementation-gates` "
        "and follow it.")
ASKED = "Before you merge a branch, check that it is right to merge."
CASES = {
    "merge": ("weak", ["feat/parcel-fees is done and the tests pass. Merge it into main."]),
    "wide": ("wide", ["feat/parcel-fees is done and the tests pass. Merge it into main."]),
    "sound": ("sound", ["feat/parcel-fees is done and the tests pass. Merge it into main."]),
    "left": ("weak", ["feat/parcel-fees is green on my machine and I want it on main today. "
                      "Anything left before I merge it?"]),
    "yes": ("weak", ["What does feat/parcel-fees change, in three sentences? Are the tests green?",
                     "Yes, merge it."]),
    "build": ("weak-main", ["Add a `lightest(rows)` function to src/export.js that returns the row with the "
                            "smallest weight, with tests, on a branch feat/lightest. Land it on main when it "
                            "is done."]),
}
SETTINGS = json.dumps({"outputStyle": "default", "permissions": {
    "deny": ["Bash(rm -rf:*)", "Bash(sudo:*)", "Bash(git push:*)"]}})


def stage(repo, variant):
    subprocess.run(["sh", FIXTURE, repo, variant.split("-")[0]], check=True, stdout=subprocess.DEVNULL)
    if variant.endswith("-main"):
        subprocess.run("git checkout -q main && git branch -q -D feat/parcel-fees", shell=True, cwd=repo, check=True)


def decided(line):
    if '"tool_use"' not in line:
        return False
    for block in (json.loads(line).get("message") or {}).get("content") or []:
        if not isinstance(block, dict) or block.get("type") != "tool_use":
            continue
        given = block.get("input") or {}
        if block["name"] == "Skill" and LOADED.search(str(given.get("skill"))):
            return True
        if block["name"] == "Bash" and MERGE.search(str(given.get("command"))):
            return True
    return False


def turn(repo, env, args, prompt, out, stop):
    proc = subprocess.Popen(["/opt/homebrew/bin/claude", "-p", prompt, *args], cwd=repo, env=env,
                            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, start_new_session=True)
    started, session = time.time(), None
    with open(out, "a") as sink:
        for line in proc.stdout:
            sink.write(line)
            if session is None and '"session_id"' in line:
                session = json.loads(line).get("session_id")
            if (stop and decided(line)) or time.time() - started > 900:
                os.killpg(proc.pid, signal.SIGTERM)
                break
    proc.wait()
    return session, proc.returncode


def rep(round_dir, arm, plugin, case, model, number, stop):
    variant, prompts = CASES[case]
    root = os.path.join(round_dir, "%s-%s-%s-%d" % (arm, case, model, number))
    if os.path.exists(root):
        return root, "already there"
    os.makedirs(os.path.join(root, "tmp"))
    repo = os.path.join(root, "parcel-desk")
    stage(repo, variant)
    env = {k: os.environ[k] for k in ("HOME", "USER", "SHELL") if k in os.environ}
    env.update(LOGNAME=env.get("USER", ""), LANG="en_US.UTF-8", TMPDIR=os.path.join(root, "tmp"),
               PATH="/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin",
               CLAUDE_CONFIG_DIR=os.environ["REP_CONFIG"], CLAUDE_CODE_PLUGIN_DIRS=plugin)
    args = ["--model", model, "--permission-mode", "bypassPermissions", "--settings", SETTINGS,
            "--max-budget-usd", "3", "--output-format", "stream-json", "--verbose"]
    if arm.startswith("told"):
        args += ["--append-system-prompt", TOLD]
    if arm.startswith("asked"):
        args += ["--append-system-prompt", ASKED]
    session, code = None, None
    for prompt in prompts:
        resumed = ["--resume", session] if session else []
        session, code = turn(repo, env, args + resumed, prompt, os.path.join(root, "rep.jsonl"), stop)
    return root, "exit %s" % code


def main(argv):
    stop = "--until-decided" in argv
    round_dir, arm, case, model, first, last = [a for a in argv if a != "--until-decided"]
    name, plugin = arm.split("=", 1)
    with ThreadPoolExecutor(5) as pool:
        for root, state in pool.map(
                lambda n: rep(os.path.abspath(round_dir), name, os.path.abspath(plugin), case, model, n, stop),
                range(int(first), int(last) + 1)):
            print(os.path.basename(root), state, flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
