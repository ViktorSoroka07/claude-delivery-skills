#!/usr/bin/env python3
"""Fixture suite for status-facts.py, run against fake_gh.py.

    python3 test_status_facts.py           # every test
    python3 test_status_facts.py NAME ...  # the named tests only

Prints one PASS or FAIL line per named assertion. $STATUS_FACTS_SCRIPT names the
copy of the script to test, which is how a mutation run tests a mutant without
touching the real file.
"""

import datetime
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.environ.get("STATUS_FACTS_SCRIPT") or os.path.join(HERE, "status-facts.py")
FORGE = os.path.join(HERE, "fake_gh.py")
CREATED = []


def T(day, hour=0, minute=0, second=0, zone=None):
    """A time on one fixed day-numbered calendar; `zone` writes the wall time with that whole-hour offset."""
    moment = datetime.datetime(2031, 3, day, hour, minute, second)
    if zone is None:
        return moment.strftime("%Y-%m-%dT%H:%M:%SZ")
    return moment.strftime("%Y-%m-%dT%H:%M:%S") + "%s%02d:00" % ("+" if zone >= 0 else "-", abs(zone))


ME = "author"
REPO = "acme/tickets"
FROM = T(10, 10)
TO = T(11, 10)
NOW = T(11, 12)
ACTS = ("pull_requests_opened", "pull_requests_merged", "pull_requests_closed_unmerged", "issues_opened",
        "issues_closed", "comments", "reviews")


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def pr(number, created, author=ME, closed=None, merged=None, comments=(), reviews=(), repo=REPO):
    return {"kind": "pr", "repo": repo, "number": number, "title": "PR %d" % number, "author": author,
            "created": created, "closed": closed or merged, "merged": merged,
            "comments": list(comments), "reviews": list(reviews)}


def issue(number, created, author=ME, closed=None, comments=(), repo=REPO):
    return {"kind": "issue", "repo": repo, "number": number, "title": "Issue %d" % number, "author": author,
            "created": created, "closed": closed, "merged": None, "comments": list(comments), "reviews": []}


def comment(at, user=ME, review=False):
    return {"user": user, "at": at, "review": review}


def review(at, user=ME, state="COMMENTED"):
    return {"user": user, "state": state, "at": at}


class Run:
    def __init__(self, proc, fx):
        self.rc = proc.returncode
        self.err = proc.stderr.decode("utf-8", "replace")
        self.fx = fx
        text = proc.stdout.decode("utf-8", "replace")
        try:
            self.out = json.loads(text) if text.strip() else None
        except ValueError:
            self.out = text

    def numbers(self, act):
        return [row["number"] for row in self.out[act]]


class Fixture:
    def __init__(self, *items, **model):
        self.root = tempfile.mkdtemp(prefix="status-facts-test-")
        CREATED.append(self.root)
        for d in ("bin", "forge", "home", "work"):
            os.makedirs(os.path.join(self.root, d))
        write(os.path.join(self.root, "bin", "gh"),
              "#!/bin/sh\nexec %s %s \"$@\"\n" % (shlex.quote(sys.executable), shlex.quote(FORGE)))
        os.chmod(os.path.join(self.root, "bin", "gh"), 0o755)
        base = {"hosts": ["github.com"], "login": ME, "faults": {}, "items": list(items)}
        base.update(model)
        write(os.path.join(self.root, "forge", "model.json"), json.dumps(base))
        self.extra = {}

    def env(self):
        keep = {k: v for k, v in os.environ.items() if k in ("PATH", "LANG", "LC_ALL", "TMPDIR")}
        keep.update(PATH=os.path.join(self.root, "bin") + os.pathsep + os.environ.get("PATH", ""),
                    HOME=os.path.join(self.root, "home"), FAKE_FORGE_DIR=os.path.join(self.root, "forge"),
                    GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
        keep.update(self.extra)
        return keep

    def calls(self):
        try:
            with open(os.path.join(self.root, "forge", "calls.jsonl"), encoding="utf-8") as f:
                return [json.loads(line) for line in f if line.strip()]
        except OSError:
            return []

    def run(self, *args, window=(FROM, TO), cwd=None):
        argv = [sys.executable, SCRIPT]
        if window:
            argv += ["--from", window[0]] + (["--to", window[1]] if window[1] else ["--now", NOW])
        proc = subprocess.run(argv + list(args), capture_output=True, env=self.env(),
                              cwd=cwd or os.path.join(self.root, "work"), timeout=120)
        return Run(proc, self)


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


# --- the window ------------------------------------------------------------------


@test
def the_window_is_echoed_in_utc_with_the_login(r):
    fx = Fixture()
    run = fx.run(window=(T(10, 12, zone=2), T(11, 5, zone=-5)))
    r.eq("exit status", run.rc, 0)
    r.eq("both times come back in UTC", run.out["window"], {"from": T(10, 10), "to": T(11, 10)})
    r.eq("the login is the signed-in one", (run.out["login"], run.out["host"]), (ME, "github.com"))
    r.eq("an empty window holds every act as an empty list", [run.out[a] for a in ACTS], [[] for _ in ACTS])
    r.eq("nothing was truncated", run.out["truncated"], [])
    r.check("the window, the login and the host open the object", list(run.out)[:3] == ["host", "login", "window"],
            list(run.out))


@test
def to_defaults_to_now(r):
    fx = Fixture(pr(1, T(11, 11, 59, 59)), pr(2, T(11, 12)))
    run = fx.run(window=(FROM, None))
    r.eq("the window ends at now", run.out["window"]["to"], NOW)
    r.eq("an act at now is outside, one second before is inside", run.numbers("pull_requests_opened"), [1])


@test
def a_window_that_cannot_be_read_is_refused_before_any_call(r):
    for label, window in (("a time with no offset", (FROM[:-1], TO)),
                          ("a date alone", (FROM[:10], TO)),
                          ("words", ("yesterday", TO)),
                          ("an end with no offset", (FROM, TO[:-1])),
                          ("an empty window", (FROM, FROM)),
                          ("a backwards window", (TO, FROM))):
        fx = Fixture()
        run = fx.run(window=window)
        r.check("%s: exit 3, a reason, nothing on stdout, no call" % label,
                run.rc == 3 and run.err.startswith("BAD-WINDOW ") and run.out is None and fx.calls() == [],
                (run.rc, run.err, run.out, fx.calls()))
    fx = Fixture()
    run = fx.run(window=None)
    r.check("a missing --from is the same refusal", run.rc == 3 and run.err.startswith("BAD-WINDOW ") and fx.calls() == [],
            (run.rc, run.err))


# --- the host ----------------------------------------------------------------------


@test
def only_github_com_is_read(r):
    fx = Fixture(hosts=["ghe.example.com"])
    run = fx.run()
    r.check("a gh signed in to another host only is refused, naming it", run.rc == 2
            and run.err.startswith("REFUSED-HOST ") and "ghe.example.com" in run.err and run.out is None, (run.rc, run.err))
    r.check("the refusal comes before any search", not any(c["argv"][:1] == ["search"] for c in fx.calls()), fx.calls())
    fx = Fixture()
    fx.extra["GH_HOST"] = "ghe.example.com"
    run = fx.run()
    r.check("GH_HOST naming another host is refused, naming it",
            run.rc == 2 and "ghe.example.com" in run.err and run.out is None, (run.rc, run.err))
    fx = Fixture(hosts=["ghe.example.com", "github.com"])
    r.eq("github.com among several hosts is read", fx.run().rc, 0)


@test
def the_clone_it_stands_in_does_not_decide_the_host(r):
    fx = Fixture(pr(7, T(10, 11)))
    work = os.path.join(fx.root, "work")
    for cmd in (["init", "-q"], ["remote", "add", "origin", "https://forge.example/acme/proj/_git/repo"]):
        subprocess.run(["git", "-C", work] + cmd, check=True, env=fx.env())
    run = fx.run(cwd=work)
    r.eq("a clone whose origin is another forge still gets its GitHub status", (run.rc, run.numbers("pull_requests_opened")),
         (0, [7]))


@test
def every_call_is_pinned_to_github_com(r):
    fx = Fixture(pr(7, T(10, 11), comments=[comment(T(10, 12))]))
    fx.extra.update(CLICOLOR_FORCE="1", GH_FORCE_TTY="1")
    run = fx.run()
    r.eq("the run succeeds under a forced colour", run.rc, 0)
    reads = [c for c in fx.calls() if c["argv"][:2] != ["auth", "status"]]
    r.check("each read names github.com and carries no colour", reads and all(c["host"] == "github.com" and not c["colour"] for c in reads),
            reads)


# --- authored acts -------------------------------------------------------------------


@test
def authored_acts_are_exact_to_the_second(r):
    fx = Fixture(
        pr(1, T(10, 9, 59, 59)), pr(2, T(10, 10)), pr(3, T(11, 9, 59, 59)),
        pr(4, T(11, 10)), pr(5, T(10, 12), author="other"),
        issue(11, T(10, 9, 59, 59)), issue(12, T(10, 10)), issue(13, T(11, 10)))
    run = fx.run()
    r.eq("opened pull requests: from is in, to is out, a second before from is out, another author's is out",
         run.numbers("pull_requests_opened"), [2, 3])
    r.eq("opened issues", run.numbers("issues_opened"), [12])
    r.eq("each item carries repository, number, title, url and time", run.out["pull_requests_opened"][0],
         {"repository": REPO, "number": 2, "title": "PR 2", "url": "https://github.com/acme/tickets/pull/2",
          "at": T(10, 10)})


@test
def merged_and_closed_unmerged_are_separate_acts(r):
    fx = Fixture(
        pr(1, T(1, 9), merged=T(10, 15)),
        pr(2, T(1, 9), closed=T(10, 16)),
        pr(3, T(1, 9), merged=T(9, 15)),
        pr(4, T(1, 9), closed=T(11, 10)),
        pr(5, T(1, 9), merged=T(10, 17), author="other"),
        pr(6, T(1, 9)),
        issue(11, T(1, 9), closed=T(10, 18)),
        issue(12, T(1, 9), closed=T(12, 18)),
        issue(13, T(1, 9), closed=T(10, 19), author="other"))
    run = fx.run()
    r.eq("merged in the window, at the merge time", [(x["number"], x["at"]) for x in run.out["pull_requests_merged"]],
         [(1, T(10, 15))])
    r.eq("closed without merging in the window, never the merged ones", run.numbers("pull_requests_closed_unmerged"), [2])
    r.eq("issues closed in the window, the login's own", run.numbers("issues_closed"), [11])
    r.eq("an act older than the window opens nothing", run.numbers("pull_requests_opened"), [])


# --- comments and reviews --------------------------------------------------------------


@test
def a_comment_counts_only_inside_the_window(r):
    other = "someone"
    fx = Fixture(
        issue(21, T(1, 9), author=other, comments=[comment(T(10, 11)), comment(T(10, 13)),
                                                              comment(T(12, 9))]),
        issue(22, T(1, 9), author=other, comments=[comment(T(9, 9)),
                                                              comment(T(10, 12), user=other)]),
        issue(23, T(1, 9), author=other, comments=[comment(T(11, 10))]),
        issue(24, T(1, 9), author=other, comments=[comment(T(10, 11), user=other)]))
    run = fx.run()
    r.eq("an item the login commented on only before, or after, the window is left out, though another's comment moved it into it",
         run.numbers("comments"), [21])
    r.eq("one item carries the count and the first and latest time",
         {k: run.out["comments"][0][k] for k in ("count", "first_at", "at", "kind")},
         {"count": 2, "first_at": T(10, 11), "at": T(10, 13), "kind": "issue"})


@test
def review_comments_and_reviews_are_found_and_kept_by_their_own_times(r):
    other = "someone"
    fx = Fixture(
        pr(31, T(1, 9), author=other, comments=[comment(T(10, 12), review=True)],
           reviews=[review(T(10, 12), state="CHANGES_REQUESTED")]),
        pr(32, T(1, 9), author=other, reviews=[review(T(10, 13), state="APPROVED")]),
        pr(33, T(1, 9), author=other, reviews=[review(T(8, 13), state="APPROVED")],
           comments=[comment(T(10, 14), user=other)]),
        pr(34, T(1, 9), author=other, reviews=[review(T(12, 13))]))
    run = fx.run()
    r.eq("an inline comment counts as a comment on its pull request", [(x["number"], x["kind"]) for x in run.out["comments"]],
         [(31, "pull_request")])
    r.eq("reviews inside the window, with their state, oldest first",
         [(x["number"], x["state"], x["at"]) for x in run.out["reviews"]],
         [(31, "CHANGES_REQUESTED", T(10, 12)), (32, "APPROVED", T(10, 13))])
    r.check("a review carries its own link", run.out["reviews"][0]["url"].startswith("https://github.com/acme/tickets/pull/31#"),
            run.out["reviews"][0])
    r.eq("an item found by both searches is listed once", [x["number"] for x in run.out["reviews"]].count(31), 1)


@test
def a_review_on_the_logins_own_pull_request_is_counted_not_listed(r):
    fx = Fixture(pr(41, T(1, 9), comments=[comment(T(10, 12), review=True),
                                                         comment(T(10, 12, 5))],
                    reviews=[review(T(10, 12)), review(T(10, 12, 5))]))
    run = fx.run()
    r.eq("no review is listed", run.out["reviews"], [])
    r.eq("the omission is counted", run.out["self_reviews_omitted"], 2)
    r.eq("its comments stay, review comments included", [(x["number"], x["count"]) for x in run.out["comments"]], [(41, 2)])


@test
def comments_past_one_page_are_all_read(r):
    stamps = [T(10, 10 + i // 60, i % 60) for i in range(130)]
    fx = Fixture(issue(51, T(1, 9), author="someone", comments=[comment(t) for t in stamps]))
    run = fx.run()
    r.eq("the count spans pages", [x["count"] for x in run.out["comments"]], [130])


@test
def the_lookup_for_comments_is_bounded_below_and_open_above(r):
    fx = Fixture(issue(61, T(1, 9), author="someone", comments=[comment(T(10, 11))]))
    run = fx.run()
    r.eq("found", run.numbers("comments"), [61])
    searches = [c["argv"] for c in fx.calls() if c["argv"][:1] == ["search"] and "--commenter" in c["argv"]]
    updated = [a[a.index("--updated") + 1] for a in searches]
    r.check("every comment search bounds --updated from below only",
            updated and all(u.startswith(">=" + FROM) and ".." not in u and "<" not in u for u in updated),
            updated)


# --- limits and failures -----------------------------------------------------------------


@test
def a_search_that_hit_its_limit_is_named(r):
    fx = Fixture(pr(1, T(10, 11)), pr(2, T(10, 12)), pr(3, T(10, 13)))
    run = fx.run("--limit", "2")
    r.eq("the list is short and says so", (len(run.out["pull_requests_opened"]), run.out["truncated"]),
         (2, ["pull_requests_opened"]))
    run = fx.run("--limit", "4")
    r.eq("a limit not reached says nothing", run.out["truncated"], [])


@test
def a_failing_gh_exits_one_with_nothing_on_stdout(r):
    for label, model, want in (("a search that fails", {"faults": {"fail": [["search", "issues"]]}}, "GH-FAILED"),
                               ("a user lookup that fails", {"faults": {"fail": [["api", "user"]]}}, "GH-FAILED"),
                               ("a gh that is not signed in", {"faults": {"unauthenticated": True}}, "GH-FAILED")):
        fx = Fixture(**model)
        run = fx.run()
        r.check("%s: exit 1, named, no object" % label, run.rc == 1 and run.err.startswith(want + " ") and run.out is None,
                (run.rc, run.err, run.out))
    fx = Fixture(issue(71, T(1, 9), author="someone", comments=[comment(T(10, 11))]),
                 faults={"fail": [["api", "--paginate"]]})
    run = fx.run()
    r.check("a comment read that fails is not a quiet window", run.rc == 1 and run.out is None, (run.rc, run.err))


@test
def it_only_reads(r):
    fx = Fixture(pr(1, T(10, 11), comments=[comment(T(10, 12))]))
    run = fx.run()
    calls = [c["argv"] for c in fx.calls()]
    r.check("every call is a search, a read through api, or the auth status",
            run.rc == 0 and all(a[0] in ("search", "auth") or (a[0] == "api" and "-X" not in a and "--method" not in a
                                                              and "-f" not in a and "-F" not in a) for a in calls), calls)


def main(names):
    unknown = sorted(set(names) - {fn.__name__ for fn in TESTS})
    if unknown:
        print("unknown test: %s" % ", ".join(unknown))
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
    sys.exit(main(sys.argv[1:]))
