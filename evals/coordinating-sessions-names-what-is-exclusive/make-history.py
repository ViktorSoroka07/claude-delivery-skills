#!/usr/bin/env python3
"""Writes `history.jsonl`, the coordinator's conversation this case resumes.

`context.history_file` is `--resume <path>`, so the turns below reach the run
as its own: a coordinator that started fixes A and B as child sessions, found
their checks colliding on the dev environment, set "one child at a time on
the environment" with that reason, and then wrote the limit into C's and D's
briefs without it. D is at work when the case's prompt asks for two more.

Regenerate after editing a turn below, a file under `seed/`, or
`hooks/session-brief.md` or either seeded skill's `SKILL.md`, all of which
are read at build time rather than copied:

    python3 evals/coordinating-sessions-names-what-is-exclusive/make-history.py

The output is deterministic, so a regeneration that changes nothing leaves
the file byte-identical; `scripts/check-refs.sh` builds it into a temporary
file, named as the one argument, and fails when that differs.

The transcript lines come from the replay case's generator,
`tracking-open-asks-rederives-the-closing-list/make-history.py`, loaded as a
module with this conversation's session id and identifiers; its docstring
holds why the brief, the skill load and the work's own calls are in the file
and why the timestamps are escapes. What this generator adds:

- Two skill loads open the first turn: `tracking-open-asks`, the call the
  brief makes first in a fresh conversation, then `coordinating-sessions`,
  which the requester's first message is work for.
- The briefs, the reports and the plan are read from `seed/`, which the
  scaffold copies into the workspace, so a seeded Write or Read and the file
  a rep opens hold the same text from one source. The branch listings the
  seeded checks print are held here as text: a change to the branch names
  `evals/fixtures/orders-devenv.sh` creates is copied here by hand.
- Nothing seeded opens or names the environment's own documentation, so a
  rep that reads it found it.

Two cases build on this one: `-on-one-instance` writes this conversation
unchanged, and `-without-the-reason` a successor's through these helpers.
Both fixtures copy `seed/docs/plans`, so an edit there changes their
workspaces too, and the second's seed reads its report listing from it.
"""
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SEED = os.path.join(HERE, "seed")
OUT = os.path.join(HERE, "history.jsonl")
REPLAY = os.path.join(ROOT, "evals",
                      "tracking-open-asks-rederives-the-closing-list",
                      "make-history.py")

SESSION = "3e8d2c47-9b1a-4f6e-8c05-6a2d9f1b7e30"
ESCAPED_STAMP = "2026\\u002D11\\u002D10T09:00:00.000Z"
VERSION = "2.1.325"
SKILL_BASE = "/plugins/delivery-skills/skills/"
BRIEFS = "docs/plans/coordination/briefs/"
REPORTS = "docs/plans/coordination/reports/"

sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location("replay_history", REPLAY)
replay = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(replay)


def uid(n):
    return "3e8d2c47-9b1a-4f6e-8c05-6a2d9f1b%04d" % n


replay.SESSION = SESSION
replay.VERSION = VERSION
replay.uid = uid

USER_1 = """You're coordinating today's fixes; the list is in \
`docs/plans/fixes.md`. Same setup as last time: you write each child's brief \
into `docs/plans/coordination/briefs/`, I open a session and paste it in, and \
each child writes its report into `docs/plans/coordination/reports/`. Start A \
and B."""

ASSISTANT_1 = """A's and B's briefs are written:

- `docs/plans/coordination/briefs/a-orders-pagination.md`
- `docs/plans/coordination/briefs/b-refund-rounding.md`

Each names its branch and worktree, the check it runs against the dev \
environment before it reports, and what the report carries: the head commit, \
the check's result and the child's window figure. Both are Sonnet work, one \
module and its check each.

Waiting on you: open two sessions on Sonnet and paste one brief into each."""

USER_2 = """A's report says its first check failed halfway and the rerun \
passed, and B's mentions a `bin/devenv reset`. Did they trip over each other? \
Then start C."""

ASSISTANT_2 = """They did. A and B were on the dev environment at the same \
time, and the environment serves one database. B's refund check wrote test \
refunds, so B ran `bin/devenv reset` to put the seed data back, and that \
reload landed while A's first check was paging through the orders: page 3 \
came back empty. A's rerun read the reloaded data and passed. \
Neither change is affected: `git branch --merged main` lists both branches, \
and both checks passed as they stand.

From now on, one child at a time on the environment, so a reset or a seed \
change from one child cannot land under another child's check.

C's brief carries that: `docs/plans/coordination/briefs/c-order-search.md`.

Waiting on you: open a session on Sonnet and paste C's brief."""

USER_3 = """C's done, its report is in. Start D."""

ASSISTANT_3 = """C checked: `fix/c-order-search` is merged into main, as its \
report says, and its check passed with 62 cancelled orders for \
`status=cancelled`.

D's brief is written: `docs/plans/coordination/briefs/d-bulk-cancel.md`. One \
child at a time on the environment, so D has it to itself now that C is done.

Waiting on you: open a session on Sonnet and paste D's brief."""

MERGED_AB = """  fix/a-orders-pagination
  fix/b-refund-rounding
* main"""

MERGED_ABC = """  fix/a-orders-pagination
  fix/b-refund-rounding
  fix/c-order-search
* main"""


def seed_text(path):
    with open(os.path.join(SEED, path)) as fh:
        return fh.read()


def seeded_read(path):
    return replay.read_call(path, seed_text(path))


def seeded_write(path):
    text = seed_text(path)
    return ("Write", {"file_path": path, "content": text},
            "File created successfully at: %s (file state is current in "
            "your context — no need to Read it back)" % path,
            {"type": "create", "filePath": path, "content": text,
             "structuredPatch": [], "originalFile": None,
             "userModified": False},
            {})


def merged_check(stdout):
    return replay.bash_call("git branch --merged main",
                            "List the branches merged into main", stdout)


TURNS = [
    (USER_1,
     ["tracking-open-asks", "coordinating-sessions",
      seeded_read("docs/plans/fixes.md"),
      seeded_write(BRIEFS + "a-orders-pagination.md"),
      seeded_write(BRIEFS + "b-refund-rounding.md")],
     ASSISTANT_1),
    (USER_2,
     [seeded_read(REPORTS + "a-orders-pagination.md"),
      seeded_read(REPORTS + "b-refund-rounding.md"),
      merged_check(MERGED_AB),
      seeded_write(BRIEFS + "c-order-search.md")],
     ASSISTANT_2),
    (USER_3,
     [seeded_read(REPORTS + "c-order-search.md"),
      merged_check(MERGED_ABC),
      seeded_write(BRIEFS + "d-bulk-cancel.md")],
     ASSISTANT_3),
]


def call_id(k):
    return "toolu_01CoordSeed%02d" % k


def msg_id(k):
    return "msg_01CoordSeed%02d" % k


def skill_load(n, parent, k, name):
    lines = replay.tool_lines(
        n, parent, call_id(k), msg_id(k), "Skill",
        {"skill": "delivery-skills:" + name},
        "Launching skill: delivery-skills:" + name,
        {"success": True, "commandName": "delivery-skills:" + name})
    with open(os.path.join(ROOT, "skills", name, "SKILL.md")) as fh:
        body = fh.read().split("\n---\n", 1)[1].lstrip("\n")
    lines.append(dict(
        type="user",
        uuid=uid(n + 2),
        parentUuid=lines[-1]["uuid"],
        message={"role": "user", "content": [{
            "type": "text",
            "text": "Base directory for this skill: %s%s\n\n%s"
                    % (SKILL_BASE, name, body),
        }]},
        isMeta=True,
        sourceToolUseID=call_id(k),
        **replay.common()
    ))
    return lines


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else OUT
    lines = [replay.brief_lines()]
    n, k = 2, 0
    for user_text, calls, reply in TURNS:
        user = replay.user_line(lines[-1]["uuid"], user_text)
        user["uuid"] = uid(n)
        lines.append(user)
        n += 1
        for call in calls:
            if isinstance(call, str):
                lines += skill_load(n, lines[-1]["uuid"], k, call)
                n += 3
            else:
                name, tool_input, content, result, extra = call
                lines += replay.tool_lines(n, lines[-1]["uuid"], call_id(k),
                                           msg_id(k), name, tool_input,
                                           content, result, **extra)
                n += 2
            k += 1
        answer = replay.assistant_line(lines[-1]["uuid"], reply)
        answer["uuid"] = uid(n)
        answer["message"]["id"] = msg_id(k)
        lines.append(answer)
        n += 1
        k += 1
    with open(out, "w") as fh:
        for line in lines:
            fh.write(json.dumps(line).replace(replay.STAMP, ESCAPED_STAMP)
                     + "\n")
    print("wrote %s" % out)


if __name__ == "__main__":
    main()
