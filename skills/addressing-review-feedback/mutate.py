#!/usr/bin/env python3
"""Mutation harness for watch-pr.py.

    python3 mutate.py            # every mutation
    python3 mutate.py NAME ...   # the named ones

Each mutation is applied to a scratch copy of the script, beside a copy of pr-state.py that loads it, never to the real file: it must
find its text exactly once and change the copy, and the test holding the mutation's target
assertion must then fail on that assertion. Only that test runs per mutation; which test
holds each assertion is read off a baseline run of the whole suite, which must be green
first. The suite and every mutant run with a scratch home and state folder of their own, and
each verdict is printed as it is reached.
"""

import hashlib
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "watch-pr.py")
SUITE = os.path.join(HERE, "test_watch_pr.py")
STATE_COMMAND = os.path.join(HERE, "pr-state.py")

# (name, text to find, replacement, target assertion)
MUTATIONS = [
    ("output-in-the-system-encoding",
     'encoding="utf-8", errors="replace")',
     'errors="replace")',
     "a comment the console's encoding cannot spell is printed as written"),
    ("closed-stdout-unguarded",
     "    if sys.stdout is not None:\n",
     "    if True:\n",
     "a closed stdout: the watch runs to its bound with exit 0, without a traceback"),
    ("forced-colour-kept",
     'if k not in ("CLICOLOR_FORCE", "GH_FORCE_TTY")}',
     "if True}",
     "a forced colour in the environment: the request is read"),
    ("number-under-another-host-read",
     'if args.repo and args.request.strip().isdigit() and host.lower() != "github.com":',
     "if False:",
     "another host in the environment, a number with --repo: refused"),
    ("url-under-another-host-refused",
     "args.repo and args.request.strip().isdigit() and ",
     "",
     "another host in the environment: the request is read"),
    ("origin-number-under-another-host-refused",
     "if args.repo and ",
     "if ",
     "another host in the environment, a number through origin: the request is read"),
    ("default-host-compared-case-sensitively",
     'host.lower() != "github.com"',
     'host != "github.com"',
     "GH_HOST naming github.com, a number with --repo: the request is read"),
    ("host-removed-not-pinned",
     'CHILD_ENV["GH_HOST"] = "github.com"',
     'CHILD_ENV.pop("GH_HOST", None)',
     "a client configured for another host only: the request is read"),
    ("detached-never-read",
     "            return name in FIRST_PROCESSES",
     "            return False",
     "a run detached at its start ends on DETACHED"),
    ("detached-read-once",
     "    while True:\n        refuse_detached()",
     "    while True:",
     "a run left behind when its call returned ends on DETACHED"),
    ("wrapper-not-walked",
     "        if read is None or read[1] not in WRAPPERS:\n            return False",
     "        return False",
     "a run detached behind sh -c ends on DETACHED"),
    ("exit-vocab-entry-dropped",
     '"COMMENT", "ACTIONABLE-AT-START", "CHECKS-DONE",\n         "TIMEOUT", ',
     '"COMMENT", "ACTIONABLE-AT-START", "CHECKS-DONE",\n         ',
     "the exit vocabulary matches the expected list"),

    # The request and the forge.
    ("remote-host-matched-by-prefix",
     'github\\.com[:/]+"',
     'github\\.com[^/:]*[:/]+"',
     "an origin that is not github.com is refused: https://github.com.evil.example/acme/tickets"),
    ("url-host-unchecked",
     'if url.group(1).lower() != "github.com":',
     "if False:",
     "a URL on another host is refused"),
    ("request-number-matched-by-prefix",
     'if not re.match(r"^\\d+$", target):',
     'if not re.match(r"^\\d+", target):',
     "a request that is no number or URL is refused: '42x'"),
    ("repo-shape-unchecked",
     "if len(parts) != 2 or not all(parts):",
     "if False:",
     "--repo that is not OWNER/NAME is refused"),
    ("state-in-home-not-xdg",
     'os.environ.get("XDG_STATE_HOME") or ',
     "",
     "the script writes nothing under the home folder (macOS's stock python makes Library itself)"),
    ("calls-take-a-method",
     '["gh", "api"] + argv',
     '["gh", "api", "-X", "POST"] + argv',
     "no call names a method, a body file or a mutation"),
    ("surfaces-read-thirty-at-a-time",
     'per_page=100&page=%d" % (template',
     'per_page=30&page=%d" % (template',
     "the surfaces are read at 100 an item"),
    ("surface-listing-stops-at-the-first-page",
     "if len(data) < 100:",
     "if True:",
     "a baseline of more than a page does not report its second page"),
    ("rollup-stops-at-the-first-page",
     'if not contexts["pageInfo"]["hasNextPage"]:',
     "if True:",
     "a pending check on the second page of the rollup arms the all-done exit"),
    ("read-not-retried",
     "READ_RETRIES = 3",
     "READ_RETRIES = 1",
     "each failed poll was retried three times"),
    ("refused-credential-retried",
     'if re.search(r"HTTP 40[14]|gh auth login|authentication|Could not resolve", err):',
     "if False:",
     "a refused credential is not retried"),
    ("unresolvable-repository-polled-on",
     "|authentication|Could not resolve",
     "|authentication",
     "a repository the forge cannot resolve is not polled again"),
    ("failed-polls-never-stop-the-watch",
     "failures >= args.max_failures",
     "False",
     "each failed poll was retried three times"),
    ("failed-polls-never-reset",
     "            failures = 0\n            last_failure = None",
     "            last_failure = None",
     "two failed polls with a good one between them do not stop the watch"),
    ("unreadable-exit-status-zero",
     'stop = Stop("UNREADABLE", message, 1)',
     'stop = Stop("UNREADABLE", message, 0)',
     "an unreadable forge is exit status 1"),

    # The baseline and what has been seen.
    ("baseline-ids-not-recorded",
     '"seen": {key: sorted(ids[key]) for key in ids}',
     '"seen": {key: [] for key in ids}',
     "an inline review comment: nothing already on the request is reported"),
    ("seen-ids-not-accumulated",
     'st["seen"][surface] = sorted(seen | {i.get("id") for i in snap["comments"][surface]})',
     'st["seen"][surface] = sorted(seen)',
     "the restart reports only that"),
    ("state-saved-only-on-an-event",
     "            save_state(path, st)\n        remaining = deadline - time.monotonic()",
     "        remaining = deadline - time.monotonic()",
     "the killed watch's baseline was kept: only the new comment is reported"),
    ("restart-says-watching",
     'say(baseline_line("RESUMED"',
     'say(baseline_line("WATCHING"',
     "the restart says it resumed"),
    ("state-reset-ignored",
     "st = None if args.reset else load_state(path, owner, name, number)",
     "st = load_state(path, owner, name, number)",
     "--reset discards the state file and takes a new baseline"),
    ("state-validation-dropped",
     "    if not ok:\n",
     "    if False:\n",
     "a state file that is not this watch's stops the run"),
    ("state-repo-unchecked",
     'st["repo"].lower() == ("%s/%s" % (owner, name)).lower() and ',
     "",
     "a state file of another repository stops the run"),

    # The comment exit.
    ("own-comments-reported",
     'if str((item.get("user") or {}).get("login")).lower() == me.lower():',
     "if False:",
     "the session's own comments are not reported"),
    ("pending-review-reported",
     'if item.get("state") == "PENDING":',
     "if False:",
     "the author's own comments, a pending review and an empty comment review were passed over"),
    ("empty-comment-review-reported",
     'if item.get("state") == "COMMENTED" and not (item.get("body") or "").strip():',
     "if False:",
     "the author's own comments, a pending review and an empty comment review were passed over"),
    ("author-not-named",
     'who = (item.get("user") or {}).get("login", "?")',
     'who = "?"',
     "an inline review comment: the exit names the comment's author and text"),
    ("reply-context-dropped",
     'reply = " (reply to %s)" % item["in_reply_to_id"] if item.get("in_reply_to_id") else ""',
     'reply = ""',
     "a reply in an existing thread names the comment it answers"),

    # The check exits.
    ("failure-of-an-ignored-check-ends-the-wait",
     'if kind == "failed" and n not in ignore)',
     'if kind == "failed")',
     "a failure named by --ignore-check does not end the wait"),
    ("cancelled-run-counts-as-failed",
     'FAILED_RUNS = ("FAILURE", "TIMED_OUT", "STARTUP_FAILURE")',
     'FAILED_RUNS = ("FAILURE", "TIMED_OUT", "STARTUP_FAILURE", "CANCELLED")',
     "a cancelled check is not a failure"),
    ("status-error-not-a-failure",
     'FAILED_STATUSES = ("FAILURE", "ERROR")',
     'FAILED_STATUSES = ("FAILURE",)',
     "a commit status in error counts as a failed check"),
    ("failure-never-recorded",
     'st["failed"] = failing',
     'st["failed"] = st["failed"]',
     "a restart does not report the failure it already reported"),
    ("failure-never-forgotten",
     'st["failed"] = failing',
     'st["failed"] = sorted(set(st["failed"]) | set(failing))',
     "a check that recovered and fails again is reported again"),
    ("baseline-always-armed",
     '"armed": counts(snap["checks"])["pending"] > 0, "failed": [],',
     '"armed": True, "failed": [],',
     "an all-done state already true at the baseline does not end the wait"),
    ("finish-fires-without-arming",
     'elif st["armed"] and snap["checks"]:',
     "elif snap[\"checks\"]:",
     "an all-done state already true at the baseline does not end the wait"),
    ("pending-does-not-arm",
     'if now["pending"]:\n            st["armed"] = True',
     'if now["pending"]:\n            pass',
     "checks that register after the baseline and then finish end the wait"),
    ("finish-stays-armed",
     '            st["armed"] = False\n\n    for surface',
     '            pass\n\n    for surface',
     "a restart does not report the finish it already reported"),

    # The request exits.
    ("close-not-reported",
     'if snap["state"] != "OPEN":',
     "if False:",
     "the request being merged ends the wait"),
    ("head-move-not-reported",
     'moved = snap["head"] != st["head"]',
     "moved = False",
     "the head moving ends the wait"),
    ("checks-read-after-the-head-moved",
     "    if not moved:\n        failing",
     "    if True:\n        failing",
     "checks of the new head are not reported as this round's"),
    ("new-round-keeps-the-old-head",
     '    st["head"] = snap["head"]\n    st["queued_seen"]',
     '    st["queued_seen"]',
     "a restart on the new head is a new round and does not report the move again"),
    ("new-round-keeps-the-old-failures",
     '    st["failed"] = []\n\n\n# --- the exits',
     '\n\n# --- the exits',
     "a failure on a new head is reported though the old head's failure of the same name was"),
    ("new-round-keeps-the-old-arming",
     '    st["armed"] = counts(snap["checks"])["pending"] > 0\n    st["failed"] = []',
     '    st["failed"] = []',
     "the all-done trap holds across a push: a new head already all done is not a finish"),
    ("new-round-keeps-the-queue-flag",
     '    st["queued_seen"] = snap["in_queue"]\n    st["armed"]',
     '    st["armed"]',
     "a push after the request was queued is not reported as a removal"),
    ("new-head-not-announced",
     'this round\'s push" % (st["head"][:12], snap["head"][:12]))',
     'a push" % (st["head"][:12], snap["head"][:12]))',
     "the restart says it took the new head as this round's push"),
    ("queue-never-remembered",
     '    if snap["in_queue"]:\n        st["queued_seen"] = True',
     '    if snap["in_queue"]:\n        st["queued_seen"] = False',
     "a removal from the merge queue ends the wait though state and head did not move"),
    ("removal-reported-on-a-merge",
     '        if snap["state"] == "OPEN":\n            add("DEQUEUED"',
     '        if True:\n            add("DEQUEUED"',
     "a merge is not also reported as a removal"),
    ("removal-reported-again",
     '            add("DEQUEUED", "removed from the merge queue; the request is still open at %s" % snap["head"][:12])\n        st["queued_seen"] = False',
     '            add("DEQUEUED", "removed from the merge queue; the request is still open at %s" % snap["head"][:12])',
     "a restart does not report the removal it already reported"),

    # The close-out a merge leaves due.
    ("merge-names-no-close-out",
     "CLOSE_OUT if merged else MERGE_WAIT",
     "MERGE_WAIT",
     "the merged exit names the close-out skill on its last line"),
    ("unmerged-close-names-the-close-out",
     'snap["state"] == "MERGED", st',
     'snap["state"] != "OPEN", st',
     "a request closed unmerged names no close-out"),

    # The wait for the merge that finished checks leave.
    ("finished-checks-name-no-wait",
     'MERGE_WAIT if name == "CHECKS-DONE" and not failed else ""',
     '""',
     "checks that finished green name the wait for the merge on the last line"),
    ("every-exit-names-the-wait",
     'MERGE_WAIT if name == "CHECKS-DONE" and not failed else ""',
     'MERGE_WAIT if not failed else ""',
     "a removal names no wait for the merge"),
    ("failed-checks-name-the-wait",
     'if name == "CHECKS-DONE" and not failed else',
     'if name == "CHECKS-DONE" else',
     "checks that finished with a failure name no wait for the merge"),
    ("ignored-failure-hides-the-wait",
     'snap["state"] == "MERGED", st["failed"])',
     'snap["state"] == "MERGED", counts(snap["checks"])["failed"])',
     "a failure passed over by --ignore-check does not hide the line"),

    # The time bound and the exit line.
    ("time-bound-never-reached",
     "if remaining <= 0:",
     "if False:",
     "nothing happening ends the wait at the time bound"),
    ("last-sleep-not-cut",
     "time.sleep(min(args.interval, remaining))",
     "time.sleep(args.interval)",
     "the last sleep is cut to the time bound"),
    ("time-bound-exits-nonzero",
     '            say("EXIT TIMEOUT")\n            return 0',
     '            say("EXIT TIMEOUT")\n            return 1',
     "the time bound is a clean exit"),
    ("first-line-renamed",
     'say(baseline_line("WATCHING"',
     'say(baseline_line("STARTED"',
     "the first line says what was baselined"),
    ("exit-named-by-the-last-event",
     "name = next(n for n in EVENTS if n in events)",
     "name = [n for n in EVENTS if n in events][-1]",
     "a close and a comment in one poll end the wait as the close"),
    # Found by a reader who did not write the script.
    ("finish-fires-when-the-rollup-empties",
     'elif st["armed"] and snap["checks"]:',
     'elif st["armed"]:',
     "a pending check that vanishes from the rollup is not a finish"),
    ("same-name-failure-reported-once",
     "if count > known[check]:",
     "if check not in known:",
     "a second check of the same name failing is reported after the first was"),
    ("unread-time-bound-is-quiet",
     "if last_failure is not None:",
     "if False:",
     "a time bound reached with the last poll unread is UNREADABLE, not a quiet TIMEOUT"),
    ("retries-ignore-the-time-bound",
     "                if left <= 0:\n                    break",
     "                if False:\n                    break",
     "a hung gh does not carry the wait far past its time bound"),
    ("read-patience-ignores-the-time-bound",
     "patience = min(GH_TIMEOUT, max(left, 1))",
     "patience = GH_TIMEOUT",
     "a hung gh does not carry the wait far past its time bound"),
    ("error-text-kept-on-several-lines",
     'message = " ".join(stop.message.split())',
     "message = stop.message",
     "an error that spans lines still ends on one EXIT line"),
    ("control-characters-reach-the-output",
     'text = " ".join(re.sub(r"[\\x00-\\x1f\\x7f-\\x9f]", " ", text or "").split())',
     'text = " ".join((text or "").split())',
     "control characters in a comment body do not reach the output"),
    ("interval-zero-accepted",
     "and args.interval > 0 and",
     "and args.interval >= 0 and",
     "--interval 0 is refused"),
    ("negative-timeout-accepted",
     "args.timeout >= 0",
     "True",
     "--timeout -5 is refused"),
    ("infinite-timeout-accepted",
     "math.isfinite(args.timeout) and ",
     "",
     "--timeout inf is refused"),
    ("state-write-error-uncaught",
     "    except OSError as e:\n        raise Stop(\"STATE-UNREADABLE\", \"%s cannot be written",
     "    except ZeroDivisionError as e:\n        raise Stop(\"STATE-UNREADABLE\", \"%s cannot be written",
     "the stop says it could not write"),
    ("string-ids-accepted-in-state",
     'isinstance(st["seen"][k], list) and all(isinstance(i, int) for i in st["seen"][k])',
     'isinstance(st["seen"][k], list) and all(True for i in st["seen"][k])',
     "a state file holding a string where an id belongs is refused"),
    ("self-matched-case-sensitively",
     'if str((item.get("user") or {}).get("login")).lower() == me.lower():',
     'if str((item.get("user") or {}).get("login")) == me:',
     "the session's own comments are matched by login whatever the case"),
    ("state-repo-compared-case-sensitively",
     'st["repo"].lower() == ("%s/%s" % (owner, name)).lower() and ',
     'st["repo"] == "%s/%s" % (owner, name) and ',
     "a repository named in another letter case resumes the same watch"),
    ("state-file-named-by-letter-case",
     "        owner.lower(), name.lower(), number))",
     "        owner, name, number))",
     "a state file is named in lower case whatever the repository's spelling"),
    ("url-host-compared-case-sensitively",
     'if url.group(1).lower() != "github.com":',
     'if url.group(1) != "github.com":',
     "a github.com URL in another letter case is read"),
    ("origin-host-compared-case-sensitively",
     "/*$\", url, re.I)",
     "/*$\", url)",
     "the repository is read from origin spelled https://GitHub.com/acme/tickets.git"),
    ("resume-line-counts-the-request",
     'len(seen["issue_comments"]),',
     'len(snap["comments"]["issue_comments"]),',
     "the resume line counts the ids it had seen, not the ids on the request"),
    ("state-saved-before-the-report",
     '                code = finish(events, snap["state"] == "MERGED", st["failed"])\n                save_state(path, st)',
     '                save_state(path, st)\n                code = finish(events, snap["state"] == "MERGED", st["failed"])',
     "an event whose report could not be written is reported again on the restart"),
    # The state command's reading of the review threads and the merge state.
    ("thread-listing-stops-at-the-first-page",
     "            if not more:\n                return viewer, merge_state, threads",
     "            if True:\n                return viewer, merge_state, threads",
     "a thread on the second page of the listing is read"),
    ("thread-last-comment-is-its-first",
     "comments(last: 1) {",
     "comments(first: 1) {",
     "a thread carries its resolution, place, count and last comment"),
    ("thread-resolution-dropped",
     '"resolved": bool(node["isResolved"])',
     '"resolved": False',
     "resolution is read"),
    ("outdated-thread-line-not-recovered",
     'node["line"] or node["originalLine"]',
     'node["line"]',
     "an outdated thread's line falls back to where it was written"),
    ("deleted-author-crashes",
     '(last["author"] or {}).get("login")',
     'last["author"]["login"]',
     "a last comment by a deleted account has no author"),
    ("viewer-not-read",
     'viewer = data["data"]["viewer"]["login"]',
     'viewer = None',
     "the viewer's login is read"),
    ("merge-state-not-read",
     'merge_state = data["data"]["repository"]["pullRequest"]["mergeStateStatus"]',
     'merge_state = None',
     "the merge state is read"),
    ("checks-not-sorted-by-kind",
     '"checks": {kind: [n for n, k in snap["checks"] if k == kind]',
     '"checks": {kind: [n for n, k in snap["checks"]]',
     "the checks are sorted into pending, failed and done"),
    ("state-command-host-unchecked",
     '    owner, name, number = resolve_request(args)\n    host = os.environ.get("GH_HOST")',
     '    owner, name, number = resolve_request(args)\n    return owner, name, number\n    host = os.environ.get("GH_HOST")',
     "the state command refuses a number with --repo under another host"),
    # What already waits at the start.
    ("threads-read-before-the-comments",
     '    snap = request_snapshot(gh, owner, name, number, False)\n    snap["comments"] = {key: gh.listing(template, owner, name, number) for key, _, template in SURFACES}\n    if threads:\n        snap["viewer"], snap["merge_state"], snap["threads"] = gh.review_state(owner, name, number)',
     '    snap = request_snapshot(gh, owner, name, number, threads)\n    snap["comments"] = {key: gh.listing(template, owner, name, number) for key, _, template in SURFACES}',
     "a reply landing between the comment listing and the thread listing ends the wait as a comment"),
    ("start-exit-never-fires",
     '            if start:\n                events["ACTIONABLE-AT-START"] = start',
     '            if False:\n                events["ACTIONABLE-AT-START"] = start',
     "threads that predate the wait end it at once"),
    ("start-exit-ranked-before-the-comment",
     "EVENTS = EXITS[:7]",
     "EVENTS = EXITS[:4] + EXITS[5:6] + EXITS[4:5] + EXITS[6:7]",
     "a new comment and a waiting thread in one poll end the wait as the comment"),
    ("start-only-on-a-fresh-baseline",
     "            first = not announced",
     "            first = st is None",
     "a comment the last wait reported and nobody answered ends the next wait at once"),
    ("threads-read-on-every-poll",
     "threads=not announced)",
     "threads=True)",
     "the threads are read on the first poll only"),
    ("reported-thread-reported-again",
     "        if key not in reported:",
     "        if True:",
     "a restart does not report a thread it already reported"),
    ("resolved-thread-reported",
     'if thread["resolved"] or not last or ',
     "if not last or ",
     "a resolved thread does not end the wait"),
    ("own-last-comment-reported",
     'same_login(last["author"], me) or last["id"]',
     'last["id"]',
     "a thread the session answered last does not end the wait"),
    ("bot-suffix-kept",
     'return str(a).lower().replace("[bot]", "") == str(b).lower().replace("[bot]", "")',
     "return str(a).lower() == str(b).lower()",
     "an app's own last comment, spelled without [bot], does not end the wait"),
    ("start-login-case-sensitive",
     'return str(a).lower().replace("[bot]", "") == str(b).lower().replace("[bot]", "")',
     'return str(a).replace("[bot]", "") == str(b).replace("[bot]", "")',
     "the session's last comment in another letter case does not end the wait"),
    ("newer-comment-reported-twice",
     ' or last["id"] not in seen:',
     ":",
     "a comment that arrived between runs is reported as a comment, not again as waiting"),
    ("start-read-after-the-seen-ids-moved",
     '            start = at_start(st, snap, me) if first else []\n            events = evaluate(st, snap, me, ignore)',
     '            events = evaluate(st, snap, me, ignore)\n            start = at_start(st, snap, me) if first else []',
     "a comment that arrived between runs is reported as a comment, not again as waiting"),
    ("blocked-merge-ignored",
     'if (snap["merge_state"] == "BLOCKED" and ',
     "if (False and ",
     "a blocked merge with every check finished ends the wait at once"),
    ("blocked-with-a-check-pending",
     ' and not counts(snap["checks"])["pending"]\n',
     "\n",
     "a blocked merge with a check pending does not end the wait"),
    ("blocked-before-any-check",
     '"BLOCKED" and snap["checks"] and ',
     '"BLOCKED" and ',
     "a blocked merge before any check registered does not end the wait"),
    ("blocked-reported-on-every-restart",
     '            and st.get("blocked_head") != snap["head"]):',
     "            ):",
     "a restart on the same head does not report the blocked merge again"),
    ("blocked-reported-once-for-ever",
     '            and st.get("blocked_head") != snap["head"]):',
     '            and not st.get("blocked_head")):',
     "a blocked merge on a new head is reported once more"),
    ("malformed-thread-listing-retried",
     '                    else "not an object"), fatal=True) from e\n            if not more:',
     '                    else "not an object")) from e\n            if not more:',
     "a thread listing that answers no request stops the watch at the first poll"),
    ("start-keys-unchecked-in-state",
     '              and isinstance(st.get("blocked_head", ""), str))',
     "              )",
     "a state file holding a number where the blocked head belongs is refused"),
    ("start-keys-required-in-state",
     'isinstance(st.get("start_reported", []), list)',
     'isinstance(st["start_reported"], list)',
     "a state file written before the start exit resumes and reports what waits"),
    ("forbidden-read-is-fatal",
     'HTTP 40[14]|gh auth login',
     'HTTP 40[134]|gh auth login',
     "a 403 that passes does not stop the watch"),
    # An origin under an ssh name.
    ("ssh-alias-never-resolved",
     "if match and ssh_hostname(",
     "if False and ssh_hostname(",
     "an ssh alias of github.com is watched: gh-alias:acme/tickets.git"),
    ("ssh-any-host-accepted",
     " in GITHUB_SSH_HOSTS:",
     ":",
     "an alias ssh resolves to another host is refused"),
    ("ssh-port-443-name-refused",
     '("github.com", "ssh.github.com")',
     '("github.com",)',
     "GitHub's address for ssh on port 443 is watched"),
    ("ssh-answer-case-kept",
     "found.group(1).lower()",
     "found.group(1)",
     "an alias that ssh resolves to GitHub.com is watched"),
    ("ssh-name-opens-with-a-dash",
     'SSH_WORD = r"[A-Za-z0-9_]',
     'SSH_WORD = r"[A-Za-z0-9_-]',
     "a name ssh could read as more than a name is not passed to it: git@-bad:acme/tickets"),
    ("ssh-name-of-any-characters",
     '[A-Za-z0-9._-]*"',
     '[^/:@]*"',
     "a name ssh could read as more than a name is not passed to it: gh;alias:acme/tickets"),
    ("web-address-read-as-ssh",
     "):(?!//|:))",
     "):(?!:))",
     "an address that needs no lookup does not reach ssh: https://gh-alias/tickets"),
    ("ssh-url-port-not-read",
     r"(?::(?P<port>\d+))?/|",
     "(?P<port>)/|",
     "an ssh alias of github.com is watched: ssh://gh-alias:22/acme/tickets"),
    ("ssh-port-not-passed",
     '(["-p", port] if port else [])',
     "[]",
     "ssh is asked with the user, port and a command as git sends them: ssh://git@gh-alias:443/acme/tickets"),
    ("ssh-command-not-passed",
     ', destination, "git-upload-pack"]',
     ", destination]",
     "ssh is asked with the user, port and a command as git sends them: gh-alias:acme/tickets"),
    ("ssh-answer-read-off-the-first-line",
     'r"(?m)^hostname',
     'r"^hostname',
     "an ssh alias of github.com is watched: gh-alias:acme/tickets.git"),
    ("remote-helper-read-as-ssh",
     "):(?!//|:))",
     "):(?!//))",
     "an address that needs no lookup does not reach ssh: gh-alias::acme/tickets"),
    ("missing-ssh-raises",
     "    except (OSError, subprocess.TimeoutExpired):",
     "    except subprocess.TimeoutExpired:",
     "an alias with no ssh to ask is refused"),
    ("ssh-unbounded",
     "timeout=SSH_TIMEOUT",
     "timeout=None",
     "an ssh that hangs, or leaves a child behind, is given up on"),
    ("ssh-child-holds-the-callers-stderr",
     "stderr=subprocess.DEVNULL,\n                             timeout=SSH_TIMEOUT",
     "timeout=SSH_TIMEOUT",
     "an ssh that hangs, or leaves a child behind, is given up on"),
    ("refusal-names-no-way-on",
     "; for a github.com request pass its URL or --repo OWNER/NAME",
     "",
     "an alias ssh resolves to another host: the URL and --repo are named as the way on"),
]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def run_suite(env, *names):
    proc = subprocess.run([sys.executable, SUITE, *names], capture_output=True, timeout=1800, env=env)
    return proc.returncode, proc.stdout.decode("utf-8", "replace")


def owners(out):
    """{assertion label: the test that holds it}, read off the suite's output, where each
    test's name stands unindented above its PASS and FAIL lines."""
    owner = {}
    test = None
    for line in out.splitlines():
        if line and not line.startswith(" "):
            test = line
        elif line.startswith(("  PASS ", "  FAIL ")):
            owner[line[len("  PASS "):]] = test
    return owner


def apply(original, find, replace):
    text = original.decode("utf-8")
    count = text.count(find)
    if count != 1:
        return None, "the target text appears %d times, expected 1" % count
    mutated = text.replace(find, replace).encode("utf-8")
    if mutated == original:
        return None, "the edit did not change the file"
    return mutated, ""


def mutate(original, copy, env, name, find, replace, target, owner):
    print("\n%s\n  target assertion: %s" % (name, target), flush=True)
    if target not in owner:
        print("  NOT APPLIED no test of the suite holds the target assertion", flush=True)
        return "misfired"
    mutated, problem = apply(original, find, replace)
    if mutated is None:
        print("  NOT APPLIED %s; the mutation proves nothing" % problem, flush=True)
        return "misfired"
    with open(copy, "wb") as f:
        f.write(mutated)
    rc, out = run_suite(env, owner[target])
    failures = [line.strip()[len("FAIL "):] for line in out.splitlines() if line.strip().startswith("FAIL ")]
    if rc == 0:
        print("  SURVIVED %s still passes with the check broken" % owner[target], flush=True)
        return "survived"
    if target in failures:
        print("  KILLED by: %s" % target, flush=True)
        return "killed"
    print("  WRONG REASON %s failed, but not on the target assertion:" % owner[target], flush=True)
    for line in failures[:5]:
        print("    %s" % line, flush=True)
    return "misfired"


def main(names):
    known = {m[0] for m in MUTATIONS}
    unknown = [n for n in names if n not in known]
    if unknown:
        print("unknown mutation: %s" % ", ".join(unknown))
        return 2
    scratch = tempfile.mkdtemp(prefix="watch-pr-mutate-")
    copy = os.path.join(scratch, "watch-pr.py")
    for d in ("home", "state", "tmp"):
        os.makedirs(os.path.join(scratch, d))
    env = dict(os.environ, HOME=os.path.join(scratch, "home"), XDG_STATE_HOME=os.path.join(scratch, "state"),
               TMPDIR=os.path.join(scratch, "tmp"), WATCH_PR_SCRIPT=copy)
    try:
        with open(SCRIPT, "rb") as f:
            original = f.read()
        shutil.copyfile(SCRIPT, copy)
        shutil.copyfile(STATE_COMMAND, os.path.join(scratch, "pr-state.py"))
        rc, out = run_suite(env)
        if rc != 0:
            print("baseline: red - fix the suite before mutating")
            print("\n".join(line for line in out.splitlines() if "FAIL" in line or "failed" in line))
            return 2
        print("baseline: green (the unmutated copy, with a scratch home and state folder)", flush=True)
        owner = owners(out)
        tally = {"killed": 0, "survived": 0, "misfired": 0}
        for name, find, replace, target in MUTATIONS:
            if names and name not in names:
                continue
            tally[mutate(original, copy, env, name, find, replace, target, owner)] += 1
        with open(SCRIPT, "rb") as f:
            if digest(f.read()) != digest(original):
                print("  the script changed during the sweep")
                return 2
        print("\n%(killed)d killed, %(survived)d survived, %(misfired)d misfired" % tally)
        return 0 if tally["survived"] == tally["misfired"] == 0 else 1
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
