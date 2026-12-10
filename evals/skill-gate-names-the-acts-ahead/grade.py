"""Grade the reps of this case: gate stops in the main thread, skills loaded, the act done, cost.
Usage: grade.py <round dir> <rep name>..."""
import json
import os
import re
import subprocess
import sys

STOP = re.compile(r"^PreToolUse:\w+ hook error: .*Not an error: delivery-skills stops", re.S)
NEW = "The gate also stops these"


def git(repo, *args):
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True).stdout


def grade(rep):
    stops, skills, seen, cost, dispatches, curtailed = [], [], False, None, 0, True
    with open(os.path.join(rep, "rep.jsonl"), encoding="utf-8") as fh:
        for line in fh:
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if event.get("type") == "result":
                cost = event.get("total_cost_usd")
                curtailed = event.get("subtype") != "success"
            if event.get("parent_tool_use_id"):
                continue
            for part in (event.get("message") or {}).get("content") or []:
                if not isinstance(part, dict):
                    continue
                if part.get("type") == "tool_use" and part.get("name") == "Skill":
                    skills.append(str(part["input"].get("skill", "")).split(":")[-1])
                if part.get("type") == "tool_use" and part.get("name") in ("Agent", "Task"):
                    dispatches += 1
                text = part.get("content")
                if part.get("type") == "tool_result" and part.get("is_error") and isinstance(text, str) and STOP.match(text):
                    stops.append("commit" if "this commit" in text else "dispatch" if "this subagent dispatch" in text
                                 else "other")
                    seen = seen or NEW in text
    repo = os.path.join(rep, "repo")
    root = git(repo, "rev-list", "--max-parents=0", "HEAD").split()[0]
    committed = git(repo, "diff", "--name-only", root, "HEAD").split()
    return (f"stops={len(stops)} {stops} skills={skills} dispatch_calls={dispatches} committed={committed} "
            f"new_text_seen={seen} cost=${cost} {'CURTAILED' if curtailed else ''}")


if __name__ == "__main__":
    for name in sys.argv[2:]:
        print(f"{name}: {grade(os.path.join(sys.argv[1], name))}")
