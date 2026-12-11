#!/usr/bin/env python3
"""Fixture suite for branch-state.py: real git repositories, and fake_gh.py for the forge.

    python3 test_branch_state.py           # every test
    python3 test_branch_state.py NAME ...  # the named tests only

Prints one PASS or FAIL line per named assertion. $BRANCH_STATE_SCRIPT names the
copy of the script to test, which is how a mutation run tests a mutant without
touching the real file. Every repository is built under a hostile global git
configuration (forced colour, untracked files hidden, quoted paths, a branch sort
order, a signature log), because the script must read the same on any machine.
"""

import hashlib
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.environ.get("BRANCH_STATE_SCRIPT") or os.path.join(HERE, "branch-state.py")
FORGE = os.path.join(HERE, "fake_gh.py")
CREATED = []
HOSTILE = """[color]
	ui = always
[status]
	showUntrackedFiles = no
[core]
	quotePath = true
[log]
	showSignature = true
	decorate = full
[diff]
	renames = true
	noprefix = true
[branch]
	sort = -committerdate
[user]
	name = Fixture
	email = fixture@example.invalid
"""


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


class Run:
    def __init__(self, proc):
        self.rc = proc.returncode
        self.err = proc.stderr.decode("utf-8", "replace")
        text = proc.stdout.decode("utf-8", "replace")
        try:
            self.out = json.loads(text) if text.strip() else None
        except ValueError:
            self.out = text

    def branch(self, name):
        return next(b for b in self.out["branches"] if b["name"] == name)

    def names(self):
        return [b["name"] for b in self.out["branches"]]


class Repo:
    def __init__(self, base="main", requests=(), faults=None):
        self.root = tempfile.mkdtemp(prefix="branch-state-test-")
        CREATED.append(self.root)
        for d in ("bin", "forge", "home", "wt"):
            os.makedirs(os.path.join(self.root, d))
        write(os.path.join(self.root, "gitconfig"), HOSTILE)
        write(os.path.join(self.root, "bin", "gh"),
              "#!/bin/sh\nexec %s %s \"$@\"\n" % (shlex.quote(sys.executable), shlex.quote(FORGE)))
        os.chmod(os.path.join(self.root, "bin", "gh"), 0o755)
        self.model = {"requests": list(requests), "faults": faults or {}}
        self.save_model()
        self.dir = os.path.join(self.root, "repo")
        os.makedirs(self.dir)
        self.base = base
        self.git("init", "-q", "-b", base)
        self.commit({"a.txt": "a\n", "b.txt": "b\n"}, "base")

    def save_model(self):
        write(os.path.join(self.root, "forge", "model.json"), json.dumps(self.model))

    def env(self):
        keep = {k: v for k, v in os.environ.items() if k in ("PATH", "LANG", "LC_ALL", "TMPDIR")}
        keep.update(PATH=os.path.join(self.root, "bin") + os.pathsep + os.environ.get("PATH", ""),
                    HOME=os.path.join(self.root, "home"), FAKE_FORGE_DIR=os.path.join(self.root, "forge"),
                    GIT_CONFIG_GLOBAL=os.path.join(self.root, "gitconfig"), GIT_CONFIG_NOSYSTEM="1")
        return keep

    def git(self, *args, cwd=None):
        proc = subprocess.run(["git"] + list(args), cwd=cwd or self.dir, env=self.env(), capture_output=True, timeout=60)
        if proc.returncode != 0:
            raise RuntimeError("git %s: %s" % (" ".join(args), proc.stderr.decode("utf-8", "replace")))
        return proc.stdout.decode("utf-8", "replace").strip()

    def commit(self, files, message):
        for name, text in files.items():
            if text is None:
                self.git("rm", "-q", name)
            else:
                write(os.path.join(self.dir, name), text)
                self.git("add", name)
        self.git("commit", "-q", "-m", message)
        return self.git("rev-parse", "HEAD")

    def branch(self, name, *commits, start=None):
        """A branch off `start` (default the base) holding one commit per (files, message)."""
        self.git("checkout", "-q", "-b", name, start or self.base)
        tips = [self.commit(files, message) for files, message in commits]
        self.git("checkout", "-q", self.base)
        return tips

    def worktree(self, branch, name=None):
        path = os.path.join(self.root, "wt", name or branch.replace("/", "-"))
        self.git("worktree", "add", "-q", path, branch)
        return path

    def tip(self, ref):
        return self.git("rev-parse", ref)

    def run(self, *args, cwd=None):
        proc = subprocess.run([sys.executable, SCRIPT] + list(args), capture_output=True, env=self.env(),
                              cwd=cwd or self.dir, timeout=120)
        return Run(proc)

    def calls(self):
        try:
            with open(os.path.join(self.root, "forge", "calls.jsonl"), encoding="utf-8") as f:
                return [json.loads(line) for line in f if line.strip()]
        except OSError:
            return []

    def snapshot(self):
        """Everything the script must leave alone: the refs and every worktree's index bytes."""
        refs = self.git("for-each-ref", "--format=%(refname) %(objectname)")
        indexes = {}
        for line in self.git("worktree", "list", "--porcelain").splitlines():
            if line.startswith("worktree "):
                path = line[9:]
                gitdir = self.git("rev-parse", "--absolute-git-dir", cwd=path) if os.path.isdir(path) else None
                if gitdir and os.path.exists(os.path.join(gitdir, "index")):
                    with open(os.path.join(gitdir, "index"), "rb") as f:
                        indexes[path] = hashlib.sha256(f.read()).hexdigest()
        return refs, indexes


class Results:
    def __init__(self, name):
        self.name = name
        self.rows = []

    def check(self, label, ok, detail=""):
        self.rows.append((label, bool(ok), "" if ok else detail))

    def eq(self, label, got, want):
        self.check(label, got == want, "got %r, want %r" % (got, want))


TESTS = []


def test(fn):
    TESTS.append(fn)
    return fn


def one(path, text):
    return ({path: text}, "change " + path)


def request(head, number, state, oid, merged_into="main", base_ref="main"):
    return {"head": head, "number": number, "state": state, "headRefOid": oid, "baseRefName": base_ref,
            "url": "https://github.com/acme/tickets/pull/%d" % number, "mergeCommit": {"oid": merged_into} if state == "MERGED" else None}


# --- what a branch holds against the base -----------------------------------------------


@test
def a_branch_ahead_of_the_base_is_counted_and_listed(r):
    repo = Repo()
    first, second = repo.branch("feat", one("x.txt", "x\n"), one("y.txt", "y\n"))
    repo.commit({"c.txt": "c\n"}, "base moves on")
    run = repo.run()
    r.eq("exit status", run.rc, 0)
    r.eq("the base and its tip open the object", (list(run.out)[:2], run.out["base"], run.out["base_tip"]),
         (["base", "base_tip"], "main", repo.tip("main")))
    b = run.branch("feat")
    r.eq("the tip, ahead and behind", (b["tip"], b["ahead"], b["behind"]), (second, 2, 1))
    r.eq("the commits ahead, oldest first", [(c["sha"], c["subject"]) for c in b["commits"]],
         [(first, "change x.txt"), (second, "change y.txt")])
    r.eq("an unmerged branch is not a descendant of the base, and is no ancestor of it",
         (b["base_is_ancestor"], b["ancestor_of_base"]), (False, False))
    r.eq("nothing shows an unmerged branch landed", b["landed_evidence"], [])
    r.eq("the paths it touched and the paths that still differ on the base", (b["paths_touched"], b["paths_differing"]), (2, 2))


@test
def only_the_newest_commits_ahead_are_listed(r):
    repo = Repo()
    repo.branch("long", *[one("f%d.txt" % i, "%d\n" % i) for i in range(35)])
    b = repo.run().branch("long")
    r.eq("the count is whole", b["ahead"], 35)
    r.eq("thirty are listed, the omission is counted", (len(b["commits"]), b["commits_omitted"]), (30, 5))
    r.eq("the newest are the ones kept, oldest first", (b["commits"][0]["subject"], b["commits"][-1]["subject"]),
         ("change f5.txt", "change f34.txt"))


@test
def a_merged_branch_is_an_ancestor_of_the_base(r):
    repo = Repo()
    repo.branch("done", one("x.txt", "x\n"))
    repo.git("merge", "-q", "--ff-only", "done")
    repo.commit({"c.txt": "c\n"}, "the base moves past it")
    b = repo.run().branch("done")
    r.eq("nothing ahead, one behind", (b["ahead"], b["behind"]), (0, 1))
    r.eq("ancestry is the evidence", (b["ancestor_of_base"], b["landed_evidence"]), (True, ["ancestor-of-base"]))
    r.eq("a merged branch the base has moved past is not a descendant of the base", b["base_is_ancestor"], False)
    r.eq("an empty branch is not called patch-equivalent", b["patch_equivalent"], False)


@test
def a_branch_the_base_has_not_moved_past_can_be_fast_forwarded(r):
    repo = Repo()
    repo.branch("ahead", one("x.txt", "x\n"))
    b = repo.run().branch("ahead")
    r.eq("the base is an ancestor of it", b["base_is_ancestor"], True)
    r.eq("it is not an ancestor of the base", b["ancestor_of_base"], False)


@test
def a_squash_merged_branch_is_shown_landed_by_its_content(r):
    repo = Repo()
    repo.branch("squashed", one("x.txt", "x\n"), one("y.txt", "y\n"))
    repo.git("merge", "-q", "--squash", "squashed")
    repo.git("commit", "-q", "-m", "squash")
    b = repo.run().branch("squashed")
    r.eq("ancestry says unmerged", (b["ahead"], b["ancestor_of_base"]), (2, False))
    r.eq("the collapsed patch matches neither commit", b["patch_equivalent"], False)
    r.eq("every path it touched holds the same content on the base", (b["paths_touched"], b["paths_differing"]), (2, 0))
    r.eq("the content is the evidence", b["landed_evidence"], ["content-on-base"])


@test
def a_cherry_picked_branch_is_patch_equivalent(r):
    repo = Repo()
    tips = repo.branch("picked", one("x.txt", "x\n"))
    repo.commit({"c.txt": "c\n"}, "the base moves first, so the pick is a new commit")
    repo.git("cherry-pick", tips[0])
    repo.commit({"x.txt": "x, then more\n"}, "the base edits the same file")
    b = repo.run().branch("picked")
    r.eq("the patch is on the base though the ancestry is not", (b["ancestor_of_base"], b["patch_equivalent"]), (False, True))
    r.eq("a later edit leaves the path differing, so the patch is the only evidence", (b["paths_differing"], b["landed_evidence"]),
         (1, ["patch-equivalent"]))


@test
def a_diverged_branch_keeps_what_the_base_lacks_counted(r):
    repo = Repo()
    repo.branch("side", one("x.txt", "x\n"))
    repo.commit({"y.txt": "y\n"}, "base moves on")
    b = repo.run().branch("side")
    r.eq("ahead, behind, differing paths", (b["ahead"], b["behind"], b["paths_differing"]), (1, 1, 1))
    r.eq("the base does not descend from it", b["base_is_ancestor"], False)
    r.eq("a diverged branch shows no evidence", b["landed_evidence"], [])


@test
def a_branch_that_deletes_a_file_the_base_still_has_differs(r):
    repo = Repo()
    repo.branch("remove", ({"b.txt": None}, "drop b"))
    b = repo.run().branch("remove")
    r.eq("the deleted path still differs on the base", (b["paths_touched"], b["paths_differing"]), (1, 1))


@test
def a_branch_with_no_common_history_has_no_path_count(r):
    repo = Repo()
    repo.git("checkout", "-q", "--orphan", "island")
    repo.git("rm", "-rfq", ".")
    repo.commit({"z.txt": "z\n"}, "unrelated root")
    repo.git("checkout", "-q", "main")
    b = repo.run().branch("island")
    r.eq("no merge base means no path comparison, and it is said as null", (b["paths_touched"], b["paths_differing"]), (None, None))
    r.eq("an unrelated branch shows no evidence", b["landed_evidence"], [])


@test
def paths_with_spaces_and_non_ascii_names_are_counted_whole(r):
    repo = Repo()
    repo.branch("odd", ({"dir with space/ünï.txt": "u\n", "new\nline.txt": "n\n"}, "odd names"))
    b = repo.run().branch("odd")
    r.eq("both paths counted once each under a config that quotes them", (b["paths_touched"], b["paths_differing"]), (2, 2))
    r.eq("the subject is read whole", b["commits"][0]["subject"], "odd names")


@test
def trailers_on_the_commits_ahead_are_named(r):
    repo = Repo()
    repo.branch("signed", ({"x.txt": "x\n"}, "one\n\nCo-Authored-By: Someone <s@example.invalid>\nSigned-off-by: Me <m@example.invalid>"),
                one("y.txt", "y\n"))
    repo.branch("plain", one("p.txt", "p\n"))
    run = repo.run()
    r.eq("each trailer key once, sorted", run.branch("signed")["trailers"], ["Co-Authored-By", "Signed-off-by"])
    r.eq("a branch with none lists none", run.branch("plain")["trailers"], [])


@test
def a_rename_touches_both_its_paths(r):
    repo = Repo()
    repo.git("checkout", "-q", "-b", "moved")
    repo.git("mv", "a.txt", "renamed.txt")
    repo.git("commit", "-q", "-m", "rename a")
    repo.git("checkout", "-q", "main")
    b = repo.run().branch("moved")
    r.eq("the old path and the new one, though the config detects renames", (b["paths_touched"], b["paths_differing"]), (2, 2))


@test
def a_merge_commit_ahead_keeps_a_branch_from_being_called_patch_equivalent(r):
    repo = Repo()
    first, = repo.branch("feat", one("x.txt", "x\n"))
    repo.git("checkout", "-q", "-b", "side", "main")
    side = repo.commit({"s.txt": "s\n"}, "side work")
    repo.git("checkout", "-q", "feat")
    repo.git("merge", "-q", "--no-ff", "-m", "merge side", "side")
    repo.git("checkout", "-q", "main")
    repo.commit({"c.txt": "c\n"}, "the base moves first")
    repo.git("cherry-pick", first, side)
    repo.commit({"x.txt": "x later\n", "s.txt": "s later\n"}, "both files move on")
    b = repo.run().branch("feat")
    r.eq("git cherry skips the merge, so only the merge count refuses it", b["patch_equivalent"], False)


@test
def a_signed_commit_under_a_signature_log_config_is_read_whole(r):
    repo = Repo()
    key = os.path.join(repo.root, "key")
    subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", key], check=True, capture_output=True)
    with open(key + ".pub", encoding="utf-8") as f:
        public = " ".join(f.read().split()[:2])
    write(os.path.join(repo.root, "signers"), "fixture@example.invalid " + public + "\n")
    for name, value in (("gpg.format", "ssh"), ("user.signingkey", key + ".pub"),
                        ("gpg.ssh.allowedSignersFile", os.path.join(repo.root, "signers"))):
        repo.git("config", name, value)
    repo.git("checkout", "-q", "-b", "signed")
    write(os.path.join(repo.dir, "x.txt"), "x\n")
    repo.git("add", "x.txt")
    repo.git("commit", "-q", "-S", "-m", "signed work\n\nSigned-off-by: Me <m@example.invalid>")
    repo.git("checkout", "-q", "main")
    run = repo.run()
    r.eq("a signed commit is read under a signature log config", run.rc, 0)
    b = run.branch("signed")
    r.eq("the commit list holds the commit, not the signature line", [c["subject"] for c in b["commits"]], ["signed work"])
    r.eq("the trailers hold the trailer, not the signature line", b["trailers"], ["Signed-off-by"])


# --- worktrees and upstreams --------------------------------------------------------------


@test
def a_worktree_is_found_and_its_changes_counted(r):
    repo = Repo()
    repo.branch("clean", one("x.txt", "x\n"))
    repo.branch("edited", one("y.txt", "y\n"))
    repo.branch("stray", one("w.txt", "w\n"))
    repo.branch("bare", one("v.txt", "v\n"))
    clean, edited, stray = repo.worktree("clean"), repo.worktree("edited"), repo.worktree("stray")
    write(os.path.join(edited, "y.txt"), "changed\n")
    write(os.path.join(stray, "untracked.txt"), "u\n")
    run = repo.run()
    r.eq("a clean worktree", run.branch("clean")["worktree"], {"path": os.path.realpath(clean), "clean": True, "changes": 0})
    r.eq("a modified file is one change", run.branch("edited")["worktree"]["changes"], 1)
    r.eq("an untracked file counts though the config hides them", run.branch("stray")["worktree"],
         {"path": os.path.realpath(stray), "clean": False, "changes": 1})
    r.eq("a branch with no worktree says null", run.branch("bare")["worktree"], None)
    r.check("the base's own checkout is not a branch in the list", "main" not in run.names(), run.names())


@test
def a_worktree_whose_folder_is_gone_is_neither_clean_nor_dirty(r):
    repo = Repo()
    repo.branch("lost", one("x.txt", "x\n"))
    path = repo.worktree("lost")
    shutil.rmtree(path)
    w = repo.run().branch("lost")["worktree"]
    r.eq("the path is named and its state is unknown", (w["path"], w["clean"], w["changes"]),
         (os.path.join(os.path.realpath(repo.root), "wt", "lost"), None, None))


@test
def a_detached_worktree_belongs_to_no_branch(r):
    repo = Repo()
    repo.branch("here", one("x.txt", "x\n"))
    repo.git("worktree", "add", "-q", "--detach", os.path.join(repo.root, "wt", "loose"), repo.tip("here"))
    run = repo.run()
    r.eq("the branch at the same commit has no worktree", run.branch("here")["worktree"], None)


@test
def upstream_state_is_read_from_the_local_refs(r):
    repo = Repo()
    remote = os.path.join(repo.root, "remote.git")
    repo.git("init", "-q", "--bare", remote)
    repo.git("remote", "add", "origin", remote)
    repo.git("push", "-q", "origin", "main")
    for name in ("synced", "ahead", "behind", "gone", "local"):
        repo.branch(name, one("%s.txt" % name, "1\n"))
    for name in ("synced", "ahead", "behind", "gone"):
        repo.git("push", "-q", "-u", "origin", name)
    repo.git("checkout", "-q", "ahead")
    repo.commit({"more.txt": "m\n"}, "local only")
    repo.git("checkout", "-q", "behind")
    repo.git("reset", "-q", "--hard", "HEAD~1")
    repo.git("checkout", "-q", "main")
    repo.git("push", "-q", "origin", "--delete", "gone")
    repo.git("fetch", "-q", "--prune", "origin")
    run = repo.run()
    got = {b["name"]: b["upstream"] for b in run.out["branches"]}
    r.eq("a branch level with its upstream", got["synced"], {"name": "origin/synced", "state": "synced"})
    r.eq("a branch ahead of it", got["ahead"], {"name": "origin/ahead", "state": "ahead 1"})
    r.eq("a branch behind it", got["behind"], {"name": "origin/behind", "state": "behind 1"})
    r.eq("a branch whose upstream was deleted", got["gone"], {"name": "origin/gone", "state": "gone"})
    r.eq("a branch that tracks nothing", got["local"], None)


# --- which branches, which base -------------------------------------------------------------


@test
def named_branches_are_reported_in_the_order_given(r):
    repo = Repo()
    for name in ("b-one", "a-two", "c-three"):
        repo.branch(name, one(name + ".txt", "1\n"))
    r.eq("no names: every branch but the base, by name", repo.run().names(), ["a-two", "b-one", "c-three"])
    r.eq("names: those, in that order", repo.run("c-three", "a-two").names(), ["c-three", "a-two"])


@test
def the_base_defaults_to_the_remote_head_then_main_then_master(r):
    repo = Repo(base="trunk")
    repo.branch("feat", one("x.txt", "x\n"))
    r.eq("with no remote head and no main or master, the run refuses and says why", (repo.run().rc, repo.run().err[:12]), (2, "NO-SUCH-BASE"))
    repo.git("update-ref", "refs/remotes/origin/trunk", repo.tip("trunk"))
    repo.git("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/trunk")
    run = repo.run()
    r.eq("the remote's head names the base", (run.rc, run.out and run.out["base"]), (0, "trunk"))
    repo2 = Repo(base="master")
    repo2.branch("feat", one("x.txt", "x\n"))
    run = repo2.run()
    r.eq("master is the base where main is absent", (run.rc, run.out and run.out["base"]), (0, "master"))
    repo2.git("branch", "main", "master")
    run = repo2.run()
    r.eq("main wins over master", (run.rc, run.out and run.out["base"]), (0, "main"))
    run = repo2.run("--base", "master")
    r.eq("--base overrides both", (run.rc, run.out and run.out["base"]), (0, "master"))


@test
def a_run_that_cannot_be_read_is_refused_with_nothing_on_stdout(r):
    repo = Repo()
    repo.branch("feat", one("x.txt", "x\n"))
    for label, run, name in (("a missing branch", repo.run("nope"), "NO-SUCH-BRANCH"),
                             ("a missing base", repo.run("--base", "nope"), "NO-SUCH-BASE"),
                             ("a folder that is no repository", repo.run(cwd=repo.root), "NOT-A-REPO"),
                             ("the base named as a branch", repo.run("main"), "BASE-IS-THE-BRANCH"),
                             ("an unknown flag", repo.run("--frobnicate"), "BAD-ARGS")):
        r.check("%s: exit 2, %s, nothing on stdout" % (label, name), run.rc == 2 and run.err.startswith(name + " ") and run.out is None,
                (run.rc, run.err, run.out))
    r.eq("--repo reads a repository from elsewhere", repo.run("--repo", repo.dir, cwd=repo.root).names(), ["feat"])


@test
def a_run_changes_nothing_in_the_repository(r):
    repo = Repo()
    repo.branch("edited", one("y.txt", "y\n"))
    edited = repo.worktree("edited")
    write(os.path.join(edited, "y.txt"), "y\n")
    os.utime(os.path.join(edited, "y.txt"), (1, 1))
    before = repo.snapshot()
    run = repo.run()
    r.eq("the run read", run.rc, 0)
    r.eq("refs and every index are as they were; the index is not refreshed", repo.snapshot(), before)
    r.eq("no forge call without --request", repo.calls(), [])


# --- the forge's record --------------------------------------------------------------------


@test
def a_merged_request_whose_head_holds_the_tip_shows_a_squash_landed(r):
    repo = Repo()
    tips = repo.branch("feat", one("x.txt", "x\n"), one("y.txt", "y\n"))
    repo.commit({"x.txt": "x edited after\n", "y.txt": "y edited after\n"}, "squash then edits")
    repo.model["requests"] = [request("feat", 7, "MERGED", tips[-1])]
    repo.save_model()
    run = repo.run("--request")
    b = run.branch("feat")
    r.eq("exit status", run.rc, 0)
    r.eq("the request, its recorded head and whether the tip is in it",
         b["request"], {"read": True, "found": [{"number": 7, "state": "MERGED", "url": "https://github.com/acme/tickets/pull/7",
                                                  "base_ref": "main", "recorded_head": tips[-1], "recorded_head_local": True,
                                                  "tip_in_recorded_head": True}]})
    r.eq("ancestry and content both say unlanded, the request says landed", b["landed_evidence"], ["request-merged"])
    r.eq("the forge was asked for the branch, every state", repo.calls()[0]["argv"][:6],
         ["pr", "list", "--head", "feat", "--state", "all"])


@test
def a_recorded_head_that_is_not_local_proves_nothing(r):
    repo = Repo()
    repo.branch("feat", one("x.txt", "x\n"))
    repo.model["requests"] = [request("feat", 8, "MERGED", "0123456789abcdef0123456789abcdef01234567")]
    repo.save_model()
    b = repo.run("--request").branch("feat")
    row = b["request"]["found"][0]
    r.eq("the object is missing, so the containment is unknown, not false", (row["recorded_head_local"], row["tip_in_recorded_head"]), (False, None))
    r.eq("a missing recorded head leaves no evidence", b["landed_evidence"], [])


@test
def local_commits_the_merge_did_not_carry_are_not_landed(r):
    repo = Repo()
    tips = repo.branch("feat", one("x.txt", "x\n"), one("y.txt", "y\n"))
    repo.model["requests"] = [request("feat", 9, "MERGED", tips[0])]
    repo.save_model()
    b = repo.run("--request").branch("feat")
    r.eq("the tip is past the recorded head", b["request"]["found"][0]["tip_in_recorded_head"], False)
    r.eq("an uncarried tip leaves no evidence", b["landed_evidence"], [])


@test
def an_open_or_foreign_request_is_listed_and_proves_nothing(r):
    repo = Repo()
    tips = repo.branch("feat", one("x.txt", "x\n"))
    repo.model["requests"] = [request("feat", 10, "OPEN", tips[0]),
                              request("feat", 11, "MERGED", tips[0], base_ref="release")]
    repo.save_model()
    b = repo.run("--request").branch("feat")
    r.eq("both are listed, in the order the forge gave", [(f["number"], f["state"], f["base_ref"]) for f in b["request"]["found"]],
         [(10, "OPEN", "main"), (11, "MERGED", "release")])
    r.eq("a merge into another branch is not a landing on the base", b["landed_evidence"], [])


@test
def a_remote_tracking_base_is_matched_to_the_forge_by_its_branch_name(r):
    repo = Repo()
    remote = os.path.join(repo.root, "remote.git")
    repo.git("init", "-q", "--bare", remote)
    repo.git("remote", "add", "origin", remote)
    repo.git("push", "-q", "-u", "origin", "main")
    tips = repo.branch("feat", one("x.txt", "x\n"))
    repo.model["requests"] = [request("feat", 12, "MERGED", tips[0])]
    repo.save_model()
    b = repo.run("--base", "origin/main", "--request").branch("feat")
    r.eq("a request merged into main counts for origin/main", b["landed_evidence"], ["request-merged"])


@test
def a_branch_with_no_request_says_so(r):
    repo = Repo()
    repo.branch("lonely", one("x.txt", "x\n"))
    b = repo.run("--request").branch("lonely")
    r.eq("read, and nothing found", b["request"], {"read": True, "found": []})


@test
def a_forge_that_cannot_be_read_is_not_an_empty_answer(r):
    for label, faults in (("a failing gh", {"fail": True}), ("an answer that is not JSON", {"bad_json": True})):
        repo = Repo(faults=faults)
        repo.branch("feat", one("x.txt", "x\n"))
        run = repo.run("--request")
        r.check("%s: exit 1, GH-FAILED, nothing on stdout" % label, run.rc == 1 and run.err.startswith("GH-FAILED ") and run.out is None,
                (run.rc, run.err, run.out))


def main(argv):
    names = set(argv)
    unknown = names - {fn.__name__ for fn in TESTS}
    if unknown:
        print("unknown test: %s" % sorted(unknown)[0])
        return 2
    passed = failed = 0
    for fn in TESTS:
        if names and fn.__name__ not in names:
            continue
        results = Results(fn.__name__)
        try:
            fn(results)
        except Exception as e:  # a crashed test reads as one failed row, not as a lost suite
            results.check("the test ran to its end", False, "%s: %s" % (type(e).__name__, e))
        print(results.name)
        for label, ok, detail in results.rows:
            if ok:
                passed += 1
                print("  PASS %s" % label)
            else:
                failed += 1
                print("  FAIL %s" % label)
                if detail:
                    print("       %s" % str(detail)[:700])
    print("%d passed, %d failed" % (passed, failed))
    for root in CREATED:
        shutil.rmtree(root, ignore_errors=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.exit(main(sys.argv[1:]))
