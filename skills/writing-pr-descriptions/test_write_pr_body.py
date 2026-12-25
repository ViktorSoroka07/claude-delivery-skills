#!/usr/bin/env python3
"""Fixture suite for write-pr-body.py, run against fake_gh.py.

    python3 test_write_pr_body.py           # every test, and the vocabulary check
    python3 test_write_pr_body.py NAME ...  # the named tests only ("vocabulary" names the check)

Prints one PASS or FAIL line per named assertion; mutate_write_pr_body.py reads
those lines. WRITE_PR_BODY_SCRIPT names the script under test (default: the
sibling), which is how the mutation sweep tests a scratch copy.
"""

import collections
import contextlib
import importlib.util
import io
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.environ.get("WRITE_PR_BODY_SCRIPT", os.path.join(HERE, "write-pr-body.py"))
FORGE = os.path.join(HERE, "fake_gh.py")
REPO = "owner/repo"

EXPECTED_VOCAB = [
    "WRITTEN", "DRY-RUN", "UNSUPPORTED-FORGE", "EMPTY-FILE", "BAD-ATTACHMENT", "READ-FAILED", "WRITE-FAILED",
    "STALE-FILE", "PHRASE-NOT-IN-FILE", "PHRASE-NOT-NEW", "FOREIGN-TEXT", "DROP-MATCHES-NOTHING",
    "LIVE-MOVED", "READBACK-DIFFERS", "PHRASE-CHECK-FAILED",
]

BOT = "<!-- bot:start -->\n## Release notes\n\n```\nnotes with a\n\nblank line inside\n```\n<!-- bot:end -->"
CREATED = []
SEEN = set()
FAILURES = []


def check(label, ok, detail=""):
    print("%s %s" % ("PASS" if ok else "FAIL", label))
    if not ok:
        FAILURES.append(label)
        if detail:
            print("  " + detail.replace("\n", "\n  "))


class Fixture:
    def __init__(self, live="", request=1, faults=None):
        self.root = tempfile.mkdtemp(prefix="write-pr-body-")
        CREATED.append(self.root)
        self.bin = os.path.join(self.root, "bin")
        self.home = os.path.join(self.root, "home")
        self.state = os.path.join(self.root, "state")
        self.forge = os.path.join(self.root, "forge")
        for d in (self.bin, self.home, self.state, self.forge, os.path.join(self.root, "tmp")):
            os.makedirs(d)
        shim = os.path.join(self.bin, "gh")
        with open(shim, "w") as f:
            f.write('#!/bin/sh\nexec "%s" "%s" "$@"\n' % (sys.executable, FORGE))
        os.chmod(shim, 0o755)
        self.request = request
        self.extra = {}
        self.save({"requests": {"%s#%d" % (REPO, request): {"body": live}}, "faults": faults or {}})

    @property
    def env(self):
        return {"PATH": self.bin + ":/usr/bin:/bin", "HOME": self.home,
                "XDG_STATE_HOME": os.path.join(self.root, "xdg"),
                "PR_BODY_WRITE_STATE": self.state, "FAKE_GH_DIR": self.forge,
                "TMPDIR": os.path.join(self.root, "tmp"), **self.extra}

    def load(self):
        with open(os.path.join(self.forge, "model.json"), encoding="utf-8") as f:
            return json.load(f)

    def save(self, model):
        with open(os.path.join(self.forge, "model.json"), "w", encoding="utf-8") as f:
            json.dump(model, f)

    def live(self, request=None):
        return self.load()["requests"]["%s#%d" % (REPO, request or self.request)]["body"]

    def set_live(self, text, request=None):
        model = self.load()
        model["requests"]["%s#%d" % (REPO, request or self.request)] = {"body": text}
        self.save(model)

    def calls(self):
        try:
            with open(os.path.join(self.forge, "calls.jsonl"), encoding="utf-8") as f:
                return [json.loads(line) for line in f]
        except FileNotFoundError:
            return []

    def edits(self):
        return [c for c in self.calls() if c["argv"][:2] == ["pr", "edit"]]

    def file(self, text, name="body.md"):
        path = os.path.join(self.root, name)
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        return path

    def run(self, path, *flags, repo=REPO, request=None):
        argv = [sys.executable, SCRIPT, "--repo", repo, "--request", str(request or self.request),
                "--file", path] + list(flags)
        proc = subprocess.run(argv, capture_output=True, env=self.env, cwd=self.root, timeout=120)
        out = proc.stdout.decode("utf-8", "replace")
        status = out.strip().splitlines()[-1].split(" ", 1)[0] if out.strip() else ""
        SEEN.add(status)
        return proc.returncode, out, status

    def state_files(self):
        return sorted(os.listdir(self.state))


def refused(label, fx, status, got, edits_before=0):
    rc, out, seen = got
    check("%s: stops %s" % (label, status), seen == status and rc == 1, out)
    check("%s: no write reached the stand-in" % label, len(fx.edits()) == edits_before)


# --- the tests ----------------------------------------------------------------


def test_first_write():
    fx = Fixture(live="")
    path = fx.file("# Title\n\nNEW1 the new behaviour.\n")
    rc, out, status = fx.run(path, "--new-phrase", "NEW1")
    check("a first write onto an empty body: written", status == "WRITTEN" and rc == 0, out)
    check("a first write: the stored body is the file", fx.live().strip() == "# Title\n\nNEW1 the new behaviour.", fx.live())
    check("a first write: the record is saved", len(fx.state_files()) == 1)
    check("a first write: the client is told never to prompt", fx.calls()[-1]["prompt_disabled"] == "1")

    fx = Fixture(live="The author's own first draft.\n\nCloses #5")
    path = fx.file("Rewritten.\n\nNEW1 here.\n")
    got = fx.run(path, "--new-phrase", "NEW1")
    refused("a first write over text the file does not carry", fx, "FOREIGN-TEXT", got)
    check("a first write over foreign text: the text is printed", "The author's own first draft." in got[1] and "Closes #5" in got[1], got[1])
    check("a first write over foreign text: no record is saved", fx.state_files() == [])
    rc, out, status = fx.run(path, "--new-phrase", "NEW1", "--drop", "first draft", "--drop", "Closes #5")
    check("a first write with each block named as dropped: written", status == "WRITTEN" and rc == 0, out)
    check("a dropped block is gone from the stored body", "first draft" not in fx.live())


def test_bot_section():
    fx = Fixture(live="")
    path = fx.file("Intro.\n\nNEW1 first.\n")
    check("a bot's section: the first write lands", fx.run(path, "--new-phrase", "NEW1")[2] == "WRITTEN")
    fx.set_live(fx.live() + "\n\n" + BOT)
    stale = fx.file("Intro.\n\nNEW1 first.\n\nNEW2 second.\n", "stale.md")
    got = fx.run(stale, "--new-phrase", "NEW2")
    refused("a rewrite from a copy older than the bot's section", fx, "FOREIGN-TEXT", got, edits_before=1)
    check("a bot's section: the whole fenced block is printed, blank line inside it", "notes with a\n\nblank line inside" in got[1], got[1])
    check("a bot's section: the live body is untouched", "bot:end" in fx.live())
    fresh = fx.file("Intro.\n\nNEW1 first.\n\nNEW2 second.\n\n" + BOT + "\n", "fresh.md")
    rc, out, status = fx.run(fresh, "--new-phrase", "NEW2")
    check("a bot's section carried into the file: written", status == "WRITTEN" and rc == 0, out)
    check("a bot's section: its tail is byte-identical after the write", fx.live().rstrip("\n").endswith(BOT), fx.live())

    fx.set_live(fx.live() + "\n\nA reviewer pasted this line.")
    own = fx.file("Intro.\n\nNEW1 first.\n\nNEW2 second.\n\nNEW3 third.\n\n" + BOT + "\n", "own.md")
    got = fx.run(own, "--new-phrase", "NEW3")
    refused("a person's edit made after the last write", fx, "FOREIGN-TEXT", got, edits_before=2)
    check("a person's edit: their line is printed", "A reviewer pasted this line." in got[1], got[1])


def test_own_text_may_go():
    fx = Fixture(live="")
    check("own text: the first write lands", fx.run(fx.file("Keep.\n\nOLD1 to be rewritten.\n"), "--new-phrase", "OLD1")[2] == "WRITTEN")
    rc, out, status = fx.run(fx.file("Keep.\n\nNEW2 replaces it.\n", "two.md"), "--new-phrase", "NEW2", "--removed-phrase", "OLD1")
    check("a block this script wrote may be rewritten away without --drop", status == "WRITTEN" and rc == 0, out)
    check("a removed phrase is gone from the stored body", "OLD1" not in fx.live() and "NEW2" in fx.live())


def test_own_text_through_two_writes():
    fx = Fixture(live="")
    check("two writes: the first lands", fx.run(fx.file("Keep.\n\nOLD1 to be rewritten.\n"), "--new-phrase", "OLD1")[2] == "WRITTEN")
    check("two writes: the second keeps the block", fx.run(fx.file("Keep.\n\nOLD1 to be rewritten.\n\nNEW2 added.\n", "two.md"), "--new-phrase", "NEW2")[2] == "WRITTEN")
    rc, out, status = fx.run(fx.file("Keep.\n\nNEW3 replaced it.\n", "three.md"), "--new-phrase", "NEW3", "--removed-phrase", "OLD1")
    check("a block this script wrote, carried through a second write, may still be rewritten away", status == "WRITTEN" and rc == 0, out)


def test_stale_file():
    fx = Fixture(live="")
    path = fx.file("Intro.\n\nNEW1 first.\n")
    check("a stale file: the first write lands", fx.run(path, "--new-phrase", "NEW1")[2] == "WRITTEN")
    got = fx.run(path, "--new-phrase", "NEW2")
    refused("a file identical to the last write, a change claimed", fx, "STALE-FILE", got, edits_before=1)
    got = fx.run(fx.file("Intro.\r\n\r\nNEW1 first.\r\n", "crlf.md"), "--new-phrase", "NEW2")
    refused("the same file with other line endings", fx, "STALE-FILE", got, edits_before=1)
    got = fx.run(fx.file("Intro.\n\nNEW1 first.\n\nAnother section.\n", "other.md"), "--new-phrase", "NEW2")
    refused("a changed file that lacks the claimed phrase", fx, "PHRASE-NOT-IN-FILE", got, edits_before=1)
    got = fx.run(fx.file("Intro.\n\nNEW1 first.\n\nNEW2 here.\n", "kept.md"), "--removed-phrase", "NEW1")
    refused("a removed phrase the file still carries", fx, "PHRASE-NOT-IN-FILE", got, edits_before=1)


def test_phrase_must_discriminate():
    fx = Fixture(live="Intro.\n\nNEW1 already live.")
    got = fx.run(fx.file("Intro.\n\nNEW1 already live.\n\nMore.\n"), "--new-phrase", "NEW1")
    refused("a new phrase the live body already carries", fx, "PHRASE-NOT-NEW", got)
    fx = Fixture(live="Intro.")
    got = fx.run(fx.file("Intro.\n\nNEW1 here.\n"), "--removed-phrase", "GONE9")
    refused("a removed phrase the live body never carried", fx, "PHRASE-NOT-NEW", got)


def test_readback():
    fx = Fixture(live="", faults={"alter_body": True})
    rc, out, status = fx.run(fx.file("Intro.\n\nNEW1 stored-as-sent here.\n"), "--new-phrase", "NEW1")
    check("a stored body that differs from what was sent: stops READBACK-DIFFERS", status == "READBACK-DIFFERS" and rc == 1, out)
    check("a read-back that differs: the difference is printed", "-NEW1 stored-as-sent" in out and "+NEW1 stored-altered" in out, out)
    check("a read-back that differs: the body now live is kept as the record", len(fx.state_files()) == 1)
    fx.save(dict(fx.load(), faults={}))
    got = fx.run(fx.file("Intro.\n\nNEW2 next.\n", "next.md"), "--new-phrase", "NEW2")
    check("after a read-back that differed, the block the forge altered is not taken as the script's own", got[2] == "FOREIGN-TEXT", got[1])

    fx = Fixture(live="", faults={"late_text": {"read": 3, "append": "\n\nReviewer's late comment, long enough to matter."}})
    got = fx.run(fx.file("Intro.\n\nNEW1 first.\n"), "--new-phrase", "NEW1")
    check("a person's edit that lands before the read-back: stops READBACK-DIFFERS", got[2] == "READBACK-DIFFERS", got[1])
    fx.save(dict(fx.load(), faults={}))
    got = fx.run(fx.file("Intro.\n\nNEW1 first.\n\nNEW2 second.\n", "two.md"), "--new-phrase", "NEW2")
    refused("the retry after it, from a file that lacks the person's edit", fx, "FOREIGN-TEXT", got, edits_before=1)

    fx = Fixture(live="Their first block.\n\nTheir second block.", faults={"alter_body": True})
    rc, out, status = fx.run(fx.file("Mine.\n\nNEW1 stored-as-sent here.\n"), "--new-phrase", "NEW1", "--drop", "first", "--drop", "second")
    check("a write that landed and failed its read-back still lists what it dropped", status == "READBACK-DIFFERS" and "dropped on purpose: Their first block." in out, out)

    fx = Fixture(live="Old body.", faults={"drop_write": True})
    rc, out, status = fx.run(fx.file("Old body.\n\nNEW1 here.\n"), "--new-phrase", "NEW1")
    check("a write the forge reported done and did not store: stops READBACK-DIFFERS", status == "READBACK-DIFFERS" and rc == 1, out)

    fx = Fixture(live="", faults={"upload_images": True})
    shot = os.path.join(fx.root, "shot.png")
    open(shot, "wb").write(b"png")
    rc, out, status = fx.run(fx.file("Intro.\n\n![the frame](./shot.png)\n\nNEW1 here.\n"), "--new-phrase", "NEW1",
                             "--attach", "./shot.png#the frame")
    check("an image reference the forge rewrote to its upload: written", status == "WRITTEN" and rc == 0, out)
    check("an attached image: the upload address is stored", "user-attachments/assets/" in fx.live())
    check("an attached image: the attach flag reached the client", fx.edits()[0]["argv"][-2:] == ["--attach", "./shot.png#the frame"])

    fx = Fixture(live="", faults={"newline": True})
    rc, out, status = fx.run(fx.file("Intro.\n\nNEW1 here."), "--new-phrase", "NEW1")
    check("a trailing newline the forge appended: written", status == "WRITTEN" and rc == 0, out)

    fx = Fixture(live="", faults={"upload_images": True})
    open(os.path.join(fx.root, "shot.png"), "wb").write(b"png")
    rc, out, status = fx.run(fx.file("Intro.\n\n![f](./shot.png)\n"), "--new-phrase", "./shot.png", "--attach", "./shot.png#f")
    check("a new phrase that was the rewritten reference: stops PHRASE-CHECK-FAILED", status == "PHRASE-CHECK-FAILED" and rc == 1, out)


def test_removed_phrase_survives_the_comparison():
    fx = Fixture(live="Intro.\n\n![a](https://github.com/user-attachments/assets/old-asset-7)",
                 faults={"keep_old_image": True})
    open(os.path.join(fx.root, "new.png"), "wb").write(b"png")
    rc, out, status = fx.run(fx.file("Intro.\n\n![a](./new.png)\n"), "--removed-phrase", "old-asset-7", "--drop", "old-asset-7",
                             "--attach", "./new.png#a")
    check("a removed phrase that the comparison cannot see still in the stored body: stops PHRASE-CHECK-FAILED",
          status == "PHRASE-CHECK-FAILED" and rc == 1, out)


def test_drop_names_nothing():
    fx = Fixture(live="Their text.")
    got = fx.run(fx.file("Mine.\n\nNEW1 here.\n"), "--new-phrase", "NEW1", "--drop", "no such text")
    refused("--drop that matches nothing the file would erase", fx, "DROP-MATCHES-NOTHING", got)
    got = fx.run(fx.file("Mine.\n\nNEW1 here.\n"), "--new-phrase", "NEW1", "--drop", "Their")
    check("--drop naming the block, no other foreign text: written", got[2] == "WRITTEN", got[1])
    fx = Fixture(live="Their text.\n\nA second block of theirs.")
    got = fx.run(fx.file("Mine.\n\nNEW1 here.\n"), "--new-phrase", "NEW1", "--drop", "Their text")
    refused("--drop covering one of two foreign blocks", fx, "FOREIGN-TEXT", got)
    check("--drop covering one of two: the uncovered block is printed", "A second block of theirs." in got[1] and "Their text." not in got[1], got[1])


def test_dry_run():
    fx = Fixture(live="")
    rc, out, status = fx.run(fx.file("Intro.\n\nNEW1 here.\n"), "--new-phrase", "NEW1", "--dry-run")
    check("--dry-run: every check passes and says so", status == "DRY-RUN" and rc == 0, out)
    check("--dry-run: nothing is written and no record kept", fx.edits() == [] and fx.state_files() == [] and fx.live() == "")
    fx = Fixture(live="Their text.")
    got = fx.run(fx.file("Mine.\n\nNEW1 here.\n"), "--new-phrase", "NEW1", "--dry-run")
    refused("--dry-run still refuses foreign text", fx, "FOREIGN-TEXT", got)
    fx = Fixture(live="Their text.\n\n```\nfenced\n\nbot log\n```")
    rc, out, status = fx.run(fx.file("Mine.\n\nNEW1 here.\n"), "--new-phrase", "NEW1", "--dry-run", "--drop", "Their", "--drop", "fenced", "--drop", "bot log")
    check("--dry-run lists what it would drop", status == "DRY-RUN" and "would drop: Their text." in out and "would drop: ``` (5 lines)" in out, out)


def test_refusals_before_the_forge():
    fx = Fixture(live="")
    got = fx.run(fx.file("Intro.\n\nNEW1 here.\n"), "--new-phrase", "NEW1", repo="forge.example.invalid/org/proj/_git/repo")
    check("a repository that is not OWNER/REPO: stops UNSUPPORTED-FORGE", got[2] == "UNSUPPORTED-FORGE" and got[0] == 1, got[1])
    check("an unsupported forge: the client is never called", fx.calls() == [])
    got = fx.run(fx.file("  \n\n"), "--new-phrase", "NEW1")
    check("an empty body file: stops EMPTY-FILE", got[2] == "EMPTY-FILE" and got[0] == 1, got[1])
    got = fx.run(os.path.join(fx.root, "absent.md"), "--new-phrase", "NEW1")
    check("a body file that does not exist: stops EMPTY-FILE", got[2] == "EMPTY-FILE" and got[0] == 1, got[1])
    check("an empty file: the client is never called", fx.calls() == [])
    proc = subprocess.run([sys.executable, SCRIPT, "--repo", REPO, "--request", "1", "--file", fx.file("x")],
                          capture_output=True, env=fx.env)
    check("no phrase named: a usage error, nothing called", proc.returncode == 2 and fx.calls() == [])
    for flag in ("--new-phrase", "--removed-phrase", "--drop"):
        proc = subprocess.run([sys.executable, SCRIPT, "--repo", REPO, "--request", "1", "--file", fx.file("x"),
                               "--new-phrase", "NEW1", flag, " "], capture_output=True, env=fx.env)
        check("a blank %s: a usage error, nothing called" % flag, proc.returncode == 2 and fx.calls() == [])


def test_forge_failures():
    fx = Fixture(live="", faults={"fail_read": True})
    got = fx.run(fx.file("Intro.\n\nNEW1 here.\n"), "--new-phrase", "NEW1")
    refused("a live body that cannot be read", fx, "READ-FAILED", got)
    fx = Fixture(live="", faults={"fail_write": True})
    got = fx.run(fx.file("Intro.\n\nNEW1 here.\n"), "--new-phrase", "NEW1")
    check("a write the client refuses: stops WRITE-FAILED", got[2] == "WRITE-FAILED" and got[0] == 1, got[1])
    check("a refused write: no record is saved", fx.state_files() == [])
    fx = Fixture(live="")
    got = fx.run(fx.file("Intro.\n\nNEW1 here.\n"), "--new-phrase", "NEW1", request=99)
    check("a request the forge does not know: stops READ-FAILED", got[2] == "READ-FAILED", got[1])


def test_records_are_per_request():
    fx = Fixture(live="")
    check("per request: the first write lands", fx.run(fx.file("Intro.\n\nNEW1 here.\n"), "--new-phrase", "NEW1")[2] == "WRITTEN")
    model = fx.load()
    model["requests"]["%s#2" % REPO] = {"body": "Intro.\n\nNEW1 here."}
    fx.save(model)
    got = fx.run(fx.file("Different.\n\nNEW7 here.\n", "two.md"), "--new-phrase", "NEW7", request=2)
    check("another request's body is not exempted by this one's record", got[2] == "FOREIGN-TEXT", got[1])
    check("records are kept apart per request", len(fx.state_files()) == 1)
    fx.run(fx.file("Different.\n\nNEW7 here.\n", "two.md"), "--new-phrase", "NEW7", "--drop", "Intro", "--drop", "NEW1", request=2)
    check("two requests keep two records", len(fx.state_files()) == 2, str(fx.state_files()))


def test_what_counts_as_carried():
    fx = Fixture(live="Intro.\n\nDone\n\n" + "x" * 41 + " a long distinct block of live text")
    path = fx.file("Intro.\n\nStatus:\nDone\ndusted.\n\nNEW1 here.\n" + "x" * 41 + " a long distinct block of live text\nfolded in.\n")
    got = fx.run(path, "--new-phrase", "NEW1")
    check("a short live block is carried only as a whole block", got[2] == "FOREIGN-TEXT" and "Done" in got[1], got[1])
    check("a long live block folded into a longer block is carried", "long distinct" not in got[1], got[1])

    fx = Fixture(live="Intro.  \r\n\r\nSecond block,\r\nin two lines.\r\n")
    got = fx.run(fx.file("Intro.\n\nSecond block,\nin two lines.\n\nNEW1 here.\n"), "--new-phrase", "NEW1")
    check("line endings and trailing spaces do not make a block foreign", got[2] == "WRITTEN", got[1])

    for kind, shot, local_ref in (
            ("an uploaded image", "![frame](https://github.com/user-attachments/assets/123)", "![frame](./shot.png)"),
            ("an uploaded HTML image", '<img src="https://github.com/user-attachments/assets/9" alt="a" width="100%">',
             '<img src="./a.png" alt="a" width="100%">')):
        fx = Fixture(live="Intro.\n\n%s\n" % shot)
        got = fx.run(fx.file("Intro.\n\n%s\n\nNEW1 here.\n" % local_ref), "--new-phrase", "NEW1")
        refused("%s no record holds, a local reference in its place" % kind, fx, "FOREIGN-TEXT", got)
        got = fx.run(fx.file("Intro.\n\n%s\n\nNEW1 here.\n" % shot, "kept.md"), "--new-phrase", "NEW1")
        check("%s carried by its upload address is not foreign" % kind, got[2] == "WRITTEN", got[1])

    fx = Fixture(live="Intro.\n\n![frame](https://example.invalid/other.png)\n\nBot line.")
    got = fx.run(fx.file("Intro.\n\nNEW1 here.\n"), "--new-phrase", "NEW1")
    check("a live image the file does not carry at all is foreign", got[2] == "FOREIGN-TEXT" and "other.png" in got[1], got[1])


def test_duplicates_and_uploads():
    mine = "Reviewer X note here."
    fx = Fixture(live="")
    check("duplicates: the first write lands", fx.run(fx.file("A1.\n\n" + mine + "\n"), "--new-phrase", "A1")[2] == "WRITTEN")
    fx.set_live(fx.live() + "\n\n" + mine)
    got = fx.run(fx.file("A1.\n\nA2.\n", "two.md"), "--new-phrase", "A2")
    refused("a bot's copy of a block the script also wrote", fx, "FOREIGN-TEXT", got, edits_before=1)

    fx = Fixture(live="")
    shot = "![Image](./a.png)"
    open(os.path.join(fx.root, "a.png"), "wb").write(b"png")
    fx.save(dict(fx.load(), faults={"upload_images": True}))
    check("a pasted screenshot: the first write lands with an upload", fx.run(fx.file("Intro.\n\n" + shot + "\n\nNEW1 a.\n"), "--new-phrase", "NEW1", "--attach", "./a.png#Image")[2] == "WRITTEN")
    own_upload = fx.live()
    fx.set_live(own_upload + "\n\n![Image](https://github.com/user-attachments/assets/REVIEWER-OWN)")
    got = fx.run(fx.file("Intro.\n\nNEW2 b.\n", "two.md"), "--new-phrase", "NEW2")
    refused("a reviewer's pasted screenshot with the same alt text", fx, "FOREIGN-TEXT", got, edits_before=1)
    fx.set_live(own_upload)
    rc, out, status = fx.run(fx.file("Intro.\n\nNEW2 b.\n", "three.md"), "--new-phrase", "NEW2")
    check("an upload this script wrote may be rewritten away", status == "WRITTEN" and rc == 0, out)

    fx = Fixture(live="Their note, said twice.\n\nTheir note, said twice.")
    got = fx.run(fx.file("Mine.\n\nTheir note, said twice.\n\nNEW1 a.\n"), "--new-phrase", "NEW1")
    refused("two identical live blocks where the file carries one", fx, "FOREIGN-TEXT", got)

    fx = Fixture(live="Intro.\n\nbot long line that is clearly longer than forty chars ok")
    check("a merged block: the first write carries the bot's line inside a block of its own", fx.run(fx.file("bot long line that is clearly longer than forty chars ok\nmine line\n\nNEW1 a.\n"), "--new-phrase", "NEW1", "--drop", "Intro")[2] == "WRITTEN")
    got = fx.run(fx.file("Other.\n\nNEW2 b.\n", "two.md"), "--new-phrase", "NEW2")
    refused("the bot's line after it was merged into a block the script wrote", fx, "FOREIGN-TEXT", got, edits_before=1)


def test_counted_own_blocks():
    fx = Fixture(live="")
    check("short duplicates: the first write lands", fx.run(fx.file("A.\n\n---\n\nB.\n\n---\n\nNEW1 a.\n"), "--new-phrase", "NEW1")[2] == "WRITTEN")
    rc, out, status = fx.run(fx.file("A.\n\nB.\n\nNEW2 b.\n", "two.md"), "--new-phrase", "NEW2")
    check("two identical short blocks the script wrote may both go", status == "WRITTEN" and rc == 0, out)


def test_mixed_image_blocks():
    up = "https://github.com/user-attachments/assets/"
    fx = Fixture(live="Intro.\n\n![a](%sA1) ![b](%sREVIEWER)" % (up, up))
    got = fx.run(fx.file("Intro.\n\n![a](%sA1) ![b](%sB1)\n\nNEW1 x.\n" % (up, up)), "--new-phrase", "NEW1")
    check("a block where a person replaced one upload the file carries verbatim: stops FOREIGN-TEXT", got[2] == "FOREIGN-TEXT", got[1])

    fx = Fixture(live="")
    open(os.path.join(fx.root, "a.png"), "wb").write(b"png")
    fx.save(dict(fx.load(), faults={"upload_images": True}))
    check("an image of the script's own: the first write lands", fx.run(fx.file("Intro.\n\n![Image](./a.png)\n\nNEW1 a.\n"), "--new-phrase", "NEW1", "--attach", "./a.png#Image")[2] == "WRITTEN")
    own = fx.live().split("\n\n")[1]
    fx.set_live("Intro.\n\n![Image](%sREVIEWER)\n\n%s\n\nNEW1 a." % (up, own))
    got = fx.run(fx.file("Intro.\n\n![Image](./a.png)\n\nNEW1 a.\n\nNEW2 b.\n", "two.md"), "--new-phrase", "NEW2")
    refused("a reviewer's image with the same alt text placed before the script's own", fx, "FOREIGN-TEXT", got, edits_before=1)

    fx = Fixture(live="")
    rc, out, status = fx.run(fx.file("Intro.\n\n![a](./a.png)\n\nNEW1 x.\n"), "--new-phrase", "NEW1")
    check("a local image with no attachment is named before the write", "no --attach carries: ./a.png" in out, out)

    fx = Fixture(live="")
    open(os.path.join(fx.root, "shot.png"), "wb").write(b"png")
    fx.save(dict(fx.load(), faults={"upload_images": True}))
    rc, out, status = fx.run(fx.file('Intro.\n\n<img src="./shot.png" alt="f">\n\nNEW1 x.\n'), "--new-phrase", "NEW1", "--attach", "./shot.png#f")
    check("an img tag's local reference the forge rewrote to its upload: written", status == "WRITTEN" and rc == 0, out)
    check("an img tag: the upload address is stored", "user-attachments/assets/" in fx.live())

    fx = Fixture(live="", faults={"alter_body": True})
    rc, out, status = fx.run(fx.file("Intro.\n\n![cov](https://img.example.invalid/stored-as-sent.svg)\n\nNEW1 x.\n"), "--new-phrase", "NEW1")
    check("a badge address the forge altered: stops READBACK-DIFFERS", status == "READBACK-DIFFERS" and rc == 1, out)
    fx = Fixture(live="", faults={"alter_body": True})
    rc, out, status = fx.run(fx.file('Intro.\n\n<img src="https://img.example.invalid/stored-as-sent.svg" alt="c">\n\nNEW1 x.\n'), "--new-phrase", "NEW1")
    check("an html badge address the forge altered: stops READBACK-DIFFERS", status == "READBACK-DIFFERS" and rc == 1, out)

    fx = Fixture(live="")
    open(os.path.join(fx.root, "shot.png"), "wb").write(b"png")
    fx.save(dict(fx.load(), faults={"upload_images": True}))
    rc, out, status = fx.run(fx.file("Intro.\n\n![f](./shot.png)\n\nThe file `./shot.png` is the frame.\n\nNEW1 x.\n"),
                             "--new-phrase", "NEW1", "--attach", "./shot.png#f")
    check("an attachment's name left in prose or a code span is not a local reference", status == "WRITTEN" and rc == 0, out)


def test_image_addresses():
    for label, address in (("data", "data:image/png;base64,stored-as-sent"),
                           ("protocol-relative", "//evil.example/stored-as-sent.svg"),
                           ("root-relative", "/stored-as-sent.png"),
                           ("lookalike host", "https://notgithubusercontent.com/stored-as-sent"),
                           ("raw host", "https://raw.githubusercontent.com/o/r/main/stored-as-sent.svg"),
                           ("dot-segment upload", "https://github.com/user-attachments/../stored-as-sent")):
        fx = Fixture(live="", faults={"alter_body": True})
        got = fx.run(fx.file("Intro.\n\n![x](%s)\n\nNEW1 a.\n" % address), "--new-phrase", "NEW1")
        check("a %s address the forge altered: stops READBACK-DIFFERS" % label, got[2] == "READBACK-DIFFERS", got[1])
    fx = Fixture(live="")
    open(os.path.join(fx.root, "a.png"), "wb").write(b"png")
    fx.save(dict(fx.load(), faults={"upload_images": True}))
    rc, out, status = fx.run(fx.file('Intro.\n\n<img data-src="https://x.invalid/a" src="./a.png" alt="a">\n\nNEW1 a.\n'),
                             "--new-phrase", "NEW1", "--attach", "./a.png#a")
    check("an img tag's src is the attribute that is rewritten, not data-src", status == "WRITTEN" and rc == 0, out)
    fx = Fixture(live="")
    open(os.path.join(fx.root, "a_(1).png"), "wb").write(b"png")
    fx.save(dict(fx.load(), faults={"upload_images": True}))
    rc, out, status = fx.run(fx.file("Intro.\n\n![a](./a_(1).png)\n\nNEW1 a.\n"), "--new-phrase", "NEW1", "--attach", "./a_(1).png#a")
    check("a file name with parentheses is one image reference", status == "WRITTEN" and rc == 0, out)
    fx = Fixture(live="")
    open(os.path.join(fx.root, "a.png"), "wb").write(b"png")
    rc, out, status = fx.run(fx.file("Intro.\n\n![a](./a.png)\n\nNEW1 a.\n"), "--new-phrase", "NEW1", "--attach", "./a.png#a")
    check("an attachment the forge left as a local reference: stops READBACK-DIFFERS", status == "READBACK-DIFFERS" and rc == 1, out)


def test_carried_text_stays_protected():
    fx = Fixture(live="Intro.\n\nCoverage bot: 87.5 percent of lines are covered by the suite.")
    bot = "Coverage bot: 87.5 percent of lines are covered by the suite."
    check("carried text: the first write carries the bot's block", fx.run(fx.file("Mine.\n\nNEW1 a.\n\n" + bot + "\n"), "--new-phrase", "NEW1", "--drop", "Intro")[2] == "WRITTEN")
    got = fx.run(fx.file("Mine.\n\nNEW1 a.\n\nNEW2 b.\n", "two.md"), "--new-phrase", "NEW2")
    refused("a block an earlier write only carried, left out of a later file", fx, "FOREIGN-TEXT", got, edits_before=1)
    check("carried text: the live body keeps the block", bot in fx.live())
    check("carried text: the bot's block is printed", bot in got[1], got[1])


def test_drops_are_reported():
    fx = Fixture(live="Their first block.\n\nTheir second block.")
    rc, out, status = fx.run(fx.file("Mine.\n\nNEW1 here.\n"), "--new-phrase", "NEW1", "--drop", "first", "--drop", "second")
    check("dropped blocks are listed before the status", status == "WRITTEN" and "dropped on purpose: Their first block." in out
          and "dropped on purpose: Their second block." in out, out)


def test_live_body_moves():
    fx = Fixture(live="", faults={"late_text": {"read": 2, "append": "Late reviewer line."}})
    got = fx.run(fx.file("Intro.\n\nNEW1 here.\n"), "--new-phrase", "NEW1")
    refused("a body that changes between the check and the write", fx, "LIVE-MOVED", got)
    check("a body that moved: the late text is still live", fx.live() == "Late reviewer line.")
    fx = Fixture(live="", faults={"fail_read_from": {"read": 3}})
    rc, out, status = fx.run(fx.file("Intro.\n\nNEW1 here.\n"), "--new-phrase", "NEW1")
    check("a read-back that cannot be read says the write may have landed", status == "READ-FAILED" and "may have landed" in out and len(fx.edits()) == 1, out)
    fx = Fixture(live="", faults={"no_body_key": True})
    refused("an answer with no body key", fx, "READ-FAILED", fx.run(fx.file("Intro.\n\nNEW1 here.\n"), "--new-phrase", "NEW1"))


def test_images_of_other_hosts_are_text():
    for kind, live, file in (
            ("badge", "Intro.\n\n![cov](https://img.example.invalid/coverage-91.svg)",
             "Intro.\n\n![cov](./coverage.svg)\n\nNEW1 here.\n"),
            ("html badge", 'Intro.\n\n<img src="https://img.example.invalid/c-91.svg" alt="c">',
             'Intro.\n\n<img src="./c.svg" alt="c">\n\nNEW1 here.\n')):
        fx = Fixture(live=live)
        refused("a %s whose address a person changed" % kind, fx, "FOREIGN-TEXT", fx.run(fx.file(file), "--new-phrase", "NEW1"))


def test_edges():
    fx = Fixture(live="Intro.\n\nPreview: https://pr-12.example.invalid/app/1 is the current preview")
    got = fx.run(fx.file("Intro.\n\nPreview: https://pr-12.example.invalid/app/1 is the current preview-old\n\nNEW1 here.\n"), "--new-phrase", "NEW1")
    refused("a long live line that is only the start of a file line", fx, "FOREIGN-TEXT", got)

    fx = Fixture(live="")
    got = fx.run(fx.file("Intro.\n\nNEW1 here.\n"), "--new-phrase", "NEW1", repo="owner/repo\n")
    check("a repository name with a trailing newline: stops UNSUPPORTED-FORGE", got[2] == "UNSUPPORTED-FORGE", got[1])

    fx = Fixture(live="", faults={"fail_write": True})
    got = fx.run(fx.file("Intro.\n\nNEW1 here.\n"), "--new-phrase", "NEW1")
    check("a client error of three lines: the status is still the last line", got[2] == "WRITE-FAILED" and "request id: ABCD:1234" in got[1].splitlines()[-1], got[1])

    fx = Fixture(live="")
    path = fx.file("Intro.\n\nNEW1 here.\n")
    fx.run(path, "--new-phrase", "NEW1")
    fx.set_live("Someone replaced the whole description.")
    got = fx.run(path, "--new-phrase", "NEW1")
    check("an unchanged file over a body that was replaced is not called stale", got[2] != "STALE-FILE", got[1])

    fx = Fixture(live="Their \ud800 text, with a lone surrogate.")
    got = fx.run(fx.file("Mine.\n\nNEW1 here.\n"), "--new-phrase", "NEW1")
    check("a live body that cannot be printed whole still ends in its status", got[2] == "FOREIGN-TEXT" and got[0] == 1, got[1])

    fx = Fixture(live="Їхній опис.")
    fx.extra = {"PYTHONIOENCODING": "cp1252"}
    got = fx.run(fx.file("Mine.\n\nNEW1 here.\n"), "--new-phrase", "NEW1")
    check("a live body the console's encoding cannot spell is printed as written",
          got[2] == "FOREIGN-TEXT" and "Їхній опис." in got[1], got[1])

    fx = Fixture(live="")
    fx.run(fx.file("Intro.\n\nNEW1 here.\n"), "--new-phrase", "NEW1")
    got = fx.run(fx.file("Intro.\n\nNEW1 here.\n"), "--new-phrase", "NEW2", repo="Owner/Repo")
    check("the same repository spelled in another case keeps its record", got[2] == "STALE-FILE", got[1])
    fx = Fixture(live="")
    fx.run(fx.file("Intro.\n\nNEW1 here.\n"), "--new-phrase", "NEW1")
    shutil.copy(os.path.join(fx.state, "owner__repo__1.json"), os.path.join(fx.state, "owner__repo__2.json"))
    model = fx.load()
    model["requests"]["%s#2" % REPO] = {"body": "Intro.\n\nNEW1 here."}
    fx.save(model)
    got = fx.run(fx.file("Other.\n\nNEW5 here.\n", "o.md"), "--new-phrase", "NEW5", request=2)
    check("a record copied under another request's name is not trusted", got[2] == "FOREIGN-TEXT" and "belongs to" in got[1], got[1])


def test_unrecorded_uploads_stay_theirs():
    up = "https://github.com/user-attachments/assets/"
    fx = Fixture(live="Intro.\n\n![screenshot](%sREVIEWER)" % up)
    open(os.path.join(fx.root, "after.png"), "wb").write(b"png")
    got = fx.run(fx.file("Intro.\n\n![screenshot](./after.png)\n\nNEW1 x.\n"), "--new-phrase", "NEW1", "--attach", "./after.png#screenshot")
    refused("a reviewer's upload where the file adds its own image under the same alt text", fx, "FOREIGN-TEXT", got)

    fx = Fixture(live="")
    for name in ("a.png", "b.png"):
        open(os.path.join(fx.root, name), "wb").write(b"png")
    fx.save(dict(fx.load(), faults={"upload_images": True}))
    check("two images: the first write lands", fx.run(fx.file("Intro.\n\n![Image](./a.png)\n\nNEW1 a.\n"), "--new-phrase", "NEW1", "--attach", "./a.png#Image")[2] == "WRITTEN")
    own = fx.live().split("\n\n")[1]
    fx.set_live("Intro.\n\n![Image](%sREVIEWER)\n\n%s\n\nNEW1 a." % (up, own))
    got = fx.run(fx.file("Intro.\n\n![Image](./a.png)\n\n![Image](./b.png)\n\nNEW1 a.\n\nNEW2 b.\n", "two.md"),
                 "--new-phrase", "NEW2", "--attach", "./a.png#Image", "--attach", "./b.png#Image")
    refused("a reviewer's upload where the file adds a second image under the same alt text", fx, "FOREIGN-TEXT", got, edits_before=1)

    fx = Fixture(live="Intro.\n\n![Image](%sREVIEWER)" % up)
    got = fx.run(fx.file("Intro.\n\n![Image](docs/arch.png)\n\nNEW1 x.\n"), "--new-phrase", "NEW1")
    refused("a reviewer's upload where the file holds a path nothing attaches", fx, "FOREIGN-TEXT", got)


def test_attachment_spellings():
    for label, reference, attach in (("without ./", "./shot.png", "shot.png"), ("with ./", "shot.png", "./shot.png"),
                                     ("by its full path", "./shot.png", None)):
        fx = Fixture(live="")
        shot = os.path.join(fx.root, "shot.png")
        open(shot, "wb").write(b"png")
        rc, out, status = fx.run(fx.file("Intro.\n\n![f](%s)\n\nNEW1 x.\n" % reference), "--new-phrase", "NEW1",
                                 "--attach", (attach or shot) + "#f")
        check("an attachment spelled %s that stays local: stops READBACK-DIFFERS" % label, status == "READBACK-DIFFERS" and rc == 1, out)
        check("an attachment spelled %s is not called unattached" % label, "no --attach carries" not in out, out)

    fx = Fixture(live="")
    open(os.path.join(fx.root, "shot.png"), "wb").write(b"png")
    os.mkdir(os.path.join(fx.root, "sub"))
    rc, out, status = fx.run(fx.file("Intro.\n\n![f](shot.png)\n\nNEW1 x.\n", "sub/body.md"), "--new-phrase", "NEW1",
                             "--attach", "shot.png#f")
    check("an attachment found from the working directory that stays local: stops READBACK-DIFFERS", status == "READBACK-DIFFERS" and rc == 1, out)

    fx = Fixture(live="")
    open(os.path.join(fx.root, "my shot.png"), "wb").write(b"png")
    rc, out, status = fx.run(fx.file("Intro.\n\n![f](my%20shot.png)\n\nNEW1 x.\n"), "--new-phrase", "NEW1",
                             "--attach", "my shot.png#f")
    check("a percent-encoded reference to an attachment is not called unattached", "no --attach carries" not in out, out)
    check("a percent-encoded attachment that stays local: stops READBACK-DIFFERS", status == "READBACK-DIFFERS" and rc == 1, out)

    fx = Fixture(live="")
    rc, out, status = fx.run(fx.file("Intro.\n\n```\n![a](./example.png)\n```\n\nNEW1 x.\n"), "--new-phrase", "NEW1")
    check("a reference inside a fenced example is not named as unattached", "no --attach carries" not in out, out)
    fx = Fixture(live="")
    rc, out, status = fx.run(fx.file("Intro.\n\n![a]()\n\nNEW1 x.\n"), "--new-phrase", "NEW1")
    check("an empty image address is not named as unattached", "no --attach carries" not in out, out)
    fx = Fixture(live="")
    rc, out, status = fx.run(fx.file("```\ncode\n```\n![r](./result.png)\n\nNEW1 x.\n"), "--new-phrase", "NEW1")
    check("an image on the line after a fence is named as unattached", "no --attach carries: ./result.png" in out, out)


def test_write_that_landed_and_failed():
    fx = Fixture(live="Their block to drop.", faults={"fail_after_store": True})
    rc, out, status = fx.run(fx.file("OLD1 mine.\n\nNEW1 here.\n"), "--new-phrase", "NEW1", "--drop", "Their block")
    check("a write that exits non-zero after storing: stops WRITE-FAILED", status == "WRITE-FAILED" and rc == 1, out)
    check("a write that exits non-zero after storing lists what it may have dropped", "dropped, if the write landed: Their block to drop." in out, out)
    fx.save(dict(fx.load(), faults={}))
    rc, out, status = fx.run(fx.file("NEW2 replaces it.\n", "two.md"), "--new-phrase", "NEW2")
    check("after a write that landed and exited non-zero, its text is this script's", status == "WRITTEN" and rc == 0, out)

    fx = Fixture(live="", faults={"fail_write": True})
    fx.run(fx.file("NEW1 here.\n"), "--new-phrase", "NEW1")
    check("a write the client refused outright keeps no record", fx.state_files() == [])


def uploaded_then_dropped(label, body, status_wanted, **faults):
    """A write with one attached image whose read-back fails under `faults`, then a write without the image."""
    fx = Fixture(live="")
    open(os.path.join(fx.root, "a.png"), "wb").write(b"png")
    fx.save(dict(fx.load(), faults=dict(faults, upload_images=True)))
    rc, out, status = fx.run(fx.file(body), "--new-phrase", "NEW1", "--attach", "./a.png#Image")
    check("%s: the first write fails its read-back" % label, status == "READBACK-DIFFERS" and len(fx.edits()) == 1, out)
    model = fx.load()
    fx.save(dict(model, faults={}))
    got = fx.run(fx.file("NEW2 replaces it.\n\nstored-altered.\n\nIntro.\n", "two.md"), "--new-phrase", "NEW2")
    check(label, got[2] == status_wanted, got[1])


def test_uploads_after_a_failed_readback():
    uploaded_then_dropped("after a failed read-back, the script's own uploaded image is still its own",
                          "Intro.\n\n![Image](./a.png)\n\nstored-as-sent.\n\nNEW1 a.\n", "WRITTEN",
                          alter_body=True)
    uploaded_then_dropped("a reviewer's image that landed beside the script's own is not taken as its own",
                          "Intro.\n\n![Image](./a.png)\n\nNEW1 a.\n", "FOREIGN-TEXT",
                          late_text={"read": 3, "append": "\n\n![Image](https://github.com/user-attachments/assets/REVIEWER)"})
    uploaded_then_dropped("an image whose title the forge changed is not taken as the script's own",
                          'Intro.\n\n![Image](./a.png "stored-as-sent")\n\nNEW1 a.\n', "FOREIGN-TEXT", alter_body=True)
    uploaded_then_dropped("an image address the file did not send is not taken as the script's own",
                          "Intro.\n\n![Image](https://github.com/user-attachments/assets/1) ![Image](./a.png)\n\nstored-as-sent.\n\nNEW1 a.\n",
                          "FOREIGN-TEXT", keep_old_image=True, alter_body=True)


def test_owned_block_leaves_the_files_text_alone():
    fx = Fixture(live="")
    open(os.path.join(fx.root, "a.png"), "wb").write(b"png")
    fx.save(dict(fx.load(), faults={"upload_images": True}))
    check("an owned image: the first write lands", fx.run(fx.file("![Image](./a.png)\n\nNEW1 a.\n"), "--new-phrase", "NEW1", "--attach", "./a.png#Image")[2] == "WRITTEN")
    fx.set_live(fx.live().strip() + "\n\n![Image](./x.png)")
    got = fx.run(fx.file("NEW1 a.\n\n![Image](./x.png)\n\nNEW2 b.\n", "two.md"), "--new-phrase", "NEW2")
    check("a live local reference the file carries verbatim is not taken by an owned image", got[2] == "WRITTEN", got[1])


def test_long_duplicates():
    note = "A long note a reviewer left here, well over forty characters of it."
    fx = Fixture(live=note + "\n\nIntro.\n\n" + note)
    got = fx.run(fx.file(note + "\n\nIntro.\n\nNEW1 x.\n"), "--new-phrase", "NEW1")
    refused("two copies of a long live block where the file carries one", fx, "FOREIGN-TEXT", got)
    fx = Fixture(live=note + "\n\n" + note)
    got = fx.run(fx.file("Folded:\n" + note + "\n\nNEW1 x.\n"), "--new-phrase", "NEW1")
    refused("two copies of a long live block where the file folds one into another block", fx, "FOREIGN-TEXT", got)
    fx = Fixture(live=note + "\n\n" + note)
    rc, out, status = fx.run(fx.file("Folded:\n" + note + "\n" + note + "\n\nNEW1 x.\n"), "--new-phrase", "NEW1")
    check("two copies of a long live block both folded into the file: written", status == "WRITTEN" and rc == 0, out)


    fx = Fixture(live=note + "\n\nQuoted:\n" + note)
    got = fx.run(fx.file("Quoted:\n" + note + "\n\nNEW1 x.\n"), "--new-phrase", "NEW1")
    refused("a long block whose only copy in the file belongs to another live block", fx, "FOREIGN-TEXT", got)
    fx = Fixture(live=note + "\n\n" + note)
    rc, out, status = fx.run(fx.file(note + "\n\nFolded:\n" + note + "\n\nNEW1 x.\n"), "--new-phrase", "NEW1")
    check("two copies of a long live block, one kept whole and one folded: written", status == "WRITTEN" and rc == 0, out)

    fx = Fixture(live="", faults={"late_text": {"read": 3, "append": "\n\n" + note}})
    got = fx.run(fx.file(note + "\n\nNEW1 a.\n"), "--new-phrase", "NEW1")
    check("a second copy added during the write: stops READBACK-DIFFERS", got[2] == "READBACK-DIFFERS", got[1])
    got = fx.run(fx.file("NEW2 only.\n", "two.md"), "--new-phrase", "NEW2")
    refused("a copy someone added of a block the script sent is not the script's own", fx, "FOREIGN-TEXT", got, edits_before=1)


def test_client_and_record_failures():
    fx = Fixture(live="", faults={"hang_read": {"seconds": 20}})
    got = fx.run(fx.file("NEW1 here.\n"), "--new-phrase", "NEW1", "--timeout", "1")
    check("a client that gives no answer in time: stops READ-FAILED", got[2] == "READ-FAILED" and "no answer within 1s" in got[1], got[1])

    fx = Fixture(live="")
    empty = os.path.join(fx.root, "no-client")
    os.mkdir(empty)
    fx.extra["PATH"] = empty
    got = fx.run(fx.file("NEW1 here.\n"), "--new-phrase", "NEW1")
    check("a client that cannot be started: stops READ-FAILED", got[2] == "READ-FAILED" and "could not be started" in got[1], got[1])

    fx = Fixture(live="")
    os.rmdir(fx.state)
    open(fx.state, "w").close()
    rc, out, status = fx.run(fx.file("NEW1 here.\n"), "--new-phrase", "NEW1")
    check("a record that cannot be saved: written, and says so", status == "WRITTEN" and rc == 0 and "the record was not saved" in out, out)

    fx = Fixture(live="", faults={"fail_after_store": True, "fail_read_from": {"read": 3}})
    got = fx.run(fx.file("NEW1 here.\n"), "--new-phrase", "NEW1")
    check("a failed write whose re-read fails too: stops WRITE-FAILED", got[2] == "WRITE-FAILED" and got[0] == 1, got[1])
    check("a failed write whose re-read fails too: no record is kept", fx.state_files() == [])


def test_attachment_must_open():
    fx = Fixture(live="")
    os.mkdir(os.path.join(fx.root, "folder.png"))
    body = fx.file("Intro.\n\n![a](./a.png)\n\nNEW1 x.\n")
    for label, name, flags in (("--dry-run with an --attach naming no file", "./a.png#a", ("--dry-run",)),
                               ("a write with an --attach naming a folder", "./folder.png#a", ())):
        got = fx.run(body, "--new-phrase", "NEW1", "--attach", name, *flags)
        check("%s: stops BAD-ATTACHMENT" % label, got[2] == "BAD-ATTACHMENT" and got[0] == 1, got[1])
        check("%s: the client is never called" % label, fx.calls() == [], str(fx.calls()))


def test_fence_lines():
    log = "```\nbot log\n```python\nstill the log\n\nits end\n```"
    fx = Fixture(live=log + "\n\nKeep me, a reviewer wrote this.\n\nDrop me.")
    got = fx.run(fx.file(log + "\n\nNEW1 here.\n"), "--new-phrase", "NEW1", "--drop", "Drop me")
    refused("a drop after a fenced block that holds a fence line with an info string", fx, "FOREIGN-TEXT", got)
    check("a drop after such a block: the paragraph it did not name is printed", "Keep me, a reviewer wrote this." in got[1], got[1])
    fx = Fixture(live=log)
    got = fx.run(fx.file("NEW1 only.\n"), "--new-phrase", "NEW1")
    check("a fenced block holding a fence line with an info string is one block", got[1].count("--- text the file does not carry ---") == 1, got[1])
    fx = Fixture(live="```\ncode\n````\n\nAfter the longer closer.")
    got = fx.run(fx.file("```\ncode\n````\n\nNEW1 here.\n"), "--new-phrase", "NEW1")
    check("a closing fence longer than its opener closes the block", got[2] == "FOREIGN-TEXT" and "code" not in got[1], got[1])


BOT_PARAGRAPH = "Bot block, to go."
NOTE = "Colleague note, to keep."
# Each body holds a block the script's fence reading joins with what follows it, where the forge
# shows the bot's paragraph and the colleague's note as two paragraphs.
JOINED_BY_THE_FENCE_READING = (
    ("a code block opened on a list marker's line", "1. ```sh\n   make test\n   ```\n2. Then push."),
    ("a bullet's code block, fence on the marker's line", "- ```\n  code\n  ```"),
    ("a list item's fence closed by a tab", "1.  Run:\n\n    ```\n    make test\n\t```"),
    ("a bullet's fence closed two columns in", "- Run:\n\n    ```sh\n    make test\n  ```"),
    ("a fence three columns in holding a deeper fence line", "  ```\nshown:\n    ```\nmore\n  ```"),
    ("a fence one column in holding a tab-led fence line", " ```\nshown:\n\t```\nmore\n ```"),
    ("a bullet's fence holding a deeper closing line", "- Run:\n\n   ```\n   code\n      ```\n   ```"),
    ("a tab-led fence line at the top level", "A fence marker looks like this:\n\n\t```"),
    ("a bullet's fence left open", "- item\n  ```\n  code"),
    ("a fence line inside pre", "<pre>\n```\n</pre>"),
    ("a fence line inside a comment", "<!--\n```\n-->"),
    ("a closing line followed by a no-break space", "```\ncode\n```\u00a0\nmore\n```"),
    ("a fence line led by a no-break space", "\u00a0``` is how a fence starts."),
)


def test_pieces_of_a_joined_block():
    for label, pre in JOINED_BY_THE_FENCE_READING:
        fx = Fixture(live=pre + "\n\n%s\n\n%s" % (BOT_PARAGRAPH, NOTE))
        got = fx.run(fx.file(pre + "\n\nNEW1 here.\n"), "--new-phrase", "NEW1", "--drop", "Bot block")
        refused("a drop naming the bot's paragraph after %s" % label, fx, "FOREIGN-TEXT", got)
        check("%s: the colleague's note is printed" % label, NOTE in got[1], got[1])
        check("%s: the colleague's note is still in the live body" % label, NOTE in fx.live())

    pre = JOINED_BY_THE_FENCE_READING[0][1]
    live = pre + "\n\n%s\n\n%s" % (BOT_PARAGRAPH, NOTE)
    fx = Fixture(live=live)
    rc, out, status = fx.run(fx.file(pre + "\n\nNEW1 here.\n"), "--new-phrase", "NEW1", "--drop", "Bot block", "--drop", "Colleague note")
    check("a joined block with each piece the file lacks named: written", status == "WRITTEN" and rc == 0 and NOTE not in fx.live(), out)
    fx = Fixture(live=live)
    rc, out, status = fx.run(fx.file(pre + "\n\n%s\n\nNEW1 here.\n" % NOTE), "--new-phrase", "NEW1", "--drop", "Bot block")
    check("a joined block, the file carrying the note, the bot's paragraph named: written", status == "WRITTEN" and rc == 0, out)
    check("a joined block, written: the note stays and the bot's paragraph goes", NOTE in fx.live() and BOT_PARAGRAPH not in fx.live(), fx.live())

    fx = Fixture(live="Their text.\n\n```\nfenced\n\nbot log\n```")
    got = fx.run(fx.file("Mine.\n\nNEW1 here.\n"), "--new-phrase", "NEW1", "--drop", "bot log")
    refused("a fenced block with a blank line inside, one piece named", fx, "FOREIGN-TEXT", got)
    check("a fenced block, one piece named: the other piece is printed", "fenced" in got[1] and "Their text." in got[1], got[1])


def test_second_write_after_a_joined_block():
    pre = JOINED_BY_THE_FENCE_READING[0][1]
    fence_led = JOINED_BY_THE_FENCE_READING[-1][1]
    steps = (
        ("a drop of the bot's paragraph with the note carried", pre + "\n\n%s\n\n%s" % (BOT_PARAGRAPH, NOTE),
         pre + "\n\n%s\n\nNEW1 here.\n" % NOTE, ("--drop", "Bot block"), pre + "\n\nNEW2 here.\n"),
        ("an edit of a list line with the note carried", pre + "\n\n" + NOTE,
         pre.replace("make test", "make check") + "\n\n%s\n\nNEW1 here.\n" % NOTE, ("--drop", "make test"),
         pre.replace("make test", "make check") + "\n\nNEW2 here.\n"),
        ("a note the fence reading had joined to the paragraph before it, carried alone",
         "%s\n\n%s\n\n%s" % (fence_led, BOT_PARAGRAPH, NOTE), "%s\n\nNEW1 here.\n" % NOTE,
         ("--drop", "how a fence starts", "--drop", "Bot block"), "NEW2 here.\n"))
    # Longer than SHORT_BLOCK: a shorter note is not carried as lines of a larger piece, so the first write is refused.
    long_note = "Colleague note: keep the migration flag off until Friday's release."
    tab_led, nbsp_led = JOINED_BY_THE_FENCE_READING[7][1], JOINED_BY_THE_FENCE_READING[-1][1]
    again = "## Testing\nRan the suite again on the new runner.\n\nNEW2 here.\n"
    for place, heading in (("under a paragraph line", "Ran the suite on the new runner.\n"),
                           ("under a heading", "## Testing\n")):
        for label, pre, flags in (("a tab-led fence line", tab_led, ("--drop", "fence marker", "--drop", "```", "--drop", "Bot block")),
                                  ("a fence line led by a no-break space", nbsp_led, ("--drop", "how a fence starts", "--drop", "Bot block"))):
            steps += (("%s above a long note, the file carrying it %s" % (label, place),
                       "%s\n\n%s\n\n%s" % (pre, BOT_PARAGRAPH, long_note), "%s%s\n\nNEW1 here.\n" % (heading, long_note), flags,
                       again, long_note),)
    for label, live, first, flags, second, *own_note in steps:
        note = own_note[0] if own_note else NOTE
        fx = Fixture(live=live)
        rc, out, status = fx.run(fx.file(first), "--new-phrase", "NEW1", *flags)
        check("%s: the first write lands" % label, status == "WRITTEN" and rc == 0 and note in fx.live(), out)
        edits = len(fx.edits())
        got = fx.run(fx.file(second, "two.md"), "--new-phrase", "NEW2")
        refused("%s: a second write leaving the note out" % label, fx, "FOREIGN-TEXT", got, edits_before=edits)
        check("%s: the second write prints the note" % label, note in got[1], got[1])
        check("%s: the note is still in the live body" % label, note in fx.live(), fx.live())

    fx = Fixture(live="")
    log = "```\nlog\n\nmore log\n```"
    check("a fenced block with a blank line, written: the first write lands",
          fx.run(fx.file("Keep.\n\n%s\n\nOLD1 x.\n" % log), "--new-phrase", "OLD1")[2] == "WRITTEN")
    check("a fenced block with a blank line, carried through a second write: written",
          fx.run(fx.file("Keep.\n\n%s\n\nOLD1 x.\n\nNEW2 y.\n" % log, "two.md"), "--new-phrase", "NEW2")[2] == "WRITTEN")
    rc, out, status = fx.run(fx.file("Keep.\n\nNEW3 z.\n", "three.md"), "--new-phrase", "NEW3", "--removed-phrase", "OLD1")
    check("a fenced block with a blank line that the script wrote may be rewritten away without --drop", status == "WRITTEN" and rc == 0, out)


def test_records_from_before_pieces():
    for label, version, status_wanted in (("an earlier record", {}, "FOREIGN-TEXT"), ("a record of this version", {"v": 2}, "WRITTEN")):
        fx = Fixture(live="Keep.\n\nOLD1 the script wrote this.")
        with open(os.path.join(fx.state, "owner__repo__1.json"), "w", encoding="utf-8") as f:
            json.dump(dict(version, repo=REPO, request=1, written=fx.live(), own=["OLD1 the script wrote this."], at=0), f)
        got = fx.run(fx.file("Keep.\n\nNEW2 here.\n"), "--new-phrase", "NEW2")
        check("%s holding a block as the script's own: %s" % (label, status_wanted), got[2] == status_wanted, got[1])
        check("%s holding a block as the script's own: the refusal says the record predates this version only for an earlier one" % label,
              ("the record predates this version" in got[1]) == (version == {}), got[1])
        if status_wanted == "FOREIGN-TEXT":
            rc, out, status = fx.run(fx.file("Keep.\n\nNEW2 here.\n", "two.md"), "--new-phrase", "NEW2", "--drop", "OLD1")
            check("%s: the text it lists named by a --drop: written" % label, status == "WRITTEN" and rc == 0, out)
    fx = Fixture(live="Keep.\n\nTheir text.")
    with open(os.path.join(fx.state, "owner__repo__1.json"), "w", encoding="utf-8") as f:
        json.dump(dict(repo=REPO, request=1, written=fx.live(), own=[], at=0), f)
    got = fx.run(fx.file("Keep.\n\nNEW2 here.\n"), "--new-phrase", "NEW2")
    check("an earlier record holding no block: refused, and the refusal does not blame the record",
          got[2] == "FOREIGN-TEXT" and "predates" not in got[1], got[1])


def test_refusal_counts_what_it_prints():
    log = "```\nfirst entry\n\nmore log\n\nlast log\n```"
    fx = Fixture(live=log)
    got = fx.run(fx.file("NEW1 only.\n"), "--new-phrase", "NEW1")
    check("one block printed: counted as 1 block", "FOREIGN-TEXT 1 block of the live body would be erased" in got[1], got[1])
    check("one block printed: no hint about pieces or fence lines", "(" not in got[1].splitlines()[-1], got[1])

    got = fx.run(fx.file("NEW1 only.\n"), "--new-phrase", "NEW1", "--drop", "last log")
    check("two pieces printed: counted as 2 pieces, not blocks", "FOREIGN-TEXT 2 pieces of the live body would be erased" in got[1]
          and "block(s)" not in got[1], got[1])
    check("a piece that opens with a fence line: the refusal says a fence line names every piece holding one",
          "a --drop of a fence line names every dropped piece holding one" in got[1], got[1])
    rc, out, status = fx.run(fx.file("NEW1 only.\n"), "--new-phrase", "NEW1", "--drop", "last log", "--drop", "first entry", "--drop", "more log")
    check("the advice followed, each piece named by a line other than the fence line: written", status == "WRITTEN" and rc == 0, out)

    fx = Fixture(live="Their text.\n\n```\nfenced\n\nbot log\n```")
    got = fx.run(fx.file("Mine.\n\nNEW1 here.\n"), "--new-phrase", "NEW1", "--drop", "bot log")
    check("a block and a piece printed: both counted", "FOREIGN-TEXT 1 block and 1 piece of the live body would be erased" in got[1], got[1])

    pre = JOINED_BY_THE_FENCE_READING[0][1]
    fx = Fixture(live=pre + "\n\n%s\n\n%s" % (BOT_PARAGRAPH, NOTE))
    got = fx.run(fx.file(pre + "\n\nNEW1 here.\n"), "--new-phrase", "NEW1", "--drop", "Bot block")
    check("a piece that opens with no fence line: counted as 1 piece, no hint about fence lines",
          "FOREIGN-TEXT 1 piece of the live body would be erased" in got[1] and "fence line" not in got[1], got[1])

    fx = Fixture(live="Intro.\n\n```\nlog\n\nbot one\n```")
    rc, out, status = fx.run(fx.file("Intro.\n\nNEW1 here.\n"), "--new-phrase", "NEW1", "--drop", "```")
    check("a --drop of a fence line names both pieces of a fenced block that holds a blank line",
          status == "WRITTEN" and rc == 0 and "bot one" not in fx.live(), out)


# --- two writes over bodies the fence reading may misjudge ----------------------

# Lines a body is built from: fence lines the forge reads otherwise than the script does, containers
# and HTML around them, and plain text.
LINE_POOL = ("```", "```sh", "~~~", "  ```", "   ```", "    ```", "\t```", "- ```", "1. ```sh", "> ```", "``` x",
             "```\u00a0", "\u00a0```", "````", "<pre>", "</pre>", "<!--", "-->", "- item", "1. step", "   inner",
             "    indented", "> quote", "Plain text.", "```x``` inline")
SNIPPETS = tuple(pre for _, pre in JOINED_BY_THE_FENCE_READING) + ("1. ```sh\n   make test\n   ```\n2. Then push.",)


def oracle_lines(text):
    return [line.rstrip() for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n")]


def oracle_pieces(text):
    """The text cut at every blank line and nowhere else, written apart from the script's own cut."""
    out, current = [], []
    for line in oracle_lines(text) + [""]:
        if line.strip():
            current.append(line)
        elif current:
            out.append("\n".join(current))
            current = []
    return out


def oracle_unaccounted(live, file_text, drops, ledger):
    """Pieces of the live body that a write over it erased with nothing to account for them: the file
    does not hold their lines, no --drop names them, and the script's own earlier writes did not put
    them there. The ledger counts what the script wrote, by piece, from the stored bodies alone."""
    file_lines = oracle_lines(file_text)
    left = collections.Counter(ledger)
    out = []
    for piece in oracle_pieces(live):
        lines = piece.split("\n")
        carried = any(file_lines[i:i + len(lines)] == lines for i in range(len(file_lines) - len(lines) + 1))
        if carried or any(d in piece for d in drops):
            continue
        if left[piece] > 0:
            left[piece] -= 1
        else:
            out.append(piece)
    return out


def oracle_ledger(ledger, before, stored):
    """What the script has written and the stored body still holds: the pieces the write added, and
    those it had written that stood in the body before. A new piece that holds, as whole lines, a
    piece of the body before that the script had not written is not the script's: it carried that
    piece over."""
    was, now = collections.Counter(oracle_pieces(before)), collections.Counter(oracle_pieces(stored))
    theirs = [p for p in was if ledger[p] < was[p]]

    def holds(p, q):
        inner, outer = q.split("\n"), p.split("\n")
        return any(outer[i:i + len(inner)] == inner for i in range(len(outer) - len(inner) + 1))

    return collections.Counter({p: min(n, max(0, n - was[p]) + min(ledger[p], was[p])) for p, n in now.items()
                                if not any(q != p and holds(p, q) for q in theirs)})


def random_body(rng, serial):
    """Pieces of one to four lines, a token line in each, apart by one blank line or glued by none."""
    parts = []
    for _ in range(rng.randint(1, 4)):
        if rng.random() < 0.3:
            lines = rng.choice(SNIPPETS).split("\n")
        else:
            lines = [rng.choice(LINE_POOL) for _ in range(rng.randint(0, 3))]
        lines.insert(rng.randint(0, len(lines)), "tk%04d" % serial[0])
        serial[0] += 1
        parts.append("\n".join(lines))
    return rng.choice(("\n\n", "\n\n", "\n\n", "\n")).join(parts)


def random_write(rng, live, serial, tag):
    """A file built from the live body's pieces (some kept, one reworded now and then) with a new
    paragraph, and the --drop phrases naming some of the pieces left out."""
    kept, drops = [], []
    for piece in oracle_pieces(live):
        token = next((line for line in piece.split("\n") if line.startswith("tk") or line.endswith(" here.")), piece.split("\n")[0])
        if rng.random() < 0.55:
            kept.append(piece if rng.random() < 0.85 else piece.replace(token, token + " reworded"))
        elif rng.random() < 0.6:
            drops.append(token)
    if rng.random() < 0.1:
        drops.append("tk9999")
    kept.append("%s here." % tag)
    return rng.choice(("\n\n", "\n\n", "\n")).join(kept) + "\n", drops


class InProcess:
    """The script run in this process against the stand-in's own code, one scratch forge per sequence."""

    def __init__(self):
        load = lambda name, path: importlib.util.spec_from_file_location(name, path)  # noqa: E731
        spec = load("write_pr_body_under_test", SCRIPT)
        self.script = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.script)
        spec = load("fake_gh_under_test", FORGE)
        self.forge = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.forge)
        self.script.run_gh = self.gh

    def gh(self, argv, timeout, what):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = self.forge.main(argv)
        if code != 0:
            raise self.script.Stop(what[0], "gh refused %s: %s" % (what[1], err.getvalue().strip()))
        return out.getvalue()

    def sequence(self, rng, serial, steps=2):
        """Each write's status and, where it was written, the pieces it erased with nothing to account for them."""
        root = tempfile.mkdtemp(prefix="write-pr-body-seq-")
        CREATED.append(root)
        forge, state = os.path.join(root, "forge"), os.path.join(root, "state")
        os.makedirs(forge)
        live = random_body(rng, serial) if rng.random() < 0.85 else ""
        with open(os.path.join(forge, "model.json"), "w", encoding="utf-8") as f:
            json.dump({"requests": {"%s#1" % REPO: {"body": live}}, "faults": {}}, f)
        saved = {k: os.environ.get(k) for k in ("FAKE_GH_DIR", "PR_BODY_WRITE_STATE")}
        os.environ.update(FAKE_GH_DIR=forge, PR_BODY_WRITE_STATE=state)
        ledger, seen = collections.Counter(), []
        try:
            for step in range(steps):
                if step and rng.random() < 0.4:
                    live = self.stored(forge) + "\n\n" + random_body(rng, serial)
                    self.store(forge, live)
                live = self.stored(forge)
                tag = "NEW%d" % (step + 1)
                text, drops = random_write(rng, live, serial, tag)
                path = os.path.join(root, "body%d.md" % step)
                with open(path, "w", encoding="utf-8", newline="") as f:
                    f.write(text)
                argv = ["--repo", REPO, "--request", "1", "--file", path, "--new-phrase", tag]
                for d in drops:
                    argv += ["--drop", d]
                try:
                    with contextlib.redirect_stdout(io.StringIO()):
                        status = self.script.run(self.script.parse_args(argv))[0]
                except self.script.Stop as stop:
                    status = stop.status
                seen.append((status, live, text, drops))
                if status == "WRITTEN":
                    lost = oracle_unaccounted(live, text, drops, ledger)
                    if lost:
                        return seen, (step, lost)
                    ledger = oracle_ledger(ledger, live, self.stored(forge))
        finally:
            for k, v in saved.items():
                os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
        return seen, None

    @staticmethod
    def stored(forge):
        with open(os.path.join(forge, "model.json"), encoding="utf-8") as f:
            return json.load(f)["requests"]["%s#1" % REPO]["body"]

    @staticmethod
    def store(forge, body):
        path = os.path.join(forge, "model.json")
        with open(path, encoding="utf-8") as f:
            model = json.load(f)
        model["requests"]["%s#1" % REPO]["body"] = body
        with open(path, "w", encoding="utf-8") as f:
            json.dump(model, f)


SEQUENCES = int(os.environ.get("WRITE_PR_BODY_SEQUENCES", "600"))
SEED = int(os.environ.get("WRITE_PR_BODY_SEED", "1208"))


def test_two_writes_erase_nothing_unaccounted():
    runner, rng, serial = InProcess(), random.Random(SEED), [0]
    written = refused = 0
    broken = []
    for n in range(SEQUENCES):
        try:
            seen, lost = runner.sequence(rng, serial)
        except Exception as e:  # a crash is a finding like any other
            broken.append("sequence %d raised %r" % (n, e))
            continue
        written += sum(1 for s in seen if s[0] == "WRITTEN")
        refused += sum(1 for s in seen if s[0] == "FOREIGN-TEXT")
        if lost:
            step, pieces = lost
            status, live, text, drops = seen[step]
            broken.append("sequence %d, write %d: erased %r\n  live %r\n  file %r\n  drops %r" % (n, step + 1, pieces, live, text, drops))
    check("two writes over %d random bodies: no piece goes that is neither carried, named nor the script's own" % SEQUENCES,
          not broken, "%d sequences broke; the first:\n%s" % (len(broken), broken[0] if broken else ""))
    check("the random bodies reach both written and refused writes", written > SEQUENCES // 4 and refused > SEQUENCES // 8,
          "%d written, %d refused in %d sequences" % (written, refused, SEQUENCES))


def test_attachment_names():
    for label, name, reference, value in (
            ("a # in the attached file's name", "a#b.png", "./a#b.png", "./a#b.png"),
            ("a # in the name and alt text after it", "a#b.png", "./a#b.png", "./a#b.png#Shot"),
            ("a # in the alt text", "a.png", "./a.png", "./a.png#Shot #2"),
            ("a reference in angle brackets", "a.png", "<./a.png>", "./a.png"),
            ("a backslash-escaped reference", "a_b.png", "./a\\_b.png", "./a_b.png")):
        fx = Fixture(live="", faults={"upload_images": True})
        open(os.path.join(fx.root, name), "wb").write(b"png")
        rc, out, status = fx.run(fx.file("![x](%s)\n\nNEW1 x.\n" % reference), "--new-phrase", "NEW1", "--attach", value)
        check("%s: written" % label, status == "WRITTEN" and rc == 0 and "user-attachments" in fx.live(), out)


def test_unlanded_write():
    theirs = "![After](https://github.com/user-attachments/assets/colleague-111)"
    for label, faults, status, flags in (
            ("a write the client refused", {"fail_write": True}, "WRITE-FAILED", ("--new-phrase", "NEW1")),
            ("a write reported done and not stored", {"drop_write": True}, "READBACK-DIFFERS", ("--new-phrase", "NEW1")),
            ("a refused write claimed by a removed phrase alone", {"fail_write": True}, "WRITE-FAILED",
             ("--removed-phrase", "OLD0"))):
        fx = Fixture(live="Intro.\n\nOLD0 goes.", faults=dict(faults, late_text={"read": 3, "append": "\n\n" + theirs}))
        open(os.path.join(fx.root, "after.png"), "wb").write(b"png")
        body = "Intro.\n\n![After](./after.png)\n\nNEW1 a.\n"
        got = fx.run(fx.file(body), "--attach", "./after.png", "--drop", "OLD0", *flags)
        check("%s, a colleague's image landing meanwhile: stops %s" % (label, status), got[2] == status, got[1])
        fx.save(dict(fx.load(), faults={}))
        got = fx.run(fx.file("Intro.\n\nNEW2 b.\n", "two.md"), "--new-phrase", "NEW2", "--drop", "OLD0")
        refused("%s: the colleague's image is not taken as the script's own" % label, fx, "FOREIGN-TEXT", got, edits_before=1)


def test_absolute_attachment_after_a_failed_readback():
    fx = Fixture(live="", faults={"upload_images": True, "alter_body": True})
    png = os.path.join(fx.root, "a.png")
    open(png, "wb").write(b"png")
    got = fx.run(fx.file("![x](%s)\n\nstored-as-sent.\n\nNEW1 a.\n" % png), "--new-phrase", "NEW1", "--attach", png)
    check("an upload attached by an absolute path, a failed read-back: stops READBACK-DIFFERS", got[2] == "READBACK-DIFFERS", got[1])
    fx.save(dict(fx.load(), faults={}))
    got = fx.run(fx.file("stored-altered.\n\nNEW2 b.\n", "two.md"), "--new-phrase", "NEW2")
    check("after it, the upload attached by an absolute path is still the script's own", got[2] == "WRITTEN", got[1])


def test_places_are_not_shared():
    one, two, three = ("Line %s of a live block, long enough to be carried by containment." % n for n in ("one", "two", "three"))
    inner, outer = one, one + "\n" + two
    fx = Fixture(live=inner + "\n\n" + outer)
    got = fx.run(fx.file("Folded:\n" + outer + "\n\nNEW1 x.\n"), "--new-phrase", "NEW1")
    refused("one place in the file for a long block and the longer one holding it", fx, "FOREIGN-TEXT", got)
    check("one place for two blocks: the block left without a place is printed", got[1].count(one) == 1, got[1])
    fx = Fixture(live=inner + "\n\n" + outer)
    rc, out, status = fx.run(fx.file("Folded:\n" + outer + "\n" + inner + "\n\nNEW1 x.\n"), "--new-phrase", "NEW1")
    check("a shorter block leaves the longer one its place: written", status == "WRITTEN" and rc == 0, out)
    fx = Fixture(live=two + "\n" + three + "\n\n" + one + "\n" + two)
    got = fx.run(fx.file("Folded:\n" + "\n".join((one, two, three)) + "\n\nNEW1 x.\n"), "--new-phrase", "NEW1")
    refused("two long live blocks whose only places share a line", fx, "FOREIGN-TEXT", got)


def test_owned_copy_live_twice():
    fx = Fixture(live="")
    check("a short owned block: the first write lands", fx.run(fx.file("Keep.\n\nOLD1 done.\n"), "--new-phrase", "OLD1")[2] == "WRITTEN")
    fx.set_live(fx.live().strip() + "\n\nOLD1 done.")
    rc, out, status = fx.run(fx.file("Keep.\n\nOLD1 done.\n\nNEW2 added.\n", "two.md"), "--new-phrase", "NEW2")
    check("a short block the script wrote, live twice and carried once by the file: written", status == "WRITTEN" and rc == 0, out)


def test_unrewritten_reference():
    review = "\n\n![Image](https://github.com/user-attachments/assets/REVIEWER)"
    for label, body, upload in (("nothing rewritten", "Intro.\n\n![Image](./a.png)\n\nNEW1 a.\n", False),
                                ("one of two rewritten", "Intro.\n\n![Image](./a.png)\n\n![Image](./b.png)\n\nNEW1 a.\n", True)):
        fx = Fixture(live="")
        open(os.path.join(fx.root, "a.png"), "wb").write(b"png")
        fx.save(dict(fx.load(), faults={"upload_images": upload, "late_text": {"read": 3, "append": review}}))
        got = fx.run(fx.file(body), "--new-phrase", "NEW1", "--attach", "./a.png#Image")
        check("%s, a reviewer's image landing meanwhile: stops READBACK-DIFFERS" % label, got[2] == "READBACK-DIFFERS", got[1])
        fx.save(dict(fx.load(), faults={}))
        got = fx.run(fx.file(body + "\nNEW2 b.\n", "two.md"), "--new-phrase", "NEW2")
        refused("%s: the reviewer's image is not taken for the script's reference" % label, fx, "FOREIGN-TEXT", got, edits_before=1)


def test_other_host():
    fx = Fixture(live="")
    fx.extra["GH_HOST"] = "forge.example.invalid"
    got = fx.run(fx.file("NEW1 here.\n"), "--new-phrase", "NEW1")
    refused("GH_HOST naming another host", fx, "UNSUPPORTED-FORGE", got)
    check("GH_HOST naming another host: the client is never called", fx.calls() == [])
    for label, value in (("GH_HOST naming github.com", "GitHub.com"), ("an empty GH_HOST", "")):
        fx = Fixture(live="")
        fx.extra["GH_HOST"] = value
        rc, out, status = fx.run(fx.file("NEW1 here.\n"), "--new-phrase", "NEW1")
        check("%s: written" % label, status == "WRITTEN" and rc == 0, out)


def test_swapped_upload():
    up = "https://github.com/user-attachments/assets/"
    for kind, image in (("an upload", "![theirs](%sCOLLEAGUE)"), ("an img tag's upload", '<img src="%sCOLLEAGUE" alt="theirs">')):
        body = "Intro.\n\n" + image % up
        fx = Fixture(live=body, faults={"late_swap": {"read": 3, "find": "COLLEAGUE", "put": "SWAPPED"}})
        got = fx.run(fx.file(body + "\n\nNEW1 a.\n"), "--new-phrase", "NEW1")
        check("%s swapped between the write and its read-back: stops READBACK-DIFFERS" % kind, got[2] == "READBACK-DIFFERS", got[1])
        check("%s swapped: both addresses are printed" % kind, "COLLEAGUE" in got[1] and "SWAPPED" in got[1], got[1])
        fx.save(dict(fx.load(), faults={}))
        got = fx.run(fx.file("Intro.\n\nNEW2 b.\n", "two.md"), "--new-phrase", "NEW2")
        refused("%s swapped is not taken as the script's own" % kind, fx, "FOREIGN-TEXT", got, edits_before=1)

    fx = Fixture(live="Intro.", faults={"late_swap": {"read": 3, "find": "./x.png", "put": up + "THEIRS"}})
    got = fx.run(fx.file("Intro.\n\n![x](./x.png)\n\nNEW1 a.\n"), "--new-phrase", "NEW1")
    check("a reference nothing attaches, an upload by the read-back: stops READBACK-DIFFERS", got[2] == "READBACK-DIFFERS", got[1])
    fx.save(dict(fx.load(), faults={}))
    got = fx.run(fx.file("Intro.\n\nNEW2 b.\n", "two.md"), "--new-phrase", "NEW2")
    refused("an upload standing where nothing was attached is not taken as the script's own", fx, "FOREIGN-TEXT", got, edits_before=1)

    fx = Fixture(live="Intro.", faults={"upload_images": True,
                                        "late_swap": {"read": 3, "find": "./x.png", "put": up + "THEIRS"}})
    open(os.path.join(fx.root, "a.png"), "wb").write(b"png")
    got = fx.run(fx.file("Intro.\n\n![a](./a.png) ![x](./x.png)\n\nNEW1 a.\n"), "--new-phrase", "NEW1", "--attach", "./a.png")
    check("an unattached reference beside an attached one: stops READBACK-DIFFERS", got[2] == "READBACK-DIFFERS", got[1])
    fx.save(dict(fx.load(), faults={}))
    got = fx.run(fx.file("Intro.\n\nNEW2 b.\n", "two.md"), "--new-phrase", "NEW2")
    refused("an unattached reference beside an attached one is not taken as the script's own", fx, "FOREIGN-TEXT", got, edits_before=1)


def test_stale_images():
    up = "https://github.com/user-attachments/assets/"
    for kind, image in (("a Markdown image", "![a](./a.png)"), ("an img tag", '<img src="./a.png" alt="a">')):
        fx = Fixture(live="", faults={"upload_images": True})
        open(os.path.join(fx.root, "a.png"), "wb").write(b"png")
        path = fx.file("Intro.\n\n%s\n\nNEW1 a.\n" % image)
        check("%s uploaded: the first write lands" % kind, fx.run(path, "--new-phrase", "NEW1", "--attach", "./a.png#a")[2] == "WRITTEN")
        got = fx.run(path, "--new-phrase", "NEW2", "--attach", "./a.png#a")
        refused("an unchanged file with %s the write uploaded" % kind, fx, "STALE-FILE", got, edits_before=1)

    for kind, image in (
            ("badge", "![c](https://img.example.invalid/c-%s.svg)"), ("html badge", '<img src="https://img.example.invalid/c-%s.svg" alt="c">'),
            ("raw host", "![c](https://raw.githubusercontent.com/o/r/main/c-%s.svg)"), ("root-relative", "![c](/c-%s.png)"),
            ("title", '![c](' + up + '1 "t-%s")'),
            ("dot-segment upload", "![c](https://github.com/user-attachments/../c-%s.png)")):
        fx = Fixture(live="")
        check("a %s change: the first write lands" % kind, fx.run(fx.file("Intro.\n\n%s\n" % image % "91"), "--new-phrase", "Intro")[2] == "WRITTEN")
        rc, out, status = fx.run(fx.file("Intro.\n\n%s\n" % image % "92", "two.md"), "--new-phrase", "-92")
        check("a change to a %s alone is not called stale: written" % kind, status == "WRITTEN" and rc == 0, out)


def test_callers_colour_and_host():
    for label, name in (("a forced colour", "CLICOLOR_FORCE"), ("a forced terminal", "GH_FORCE_TTY")):
        fx = Fixture(live="")
        fx.extra[name] = "1"
        rc, out, status = fx.run(fx.file("NEW1 here.\n"), "--new-phrase", "NEW1")
        check("%s in the environment: written" % label, status == "WRITTEN" and rc == 0, out)
    fx = Fixture(live="", faults={"other_default_host": True})
    rc, out, status = fx.run(fx.file("NEW1 here.\n"), "--new-phrase", "NEW1")
    check("a client configured for another host only: written", status == "WRITTEN" and rc == 0, out)


def test_record_request_must_be_a_number():
    fx = Fixture(live="")
    check("a boolean request: the first write lands", fx.run(fx.file("Mine.\n\nNEW1 a.\n"), "--new-phrase", "NEW1")[2] == "WRITTEN")
    record = os.path.join(fx.state, fx.state_files()[0])
    with open(record, encoding="utf-8") as f:
        data = json.load(f)
    data["request"] = True
    with open(record, "w", encoding="utf-8") as f:
        json.dump(data, f)
    got = fx.run(fx.file("NEW2 only.\n", "two.md"), "--new-phrase", "NEW2")
    refused("a record whose request is not a number is not trusted", fx, "FOREIGN-TEXT", got, edits_before=1)


def test_corrupt_record():
    fx = Fixture(live="")
    with open(os.path.join(fx.state, "owner__repo__1.json"), "w") as f:
        f.write("{not json")
    rc, out, status = fx.run(fx.file("Intro.\n\nNEW1 here.\n"), "--new-phrase", "NEW1")
    check("an unreadable record is read as no record, and says so", status == "WRITTEN" and "unreadable" in out, out)


def test_closed_stdout():
    if os.name != "posix":
        check("cannot be staged off POSIX: there is no shell to close stdout with", True)
        return
    fx = Fixture(live="")
    argv = [sys.executable, SCRIPT, "--repo", REPO, "--request", str(fx.request),
            "--file", fx.file("NEW1 here.\n"), "--new-phrase", "NEW1"]
    proc = subprocess.run(["sh", "-c", 'exec "$@" >&-', "sh"] + argv, stderr=subprocess.PIPE, env=fx.env,
                          cwd=fx.root, timeout=120)
    err = proc.stderr.decode("utf-8", "replace")
    check("a closed stdout: the body is written and the exit says so, without a traceback",
          proc.returncode == 0 and fx.live().strip() == "NEW1 here." and "Traceback" not in err,
          "%s %s" % (proc.returncode, err))


def vocabulary():
    proc = subprocess.run([sys.executable, SCRIPT, "--print-status-vocab"], capture_output=True)
    printed = proc.stdout.decode().split()
    check("the status vocabulary matches the expected list", printed == EXPECTED_VOCAB, "\n".join(printed))


def coverage():
    missing = [s for s in EXPECTED_VOCAB if s not in SEEN]
    check("every status in the vocabulary was produced by a fixture", not missing, ", ".join(missing))


TESTS = [
    ("first_write", test_first_write), ("unrecorded_uploads", test_unrecorded_uploads_stay_theirs),
    ("attachment_spellings", test_attachment_spellings), ("write_that_landed_and_failed", test_write_that_landed_and_failed),
    ("uploads_after_a_failed_readback", test_uploads_after_a_failed_readback),
    ("owned_leaves_files_text", test_owned_block_leaves_the_files_text_alone), ("record_request_number", test_record_request_must_be_a_number),
    ("long_duplicates", test_long_duplicates), ("other_host", test_other_host), ("callers_colour_and_host", test_callers_colour_and_host),
    ("swapped_upload", test_swapped_upload), ("stale_images", test_stale_images),
    ("unrewritten_reference", test_unrewritten_reference), ("owned_copy_twice", test_owned_copy_live_twice),
    ("places_not_shared", test_places_are_not_shared), ("fence_lines", test_fence_lines),
    ("pieces_of_a_joined_block", test_pieces_of_a_joined_block),
    ("second_write_after_a_joined_block", test_second_write_after_a_joined_block),
    ("records_from_before_pieces", test_records_from_before_pieces),
    ("refusal_counts_what_it_prints", test_refusal_counts_what_it_prints),
    ("two_writes_erase_nothing_unaccounted", test_two_writes_erase_nothing_unaccounted),
    ("absolute_attachment", test_absolute_attachment_after_a_failed_readback),
    ("unlanded_write", test_unlanded_write),
    ("attachment_names", test_attachment_names),
    ("attachment_must_open", test_attachment_must_open), ("client_and_record_failures", test_client_and_record_failures),
    ("bot_section", test_bot_section),
    ("own_text_may_go", test_own_text_may_go), ("own_text_through_two_writes", test_own_text_through_two_writes), ("stale_file", test_stale_file),
    ("phrase_must_discriminate", test_phrase_must_discriminate), ("readback", test_readback),
    ("removed_phrase_survives_the_comparison", test_removed_phrase_survives_the_comparison),
    ("drop_names_nothing", test_drop_names_nothing), ("dry_run", test_dry_run),
    ("refusals_before_the_forge", test_refusals_before_the_forge), ("forge_failures", test_forge_failures),
    ("records_are_per_request", test_records_are_per_request),
    ("what_counts_as_carried", test_what_counts_as_carried), ("corrupt_record", test_corrupt_record),
    ("carried_text_stays_protected", test_carried_text_stays_protected),
    ("duplicates_and_uploads", test_duplicates_and_uploads), ("image_addresses", test_image_addresses),
    ("counted_own_blocks", test_counted_own_blocks), ("mixed_image_blocks", test_mixed_image_blocks),
    ("drops_are_reported", test_drops_are_reported), ("live_body_moves", test_live_body_moves),
    ("images_of_other_hosts_are_text", test_images_of_other_hosts_are_text), ("edges", test_edges),
    ("closed_stdout", test_closed_stdout),
]


def main(argv):
    wanted = argv or None
    try:
        for name, fn in TESTS:
            if wanted is None or name in wanted:
                fn()
        if wanted is None or "vocabulary" in wanted:
            vocabulary()
        if wanted is None:
            coverage()
    finally:
        for root in CREATED:
            shutil.rmtree(root, ignore_errors=True)
    print("%d failed" % len(FAILURES) if FAILURES else "all passed")
    return 1 if FAILURES else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
