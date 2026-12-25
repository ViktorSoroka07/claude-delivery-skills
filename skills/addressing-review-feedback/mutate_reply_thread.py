#!/usr/bin/env python3
"""Mutation harness for reply-thread.py.

    python3 mutate_reply_thread.py            # every mutation
    python3 mutate_reply_thread.py NAME ...   # the named ones

Each mutation is applied to a copy of the script in a scratch folder, never to
the script itself. The copy keeps the tree's layout, the two scripts it loads
beside it, and the suite reads it through REPLY_THREAD_SCRIPT with a scratch
HOME, so a stopped sweep leaves nothing behind; the script's own bytes are
checked unchanged at the end. The unmutated copy runs the whole suite first; a
mutation counts as killed only when the named assertion fails on it. Each
verdict is printed as it is reached.
"""

import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "reply-thread.py")
SUITE = os.path.join(HERE, "test_reply_thread.py")
SIBLINGS = (("addressing-review-feedback", os.path.join(HERE, "watch-pr.py")),
            ("review-pr", os.path.join(HERE, "..", "review-pr", "post-review.py")))

SENT_AGAIN = ('    forge.t.gh("POST", "%s/pulls/%d/comments/%d/replies" % (forge.repo, forge.number, parent),\n'
              '               post.write_payload(forge.t, {"body": body}))\n')

# (name, text to find, replacement, target assertion)
MUTATIONS = [
    ("vocab-entry-dropped",
     '"UNCERTAIN", "READBACK-DIFFERS",',
     '"UNCERTAIN",',
     "the status vocabulary matches the expected list"),
    ("forge-hint-dropped",
     '        if stop.name == "UNSUPPORTED-FORGE":',
     "        if False:",
     "a request on another forge: the way to reply by hand is named"),
    ("empty-body-passes",
     "    if not body.strip():",
     "    if False:",
     "an empty body: BAD-BODY"),
    ("bad-encoding-crashes",
     "    except (OSError, UnicodeDecodeError) as e:",
     "    except OSError as e:",
     "a body that is not UTF-8: BAD-BODY"),
    ("no-thread-unchecked",
     "    if thread is None:\n        raise Stop(\"NO-THREAD\"",
     "    if False:\n        raise Stop(\"NO-THREAD\"",
     "a comment no thread holds: NO-THREAD"),
    ("first-comment-only-names-a-thread",
     "                    if any(c.id == comment_id for c in thread.comments):",
     "                    if thread.comments[0].id == comment_id:",
     "a thread named by a later comment: POSTED"),
    ("later-thread-pages-dropped",
     '                if not page["pageInfo"]["hasNextPage"]:',
     "                if True:",
     "a newer comment on a later page of a thread on a later page: NEW-REPLY"),
    ("later-comment-pages-dropped",
     '        while page["pageInfo"]["hasNextPage"]:',
     "        while False:",
     "a newer comment on a later page of a thread on a later page: NEW-REPLY"),
    ("listing-errors-ignored",
     '        if not isinstance(data, dict) or data.get("errors"):',
     "        if not isinstance(data, dict):",
     "a listing that answers errors: the error is shown"),
    ("unknown-seen-unchecked",
     "    if seen not in ids:",
     "    if False:",
     "a read comment that belongs to another thread: SEEN-NOT-IN-THREAD"),
    ("unknown-seen-shows-nothing",
     "        for comment in thread.comments:\n            show(comment)",
     "        pass",
     "a read comment that is not there: the thread is shown whole"),
    ("newer-includes-the-read-one",
     "    newer = published[ids.index(seen) + 1:]",
     "    newer = published[ids.index(seen):]",
     "an untouched thread: POSTED"),
    ("newer-by-the-account-ignored",
     "    newer = published[ids.index(seen) + 1:]",
     "    newer = [c for c in published[ids.index(seen) + 1:] if c.author != \"pr-owner\"]",
     "the signed-in account's own newer reply and resolution: NEW-REPLY"),
    ("newer-posts-anyway",
     "    if newer:\n        raise Stop",
     "    if False:\n        raise Stop",
     "a comment newer than the one read: no reply reached the stand-in"),
    ("newer-not-shown",
     "    for comment in drafts + newer:\n        show(comment)",
     "    pass",
     "a newer comment: its author and text are shown"),
    ("whole-thread-shown",
     "    for comment in drafts + newer:\n        show(comment)",
     "    for comment in thread.comments:\n        show(comment)",
     "a newer comment: only what is newer is shown"),
    ("resolution-not-shown",
     "    if moved:\n        say(resolution_line(thread))\n",
     "",
     "a thread resolved since: who did it, and the flag a rerun needs, are shown"),
    ("resolution-posts-anyway",
     "    if moved:\n        raise Stop",
     "    if False:\n        raise Stop",
     "a thread resolved since it was read: no reply reached the stand-in"),
    ("reopening-ignored",
     "    moved = thread.resolved != saw_resolved",
     "    moved = thread.resolved and not saw_resolved",
     "a thread reopened since it was read: RESOLUTION-CHANGED"),
    ("dry-run-posts",
     "    if args.dry_run:\n",
     "    if False:\n",
     "a dry run: nothing is posted"),
    ("reply-answers-the-last-comment",
     "    parent = thread.comments[0].id\n    print(",
     "    parent = thread.comments[-1].id\n    print(",
     "an untouched thread: the reply answers the thread's first comment"),
    ("refusal-read-as-lost",
     '    if outcome == "rejected":',
     "    if False:",
     "a reply the forge refuses: REJECTED"),
    ("unusable-id-trusted",
     'if isinstance(data, dict) and isinstance(data.get("id"), int):',
     "if isinstance(data, dict):",
     "a reply stored but its answer unusable (no_id): POSTED"),
    ("lost-reply-sent-again",
     '    say("no usable answer to the reply',
     SENT_AGAIN + '    say("no usable answer to the reply',
     "a reply not found after a lost answer: it is sent once"),
    ("lost-match-takes-an-old-comment",
     "            if c.id not in before and c.author == viewer",
     "            if c.author == viewer",
     "an identical earlier reply is not taken for the lost one: UNCERTAIN"),
    ("lost-match-takes-any-author",
     "if c.id not in before and c.author == viewer and ",
     "if c.id not in before and ",
     "another person's identical reply is not taken for the lost one: UNCERTAIN"),
    ("lost-match-takes-any-text",
     " and stored_form(c.body) == stored_form(body)]",
     "]",
     "another text from the same account is not taken for the lost one: UNCERTAIN"),
    ("lost-and-unreadable-reads-unverified",
     'raise Stop("UNCERTAIN", "the answer to the reply was lost and the thread could not be read',
     'raise Stop("UNVERIFIED", "the answer to the reply was lost and the thread could not be read',
     "a lost answer and a thread that cannot be read: UNCERTAIN"),
    ("no-read-back",
     "    read_back(forge, new_id, parent, body)\n",
     "",
     "an untouched thread: the stored reply is read back by its id"),
    ("parent-unchecked",
     ' or data.get("in_reply_to_id") != parent:',
     ":",
     "a reply stored under another comment: READBACK-DIFFERS"),
    ("stored-text-unchecked",
     "    if stored_form(stored) != stored_form(body):",
     "    if False:",
     "a stored text that differs: READBACK-DIFFERS"),
    ("exact-bytes-demanded",
     '    return text.replace("\\r\\n", "\\n").rstrip()',
     "    return text",
     "a forge that rewrites line endings and trailing blank lines: POSTED"),
    ("posted-fact-lost-on-a-failed-read",
     '"the reply was posted as comment %d but could not be read back: %s"',
     '"comment %d: %s"',
     "a posted reply that cannot be read back: the status says it was posted"),
    ("crossing-comment-ignored",
     "    if crossed or moved:",
     "    if moved:",
     "a comment that lands while the reply is sent: POSTED-CROSSED"),
    ("crossing-resolution-ignored",
     "    if crossed or moved:",
     "    if crossed:",
     "a thread resolved while the reply is sent: POSTED-CROSSED"),
    ("own-reply-counted-as-crossing",
     " and c.id != new_id]",
     "]",
     "an untouched thread: POSTED"),
    ("unlisted-thread-reads-posted",
     'return "POSTED-CROSSED", "%s, but the thread could not be listed again',
     'return "POSTED", "%s, but the thread could not be listed again',
     "a listing that fails after the reply is read back: POSTED-CROSSED"),
    ("listed-order-taken-for-publication-order",
     "key=lambda c: c.published)",
     "key=lambda c: 0)",
     "a draft submitted after the comment you read: NEW-REPLY"),
    ("draft-ignored",
     '    if drafts:\n        raise Stop',
     '    if False:\n        raise Stop',
     "an unsubmitted draft on the thread: DRAFT-ON-THREAD"),
    ("send-line-says-nothing",
     'with no status line after this, %s" % (parent, IN_FLIGHT))',
     '%s" % (parent, ""))',
     "a run cut off during the send: it had said not to rerun at once"),
    ("lost-answer-says-rerun",
     'the thread does not show it; %s" % IN_FLIGHT)',
     'the thread does not show it; %s" % "run again")',
     "a reply not found after a lost answer: the status says not to rerun at once"),
    ("closed-pipe-raises",
     '        print(text)\n    except OSError:',
     '        print(text)\n    except ZeroDivisionError:',
     "a reader gone after the send: the reply is still read back"),
    ("unread-run-posts-anyway",
     '    print("thread %s on %s',
     '    say("thread %s on %s',
     "nobody reading before the send: nothing is posted"),
    ("unheard-run-exits-zero",
     "    return 1 if unheard else code",
     "    return code",
     "a reader gone after the send: a plain failure, no traceback"),
    ("output-held-in-a-buffer",
     'line_buffering=True',
     'line_buffering=False',
     "a run cut off during the read-back: it had said the reply was sent"),
    ("long-path-truncated",
     r'''re.sub(r"[\t\n\u2028\u2029]", " ", printable(thread.where))''',
     "watch.one_line(thread.where)",
     "a long file path keeps its name and line"),
    ("path-printed-raw",
     r'''re.sub(r"[\t\n\u2028\u2029]", " ", printable(thread.where))''',
     "thread.where",
     "a file path with a newline stays on one line"),
    ("diff-unquoted",
     '"in place" % new_id, quoted(diff))',
     '"in place" % new_id, diff)',
     "a stored text that differs: the difference is shown, quoted"),
    ("status-line-unsanitised",
     '" ".join(printable(message).split())',
     '" ".join(message.split())',
     "a refused reply: no terminal escape from the forge's message"),
    ("body-line-unprefixed",
     'return "\\n".join("  | " + line for line',
     'return "\\n".join(line for line',
     "every line of a comment's text is prefixed"),
    ("escape-printed",
     '"  | " + line for line in printable(text).splitlines()',
     '"  | " + line for line in text.splitlines()',
     "a terminal escape in a comment is not printed"),
    ("seen-optional",
     "    if args.seen is None:",
     "    if False:",
     "no --seen: a usage error"),
    ("zero-timeout-allowed",
     "    if not 1 <= args.timeout <= 3600:",
     "    if False:",
     "a timeout of zero: a usage error"),
    ("huge-timeout-allowed",
     "<= args.timeout <= 3600:",
     "<= args.timeout:",
     "a timeout past an hour: a usage error"),
    ("path-spacing-folded",
     r'''re.sub(r"[\t\n\u2028\u2029]", " ", printable(thread.where))''',
     '" ".join(printable(thread.where).split())',
     "a file path keeps its spacing"),
    ("www-url-refused",
     r'''    args.request = re.sub(r"^(https?://)www\.(?=github\.com/)", r"\1", args.request.strip(), flags=re.I)''',
     "    pass",
     "a www.github.com request URL: POSTED"),
    ("unread-origin-called-another-forge",
     "            if args.request.isdigit():",
     "            if False:",
     "an origin under a host alias: --repo is named as the way on"),
    ("missing-git-crashes",
     '''    except OSError as e:\n        raise Stop("BAD-REQUEST", "origin''',
     '''    except ValueError as e:\n        raise Stop("BAD-REQUEST", "origin''',
     "a number alone with no git to ask: BAD-REQUEST"),
    ("nothing-posted-unsaid",
     '"%s; nothing was posted" % stop.message',
     "stop.message",
     "a listing that fails: the status says nothing was posted"),
    ("client-error-raw",
     '" ".join(printable(reply.describe()).split())[:300]',
     "reply.describe()",
     "a client error after the send: its text is folded into a line of the script's own"),
    ("client-error-unfolded",
     '" ".join(printable(reply.describe()).split())[:300]',
     "printable(reply.describe())[:300]",
     "a client error after the send: its text is folded into a line of the script's own"),
    ("stdout-left-nonblocking",
     "        os.set_blocking(sys.stdout.fileno(), True)",
     "        pass",
     "a slow reader on a non-blocking pipe still gets the status line"),
    ("blocking-mode-required",
     "    except (AttributeError, OSError):",
     "    except AttributeError:",
     "a stdout whose blocking mode cannot be set: DRY-RUN"),
    ("output-in-the-system-encoding",
     'encoding="utf-8", errors="replace", line_buffering=True',
     'errors="replace", line_buffering=True',
     "a comment the console's encoding cannot spell is printed as written"),
    ("closed-stdout-crashes",
     "    if sys.stdout is None:",
     "    if False:",
     "a closed stdout: nothing is posted, and it says so without a traceback"),
]


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def run_suite(script, scratch, names=()):
    env = {"PATH": "/usr/bin:/bin:" + os.path.dirname(sys.executable),
           "HOME": os.path.join(scratch, "home"), "TMPDIR": os.path.join(scratch, "tmp"),
           "REPLY_THREAD_SCRIPT": script}
    proc = subprocess.run([sys.executable, SUITE] + list(names), capture_output=True, env=env, timeout=900)
    return proc.stdout.decode("utf-8", "replace")


def verdicts(output):
    return {m.group(2): m.group(1) for m in (re.match(r"(PASS|FAIL) (.*)", line) for line in output.splitlines()) if m}


def main(argv):
    wanted = argv or None
    unknown = [n for n in (wanted or []) if n not in {m[0] for m in MUTATIONS}]
    if unknown:
        print("unknown mutation: %s" % unknown[0])
        return 2
    original = sha(SCRIPT)
    scratch = tempfile.mkdtemp(prefix="mutate-reply-thread-")
    for d in ("home", "tmp", "skills/addressing-review-feedback", "skills/review-pr"):
        os.makedirs(os.path.join(scratch, d))
    for folder, source in SIBLINGS:
        shutil.copy(source, os.path.join(scratch, "skills", folder, os.path.basename(source)))
    copy = os.path.join(scratch, "skills", "addressing-review-feedback", "reply-thread.py")
    shutil.copy(SCRIPT, copy)
    survivors, mislabelled, killed = [], [], 0
    try:
        base = verdicts(run_suite(copy, scratch))
        bad = [label for label, v in base.items() if v == "FAIL"]
        if bad or not base:
            print("the unmutated suite is not green: %s" % (bad[:3] or "no output"))
            return 1
        print("baseline: %d assertions, all PASS" % len(base))
        tests = {}
        import test_reply_thread as suite  # the test names, to learn which test holds each assertion
        for name, _ in suite.TESTS + [("vocabulary", None)]:
            for label in verdicts(run_suite(copy, scratch, [name])):
                tests.setdefault(label, name)
        for name, find, replace, target in MUTATIONS:
            if wanted and name not in wanted:
                continue
            with open(SCRIPT, encoding="utf-8") as f:
                text = f.read()
            if text.count(find) != 1:
                print("BAD-MUTATION %s: its text appears %d times" % (name, text.count(find)))
                mislabelled.append(name)
                continue
            if target not in tests:
                print("BAD-MUTATION %s: no baseline assertion is labelled %r" % (name, target))
                mislabelled.append(name)
                continue
            with open(copy, "w", encoding="utf-8") as f:
                f.write(text.replace(find, replace))
            got = verdicts(run_suite(copy, scratch, [tests[target]]))
            if got.get(target) == "FAIL":
                killed += 1
                print("KILLED   %s" % name, flush=True)
            else:
                survivors.append(name)
                print("SURVIVED %s (%s: %s)" % (name, tests[target], got.get(target, "not run")), flush=True)
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    if sha(SCRIPT) != original:
        print("the script itself changed during the sweep")
        return 1
    print("%d killed, %d survived, %d bad" % (killed, len(survivors), len(mislabelled)))
    return 1 if survivors or mislabelled else 0


if __name__ == "__main__":
    sys.path.insert(0, HERE)
    sys.dont_write_bytecode = True
    sys.exit(main(sys.argv[1:]))
