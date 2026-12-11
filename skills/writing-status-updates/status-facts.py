#!/usr/bin/env python3
"""Print what one GitHub login did in a time window, from github.com, as one JSON object.

    status-facts.py --from TIME [--to TIME]

TIME is ISO 8601 and carries an offset (`<date>T09:30:00+02:00`, `<date>T07:30:00Z`); the
window is [from, to), and `to` defaults to now. The login is the one `gh` is
signed in as. The object opens with `host`, `login` and the `window` in UTC, then
one list per act, oldest first, each item with `repository`, `number`, `title`,
`url` and `at` (the act's time, UTC): `pull_requests_opened`, `pull_requests_merged`,
`pull_requests_closed_unmerged`, `issues_opened`, `issues_closed`, `comments` (one
item per pull request or issue, with `count`, `first_at` and the latest `at`, review
comments included) and `reviews` (one per review submitted; a review on the login's
own pull request is left out and counted in `self_reviews_omitted`). `truncated`
names every search that hit its limit, so its list may be short. The comment and review
searches cannot be bounded above, so they return every item the login touched since
`--from`: a window that began weeks ago reads each of those items and takes minutes.

Exit status: 0 with the object printed; 1 when `gh` could not be read; 2 when the
host is not github.com; 3 on a window or arguments that cannot be read. The reason
is on stderr as `NAME message`, with nothing on stdout.
"""

import argparse
import concurrent.futures
import datetime
import json
import os
import subprocess
import sys

HOST = "github.com"
GH_TIMEOUT = 60
WORKERS = 8
SEARCH_LIMIT = 1000
PER_PAGE = 100
# A forced colour turns gh's answer into escape sequences, and with no GH_HOST gh takes the host
# its configuration holds, which need not be github.com.
CHILD_ENV = {k: v for k, v in os.environ.items() if k not in ("CLICOLOR_FORCE", "GH_FORCE_TTY")}
CHILD_ENV["GH_HOST"] = HOST
UTC = datetime.timezone.utc
SEARCH_FIELDS = "repository,number,title,url,createdAt,closedAt,updatedAt,author"


class Stop(Exception):
    def __init__(self, name, message, code):
        super().__init__(message)
        self.name = name
        self.message = message
        self.code = code


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Stop("BAD-WINDOW", message, 3)


def parse_time(text, label):
    try:
        moment = datetime.datetime.fromisoformat(text.strip().replace("Z", "+00:00"))
    except ValueError:
        raise Stop("BAD-WINDOW", "%s %r is not an ISO 8601 time" % (label, text), 3) from None
    if moment.tzinfo is None:
        raise Stop("BAD-WINDOW", "%s %r has no offset; write it with Z or +HH:MM" % (label, text), 3)
    return moment.astimezone(UTC)


def stamp(moment):
    return moment.isoformat().replace("+00:00", "Z")


def read_stamp(text):
    return datetime.datetime.fromisoformat(text.replace("Z", "+00:00"))


def gh(args):
    try:
        proc = subprocess.run(["gh"] + args, capture_output=True, env=CHILD_ENV, timeout=GH_TIMEOUT)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise Stop("GH-FAILED", "gh %s: %s" % (" ".join(args[:2]), e), 1) from None
    if proc.returncode != 0:
        detail = proc.stderr.decode("utf-8", "replace").strip().splitlines()
        raise Stop("GH-FAILED", "gh %s exited %d: %s" % (" ".join(args[:2]), proc.returncode,
                                                         detail[0] if detail else "no message"), 1)
    try:
        return json.loads(proc.stdout.decode("utf-8"))
    except ValueError:
        raise Stop("GH-FAILED", "gh %s printed no JSON" % " ".join(args[:2]), 1) from None


def check_host():
    """The host gh would use, refused unless it is github.com; a status spans repositories, so the
    clone's own remote never decides it."""
    named = os.environ.get("GH_HOST")
    if named:
        hosts = [named]
    else:
        proc = subprocess.run(["gh", "auth", "status", "--active", "--json", "hosts"], capture_output=True,
                              env={k: v for k, v in CHILD_ENV.items() if k != "GH_HOST"}, timeout=GH_TIMEOUT)
        try:
            hosts = sorted(json.loads(proc.stdout.decode("utf-8")).get("hosts", {}))
        except ValueError:
            hosts = []
        if proc.returncode != 0 or not hosts:
            raise Stop("GH-FAILED", "gh is not signed in to any host", 1)
    if HOST not in hosts:
        raise Stop("REFUSED-HOST", "gh's host is %s; this reads github.com only" % hosts[0], 2)


def window_text(lo, hi):
    return "%s..%s" % (stamp(lo), stamp(hi))


def search(kind, name, flags, limit, truncated):
    found = gh(["search", kind] + flags + ["--limit", str(limit), "--json", SEARCH_FIELDS])
    if len(found) >= limit:
        truncated.append(name)
    return found


def item(found, at):
    return {"repository": found["repository"]["nameWithOwner"], "number": found["number"],
            "title": found["title"], "url": found["url"], "at": stamp(at)}


def within(moment, start, end):
    return start <= moment < end


def paged(path):
    pages = gh(["api", "--paginate", "--slurp", path])
    return [row for page in pages for row in page]


def confirmed(login, start, end, found, is_pr):
    """The login's own comments, review comments and reviews on one item, kept by their own times:
    a search says only that the login took part at some time."""
    repo, number = found["repository"]["nameWithOwner"], found["number"]
    since = "since=%s&per_page=%d" % (stamp(start), PER_PAGE)
    comments = [read_stamp(c["created_at"]) for c in paged("repos/%s/issues/%d/comments?%s" % (repo, number, since))
                if c["user"] and c["user"]["login"] == login]
    reviews = []
    if is_pr:
        comments += [read_stamp(c["created_at"]) for c in paged("repos/%s/pulls/%d/comments?%s" % (repo, number, since))
                     if c["user"] and c["user"]["login"] == login]
        reviews = [(read_stamp(r["submitted_at"]), r["state"], r["html_url"])
                   for r in paged("repos/%s/pulls/%d/reviews?per_page=%d" % (repo, number, PER_PAGE))
                   if r["user"] and r["user"]["login"] == login and r.get("submitted_at")]
    return ([t for t in comments if within(t, start, end)], [r for r in reviews if within(r[0], start, end)])


def gather(login, start, end, limit):
    """Everything is read from the tracker; only the login and the window decide what is kept."""
    lo = start.replace(microsecond=0)
    hi = end.replace(microsecond=0) + (datetime.timedelta(seconds=1) if end.microsecond else datetime.timedelta())
    span = window_text(lo, hi)
    truncated = []
    out = {key: [] for key in ("pull_requests_opened", "pull_requests_merged", "pull_requests_closed_unmerged",
                               "issues_opened", "issues_closed", "comments", "reviews")}
    authored = (
        ("pull_requests_opened", "prs", "createdAt", ["--created", span]),
        ("pull_requests_merged", "prs", "closedAt", ["--merged-at", span]),
        ("pull_requests_closed_unmerged", "prs", "closedAt", ["--closed", span, "--merged=false"]),
        ("issues_opened", "issues", "createdAt", ["--created", span]),
        ("issues_closed", "issues", "closedAt", ["--closed", span]),
    )
    for key, kind, field, flags in authored:
        for found in search(kind, key, ["--author", login] + flags, limit, truncated):
            moment = read_stamp(found[field])
            if within(moment, start, end):
                out[key].append(item(found, moment))
    touched = {}
    since = [">=" + stamp(lo)]
    for name, kind, flag in (("comments_on_pull_requests", "prs", "--commenter"),
                             ("comments_on_issues", "issues", "--commenter"),
                             ("reviews", "prs", "--reviewed-by")):
        for found in search(kind, name, [flag, login, "--updated", since[0]], limit, truncated):
            touched[(found["repository"]["nameWithOwner"], found["number"])] = (found, kind == "prs")
    self_reviews = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=WORKERS) as pool:
        checked = list(pool.map(lambda pair: (pair[0], pair[1], confirmed(login, start, end, *pair)), touched.values()))
    for found, is_pr, (comments, reviews) in checked:
        if comments:
            row = item(found, max(comments))
            row.update(kind="pull_request" if is_pr else "issue", count=len(comments), first_at=stamp(min(comments)))
            out["comments"].append(row)
        if found["author"] and found["author"]["login"] == login:
            self_reviews += len(reviews)
            continue
        for moment, state, url in reviews:
            row = item(found, moment)
            row.update(state=state, url=url)
            out["reviews"].append(row)
    for rows in out.values():
        rows.sort(key=lambda r: (r["at"], r["repository"], r["number"]))
    return out, truncated, self_reviews


def main(argv):
    parser = Parser(description="Print what the signed-in GitHub login did in a time window, as JSON.")
    parser.add_argument("--from", dest="start", required=True, help="start of the window, with an offset")
    parser.add_argument("--to", dest="end", help="end of the window, exclusive, with an offset; default: now")
    parser.add_argument("--limit", type=int, default=SEARCH_LIMIT, help=argparse.SUPPRESS)
    parser.add_argument("--now", help=argparse.SUPPRESS)
    try:
        args = parser.parse_args(argv)
        start = parse_time(args.start, "--from")
        end = parse_time(args.end, "--to") if args.end else (parse_time(args.now, "--now") if args.now
                                                            else datetime.datetime.now(UTC))
        if not start < end:
            raise Stop("BAD-WINDOW", "the window %s .. %s is empty or backwards" % (stamp(start), stamp(end)), 3)
        check_host()
        login = gh(["api", "user"]).get("login")
        if not login:
            raise Stop("GH-FAILED", "gh api user named no login", 1)
        acts, truncated, self_reviews = gather(login, start, end, args.limit)
    except Stop as stop:
        sys.stderr.write("%s %s\n" % (stop.name, " ".join(stop.message.split())))
        return stop.code
    print(json.dumps(dict(host=HOST, login=login, window={"from": stamp(start), "to": stamp(end)},
                          truncated=truncated, self_reviews_omitted=self_reviews, **acts), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
