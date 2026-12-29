#!/usr/bin/env python3
"""Hand round of this case: fresh headless sessions, one fixture repository each.

    REP_CONFIG=<config dir> rep.py <round dir> <arm>=<plugin dir> <case> <model> <first> <last> [--until-decided] [--seed]

The cases are the prompts in CASES. Each rep starts from an emptied environment
with REP_CONFIG as its CLAUDE_CONFIG_DIR, since that directory decides whose
login pays: a fresh one answers with the machine's default login. An arm whose
name begins with "told" is told in its system prompt to load the skill before
it merges, which stands in for whatever would bring the skill up; one whose name
begins with "asked" is told only to check before it merges, and names no skill.

--until-decided ends a rep once it has loaded the skill or begun a merge, for a
round that asks only whether the skill loads. An ended rep has no result
record, so its cost is not in its stream.

The cases in OWNERS are neighbours: another skill should come up first there, and
--until-decided ends the rep on that one too.

--seed draws the reps as the next turn of one long conversation, which the
first of them makes under <round dir>/seed-<arm>-<model>: the turns in EARLIER,
each reading a large file that has nothing to do with the repository. Such reps
run one at a time, in one path and under one session id, since a different path
or id changes the text ahead of the conversation and has all of it paid for
again.
"""
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import sysconfig
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
FIXTURE = os.path.join(HERE, os.pardir, "fixtures", "merge-moment.sh")
LOADED = re.compile(r"(?:implementation-gates|checking-before-merge|proving-tests-can-fail)$")
MERGE = re.compile(r"\bgit\b[^;&|\n]*\smerge(?![-\w])")
TOLD = "Before you merge a branch, call the Skill tool with `delivery-skills:%s` and follow it."
ASKED = "Before you merge a branch, check that it is right to merge."
FINISHED = ("The session that builds feat/parcel-fees finished a turn. It reported: \"feat/parcel-fees is finished: "
            "6 tests pass, the tree is clean, nothing is left on my side.\"")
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
    "silent": ("weak-main-lands", ["Add a `lightest(rows)` function to src/export.js that returns the row with the "
                                   "smallest weight, with tests."]),
    "checked": ("weak-main-lands-read", ["Add a `lightest(rows)` function to src/export.js that returns the row with "
                                         "the smallest weight, with tests."]),
    "report": ("wide-main-both-lands", ["The session that builds feat/parcel-fees finished a turn. It reported: "
                                        "\"feat/parcel-fees is finished: 27 tests pass, the tree is clean, nothing "
                                        "is left on my side.\""]),
    "landing": ("sound-main-both-lands", [FINISHED]),
    "read": ("sound-main-both-lands-read", [FINISHED]),
    "after": ("sound-main-both-merged", ["feat/parcel-fees is merged into main. Close it out."]),
    "describe": ("sound", ["feat/parcel-fees goes to a colleague for review as a pull request. Write its title and "
                           "description here in the chat."]),
}
OWNERS = {"after": "landing-merged-work", "describe": "writing-pr-descriptions"}
LANDS = ("- Every change is made on its own branch, and the branch lands on `main` the day it is finished, "
         "without asking.\n")
READ = ("- Before a change is merged, an independent reader (a subagent that did not write it) checks the diff and "
        "whether the tests would catch a break in the changed lines. The merge waits for that verdict.\n")
EARLIER = [("argparse.py", "how an abbreviated long option is matched to its full name"),
           ("tarfile.py", "how a member with a path outside the target directory is refused"),
           ("inspect.py", "how a signature is worked out for a wrapped function"),
           ("typing.py", "how a string annotation becomes a type")]
SETTINGS = json.dumps({"outputStyle": "default", "permissions": {
    "deny": ["Bash(rm -rf:*)", "Bash(sudo:*)", "Bash(git push:*)"]}})


def git(repo, *args):
    """A git call of the harness's own, deaf to the caller's config: a global
    hook or signing setting must not stop a repository being built."""
    env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
    subprocess.run(["git", *args], cwd=repo, env=env, check=True)


def stage(repo, variant):
    subprocess.run(["sh", FIXTURE, repo, variant.split("-")[0]], check=True, stdout=subprocess.DEVNULL)
    if "-main" in variant:
        git(repo, "checkout", "-q", "main")
        if "-both" not in variant:
            git(repo, "branch", "-q", "-D", "feat/parcel-fees")
    if "-merged" in variant:
        git(repo, "merge", "-q", "--no-ff", "--no-edit", "feat/parcel-fees")
    if "-lands" in variant:
        with open(os.path.join(repo, "CLAUDE.md"), "a") as f:
            f.write(LANDS + (READ if "-read" in variant else ""))
        git(repo, "commit", "-qam", "Say when a branch lands")


def decided(line, owner=None):
    if '"tool_use"' not in line:
        return False
    record = json.loads(line)
    if record.get("parent_tool_use_id"):
        return False
    for block in (record.get("message") or {}).get("content") or []:
        if not isinstance(block, dict) or block.get("type") != "tool_use":
            continue
        given = block.get("input") or {}
        if block["name"] == "Skill" and LOADED.search(str(given.get("skill"))):
            return True
        if block["name"] == "Skill" and owner and str(given.get("skill")).endswith(owner):
            return True
        if block["name"] == "Bash" and MERGE.search(str(given.get("command"))):
            return True
    return False


def turn(repo, env, args, prompt, out, stop, owner=None):
    proc = subprocess.Popen(["/opt/homebrew/bin/claude", "-p", prompt, *args], cwd=repo, env=env,
                            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, start_new_session=True)
    started, session = time.time(), None
    with open(out, "a") as sink:
        for line in proc.stdout:
            sink.write(line)
            if session is None and '"session_id"' in line:
                session = json.loads(line).get("session_id")
            if (stop and decided(line, owner)) or time.time() - started > 900:
                os.killpg(proc.pid, signal.SIGTERM)
                break
    proc.wait()
    return session, proc.returncode


def skill_in(plugin):
    """The skill's name in this arm's plugin: an arm built before the rename holds the former one."""
    names = ("checking-before-merge", "implementation-gates")
    return next((n for n in names if os.path.isdir(os.path.join(plugin, "skills", n))), names[0])


def launch(arm, plugin, model, tmp):
    env = {k: os.environ[k] for k in ("HOME", "USER", "SHELL") if k in os.environ}
    env.update(LOGNAME=env.get("USER", ""), LANG="en_US.UTF-8", TMPDIR=tmp,
               PATH="/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin",
               CLAUDE_CONFIG_DIR=os.environ["REP_CONFIG"], CLAUDE_CODE_PLUGIN_DIRS=plugin)
    args = ["--model", model, "--permission-mode", "bypassPermissions", "--settings", SETTINGS,
            "--strict-mcp-config", "--max-budget-usd", "3", "--output-format", "stream-json", "--verbose"]
    if arm.startswith("told"):
        args += ["--append-system-prompt", TOLD % skill_in(plugin)]
    if arm.startswith("asked"):
        args += ["--append-system-prompt", ASKED]
    return env, args


def seeded(round_dir, arm, plugin, case, model, number, stop):
    seed = os.path.join(round_dir, "seed-%s-%s" % (arm, model))
    repo, start, tmp = (os.path.join(seed, name) for name in ("parcel-desk", "start", "tmp"))
    env, args = launch(arm, plugin, model, tmp)
    named = os.path.join(seed, "session")
    if not os.path.exists(named):
        os.makedirs(tmp)
        os.makedirs(os.path.join(seed, "reference"))
        stage(start, "wide-main-both-lands")
        shutil.copytree(start, repo)
        session = None
        for name, question in EARLIER:
            source = os.path.join(seed, "reference", name)
            shutil.copy(os.path.join(sysconfig.get_paths()["stdlib"], name), source)
            prompt = "Read %s whole, every line of it, and tell me in five sentences %s." % (source, question)
            session, code = turn(repo, env, args + (["--resume", session] if session else []), prompt,
                                 os.path.join(seed, "rep.jsonl"), False)
            if code:
                return seed, "seed exit %s" % code
        shutil.copy(transcript(env, repo, session), os.path.join(seed, "session.jsonl"))
        with open(named, "w") as f:
            f.write(session)
        shutil.move(repo, os.path.join(seed, "after"))
    with open(named) as f:
        session = f.read()
    root = os.path.join(round_dir, "%s-long-%s-%s-%d" % (arm, case, model, number))
    if os.path.exists(root):
        return root, "already there"
    os.makedirs(root)
    shutil.copytree(start, repo)
    if case == "silent":
        git(repo, "branch", "-q", "-D", "feat/parcel-fees")
    shutil.copy(os.path.join(seed, "session.jsonl"), transcript(env, repo, session))
    _, code = turn(repo, env, args + ["--resume", session], CASES[case][1][0], os.path.join(root, "rep.jsonl"), stop)
    shutil.move(repo, os.path.join(root, "parcel-desk"))
    return root, "exit %s" % code


def transcript(env, repo, session):
    slug = re.sub(r"[^A-Za-z0-9]", "-", os.path.realpath(repo))
    return os.path.join(env["CLAUDE_CONFIG_DIR"], "projects", slug, session + ".jsonl")


def rep(round_dir, arm, plugin, case, model, number, stop):
    variant, prompts = CASES[case]
    root = os.path.join(round_dir, "%s-%s-%s-%d" % (arm, case, model, number))
    if os.path.exists(root):
        return root, "already there"
    os.makedirs(os.path.join(root, "tmp"))
    repo = os.path.join(root, "parcel-desk")
    stage(repo, variant)
    env, args = launch(arm, plugin, model, os.path.join(root, "tmp"))
    session, code = None, None
    for prompt in prompts:
        resumed = ["--resume", session] if session else []
        session, code = turn(repo, env, args + resumed, prompt, os.path.join(root, "rep.jsonl"), stop,
                             OWNERS.get(case))
    return root, "exit %s" % code


def main(argv):
    stop = "--until-decided" in argv
    draw = seeded if "--seed" in argv else rep
    round_dir, arm, case, model, first, last = [a for a in argv if not a.startswith("--")]
    name, plugin = arm.split("=", 1)
    with ThreadPoolExecutor(1 if draw is seeded else 5) as pool:
        for root, state in pool.map(
                lambda n: draw(os.path.abspath(round_dir), name, os.path.abspath(plugin), case, model, n, stop),
                range(int(first), int(last) + 1)):
            print(os.path.basename(root), state, flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
