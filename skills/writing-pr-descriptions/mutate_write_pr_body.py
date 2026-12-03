#!/usr/bin/env python3
"""Mutation harness for write-pr-body.py.

    python3 mutate_write_pr_body.py            # every mutation
    python3 mutate_write_pr_body.py NAME ...   # the named ones

Each mutation is applied to a copy of the script in a scratch folder, never to
the script itself: the suite reads the copy through WRITE_PR_BODY_SCRIPT, with a
scratch HOME and state folder, so a stopped sweep leaves nothing behind and the
script's own bytes are checked unchanged at the end. The unmutated copy runs the
whole suite first; the mutation counts as killed only when the named assertion
fails on it. Each verdict is printed as it is reached.
"""

import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "write-pr-body.py")
SUITE = os.path.join(HERE, "test_write_pr_body.py")

NO_WRITE = ": no write reached the stand-in"

# (name, text to find, replacement, target assertion)
MUTATIONS = [
    ("vocab-entry-dropped",
     '"READBACK-DIFFERS", "PHRASE-CHECK-FAILED",',
     '"READBACK-DIFFERS",',
     "the status vocabulary matches the expected list"),
    ("forge-check-dropped",
     "    if not REPO.fullmatch(args.repo):",
     "    if False:",
     "an unsupported forge: the client is never called"),
    ("empty-file-passes",
     "    if not sent.strip():",
     "    if False:",
     "an empty body file: stops EMPTY-FILE"),
    ("usage-check-dropped",
     "    if not (args.new_phrase or args.removed_phrase):",
     "    if False:",
     "no phrase named: a usage error, nothing called"),
    ("blank-drop-allowed",
     "        if any(not value.strip() for value in values):",
     "        if False:",
     "a blank --drop: a usage error, nothing called"),
    ("carried-text-owned",
     "        out += [c] * min(n, max(0, n - live_before[c]) + min(had[c], live_before[c]))",
     "        out += [c] * n",
     "a block an earlier write only carried, left out of a later file: stops FOREIGN-TEXT"),
    ("previous-own-forgotten",
     "+ min(had[c], live_before[c]))",
     ")",
     "a block this script wrote, carried through a second write, may still be rewritten away"),
    ("merged-block-owned",
     "        if any(x != c and contained(x, c) for x in carried_in):",
     "        if False:",
     "the bot's line after it was merged into a block the script wrote: stops FOREIGN-TEXT"),
    ("owned-copy-covers-every-copy",
     "            own_left[c] -= 1",
     "            pass",
     "a bot's copy of a block the script also wrote: stops FOREIGN-TEXT"),
    ("file-block-covers-every-copy",
     "            used[found] = True\n",
     "            pass\n",
     "two identical live blocks where the file carries one: stops FOREIGN-TEXT"),
    ("record-flattened-to-a-set",
     '        return (written, own), ""',
     '        return (written, set(own)), ""',
     "two identical short blocks the script wrote may both go"),
    ("upload-title-ignored",
     'return m.group(1) + "(\\0" + (m.group(3) or "") + ")"',
     'return m.group(1) + "(\\0)"',
     "an image whose title the forge changed is not taken as the script's own"),
    ("upload-host-by-suffix",
     "(?:private-)?user-images\\.githubusercontent",
     "[\\w.-]*githubusercontent",
     "a change to a raw host alone is not called stale: written"),
    ("local-test-includes-root-relative",
     '    return ":" not in url and not url.startswith("/")',
     '    return ":" not in url',
     "a change to a root-relative alone is not called stale: written"),
    ("read-back-forgives-a-swapped-upload",
     "all(a == b or (uploaded(b) and attached(a))",
     "all(a == b or uploaded(b)",
     "an upload swapped between the write and its read-back: stops READBACK-DIFFERS"),
    ("read-back-forgives-an-unattached-reference",
     "(uploaded(b) and attached(a))",
     "(uploaded(b) and local(a))",
     "a reference nothing attaches, an upload by the read-back: stops READBACK-DIFFERS"),
    ("claim-forgives-an-unattached-reference",
     "any(rewritten(f, c, attached) for f in group)",
     "any(rewritten(f, c, lambda a: True) for f in group)",
     "an upload standing where nothing was attached is not taken as the script's own: stops FOREIGN-TEXT"),
    ("read-back-ignores-addresses",
     "    if not rewritten(raw(sent), raw(stored), attachment_test(attachments, body_file)):",
     "    if skeleton(raw(sent))[0] != skeleton(raw(stored))[0]:",
     "a badge address the forge altered: stops READBACK-DIFFERS"),
    ("every-image-address-opaque",
     "    return local(url) or uploaded(url)",
     "    return True",
     "a change to a badge alone is not called stale: written"),
    ("html-image-always-opaque",
     "if opaque(m.group(3)) else m.group(0), text)",
     "if True else m.group(0), text)",
     "a change to a html badge alone is not called stale: written"),
    ("upload-address-not-opaque",
     "    return local(url) or uploaded(url)",
     "    return local(url)",
     "an unchanged file with a Markdown image the write uploaded: stops STALE-FILE"),
    ("local-reference-not-opaque",
     "    return local(url) or uploaded(url)",
     "    return uploaded(url)",
     "an unchanged file with a Markdown image the write uploaded: stops STALE-FILE"),
    ("markdown-image-not-blinded",
     '    text = MD_IMAGE.sub(lambda m: m.group(1) + "(<image>" + (m.group(3) or "") + ")" if opaque(m.group(2))\n'
     "                        else m.group(0), text)\n",
     "",
     "an unchanged file with a Markdown image the write uploaded: stops STALE-FILE"),
    ("html-image-not-blinded",
     "    return HTML_IMAGE_SRC.sub(\n"
     '        lambda m: m.group(1) + m.group(2) + "<image>" + m.group(2) if opaque(m.group(3)) else m.group(0), text)',
     "    return text",
     "an unchanged file with an img tag the write uploaded: stops STALE-FILE"),
    ("record-not-saved",
     "        save_record(path, args.repo, args.request, stored, mine)\n",
     "        pass\n",
     "a first write: the record is saved"),
    ("record-dropped-after-failed-readback",
     "    except Stop:\n        remember(path, args, live, stored, own, sent)\n        raise",
     "    except Stop:\n        raise",
     "a read-back that differs: the body now live is kept as the record"),
    ("failed-readback-owns-everything",
     "        mine = accounted_for(mine, sent, stored, attachment_test(args.attach, args.file))\n",
     "        pass\n",
     "the retry after it, from a file that lacks the person's edit: stops FOREIGN-TEXT"),
    ("attachment-reference-by-substring",
     "if reference in image_urls(stored) and",
     "if reference in raw(stored) and",
     "an attachment's name left in prose or a code span is not a local reference"),
    ("attachment-reference-unchecked",
     "        if reference in image_urls(stored) and names_attachment(reference, body_file, files):",
     "        if False:",
     'an attachment the forge left as a local reference: stops READBACK-DIFFERS'),
    ("loose-images-unnamed",
     "    if loose:",
     "    if False:",
     "a local image with no attachment is named before the write"),
    ("drops-listed-after-the-readback",
     '    list_dropped("dropped on purpose", dropped)\n',
     "",
     'a write that landed and failed its read-back still lists what it dropped'),
    ("record-identity-unchecked",
     '        if data["repo"].lower() != repo.lower() or data["request"] != request:',
     "        if False:",
     "a record copied under another request's name is not trusted"),
    ("record-repo-case-sensitive",
     '        if data["repo"].lower() != repo.lower() or data["request"] != request:',
     '        if data["repo"] != repo or data["request"] != request:',
     "the same repository spelled in another case keeps its record"),
    ("drops-not-listed",
     '        print("%s: %s%s" % (verb, lines[0][:70], " (%d lines)" % len(lines) if len(lines) > 1 else ""))',
     "        pass",
     "dropped blocks are listed before the status"),
    ("dry-run-drops-not-listed",
     '        list_dropped("would drop", dropped)\n',
     "",
     "--dry-run lists what it would drop"),
    ("multiline-drop-length-unsaid",
     '" (%d lines)" % len(lines) if len(lines) > 1 else ""',
     '""',
     "--dry-run lists what it would drop"),
    ("recheck-before-write-dropped",
     "    if raw(live_body(args.repo, args.request, args.timeout)) != raw(live):",
     "    if False:",
     "a body that changes between the check and the write: stops LIVE-MOVED"),
    ("readback-failure-says-written",
     '"the write was sent and may have landed, but reading it back failed: "',
     '"reading it back failed: "',
     "a read-back that cannot be read says the write may have landed"),
    ("missing-body-key-read-as-empty",
     '        body = json.loads(out)["body"]',
     '        body = json.loads(out).get("body")',
     "an answer with no body key: stops READ-FAILED"),
    ("multiline-status-kept",
     '    print("%s %s" % (status, " ".join(message.split())))',
     '    print("%s %s" % (status, message))',
     "a client error of three lines: the status is still the last line"),
    ("containment-by-substring",
     "if lines[at:at + len(wanted)] == wanted and",
     "if all(w in line for w, line in zip(wanted, lines[at:])) and",
     "a long live line that is only the start of a file line: stops FOREIGN-TEXT"),
    ("repo-matched-by-prefix",
     "    if not REPO.fullmatch(args.repo):",
     "    if not REPO.match(args.repo):",
     "a repository name with a trailing newline: stops UNSUPPORTED-FORGE"),
    ("stale-ignores-live-drift",
     "comparable(sent) == comparable(last) == comparable(live)",
     "comparable(sent) == comparable(last)",
     "an unchanged file over a body that was replaced is not called stale"),
    ("output-encoding-strict",
     '    sys.stdout.reconfigure(errors="replace")',
     "    pass",
     "a live body that cannot be printed whole still ends in its status"),
    ("stale-check-dropped",
     "    if last is not None and comparable(sent) == comparable(last) == comparable(live):",
     "    if False:",
     "a file identical to the last write, a change claimed: stops STALE-FILE"),
    ("stale-compared-raw",
     "comparable(sent) == comparable(last)",
     "sent == last",
     "the same file with other line endings: stops STALE-FILE"),
    ("new-phrase-in-file-dropped",
     "        if phrase not in file_raw:",
     "        if False:",
     "a changed file that lacks the claimed phrase: stops PHRASE-NOT-IN-FILE"),
    ("removed-phrase-in-file-dropped",
     "        if phrase in file_raw:",
     "        if False:",
     "a removed phrase the file still carries: stops PHRASE-NOT-IN-FILE"),
    ("new-phrase-already-live-dropped",
     "        if phrase in live_raw:",
     "        if False:",
     "a new phrase the live body already carries: stops PHRASE-NOT-NEW"),
    ("removed-phrase-not-live-dropped",
     "        if phrase not in live_raw:",
     "        if False:",
     "a removed phrase the live body never carried: stops PHRASE-NOT-NEW"),
    ("foreign-check-dropped",
     "    if left:",
     "    if False:",
     "a first write over text the file does not carry: stops FOREIGN-TEXT"),
    ("own-blocks-not-exempt",
     "        if own_left[c] > 0:",
     "        if False:",
     "a block this script wrote may be rewritten away without --drop"),
    ("short-block-matched-by-substring",
     "        elif len(c) > SHORT_BLOCK:",
     "        elif True:",
     "a short live block is carried only as a whole block"),
    ("long-block-substring-dropped",
     "        elif len(c) > SHORT_BLOCK:",
     "        elif False:",
     "a long live block folded into a longer block is carried"),
    ("record-key-ignores-request",
     'return os.path.join(state_dir(), "%s__%d.json" % (repo.lower().replace("/", "__"), request))',
     'return os.path.join(state_dir(), "%s.json" % repo.lower().replace("/", "__"))',
     "two requests keep two records"),
    ("fence-ignored",
     "        if not line.strip() and not code:",
     "        if not line.strip():",
     "a bot's section: the whole fenced block is printed, blank line inside it"),
    ("crlf-not-normalised",
     '.replace("\\r\\n", "\\n").replace("\\r", "\\n")',
     '.replace("\\r", "\\n")',
     "line endings and trailing spaces do not make a block foreign"),
    ("trailing-space-kept",
     "return [line.rstrip() for line in",
     "return [line for line in",
     "line endings and trailing spaces do not make a block foreign"),
    ("drop-naming-nothing-allowed",
     "        if not hit and not any(phrase in raw(b) for b in foreign):",
     "        if False:",
     "--drop that matches nothing the file would erase: stops DROP-MATCHES-NOTHING"),
    ("drop-covers-every-block",
     "        left = [b for b in left if b not in hit]",
     "        left = []",
     "--drop covering one of two foreign blocks: stops FOREIGN-TEXT"),
    ("dry-run-writes",
     "    if args.dry_run:",
     "    if False:",
     "--dry-run: nothing is written and no record kept"),
    ("readback-comparison-dropped",
     "    if not rewritten(raw(sent), raw(stored), attachment_test(attachments, body_file)):\n",
     "    if False:\n",
     "a write the forge reported done and did not store: stops READBACK-DIFFERS"),
    ("readback-compared-raw",
     "    if not rewritten(raw(sent), raw(stored), attachment_test(attachments, body_file)):",
     "    if sent != stored:",
     "a trailing newline the forge appended: written"),
    ("readback-image-not-blinded",
     '    return image_blind("\\n".join(lines_of(text))).strip("\\n")',
     '    return "\\n".join(lines_of(text)).strip("\\n")',
     "an unchanged file with a Markdown image the write uploaded: stops STALE-FILE"),
    ("new-phrase-readback-dropped",
     "        if phrase not in stored_raw:",
     "        if False:",
     "a new phrase that was the rewritten reference: stops PHRASE-CHECK-FAILED"),
    ("removed-phrase-readback-dropped",
     "        if phrase in stored_raw:",
     "        if False:",
     "a removed phrase that the comparison cannot see still in the stored body: stops PHRASE-CHECK-FAILED"),
    ("upload-path-escape-allowed",
     '    return UPLOAD.fullmatch(url) is not None and "/../" not in url',
     "    return UPLOAD.fullmatch(url) is not None",
     "a change to a dot-segment upload alone is not called stale: written"),
    ("image-parentheses-split",
     "((?:[^()\\s]|\\([^()\\s]*\\))*)",
     "([^)\\s]*)",
     "a file name with parentheses is one image reference"),
    ("html-data-src-read",
     "(<img\\b[^>]*?\\ssrc=)",
     "(<img\\b[^>]*?\\bsrc=)",
     "an img tag's src is the attribute that is rewritten, not data-src"),
    ("state-folder-override-ignored",
     '    explicit = os.environ.get("PR_BODY_WRITE_STATE")',
     "    explicit = None",
     "a first write: the record is saved"),
    ("prompts-allowed",
     'GH_PROMPT_DISABLED="1", ',
     "",
     "a first write: the client is told never to prompt"),
    ("forced-colour-kept",
     'if k not in ("CLICOLOR_FORCE", "GH_FORCE_TTY")},',
     "if True},",
     "a forced colour in the environment: written"),
    ("host-not-pinned",
     ', GH_HOST="github.com")',
     ")",
     "a client configured for another host only: written"),
    ("unreadable-record-fatal",
     "    except (OSError, ValueError, KeyError, TypeError) as e:",
     "    except OSError as e:",
     "an unreadable record is read as no record, and says so"),
    ("attachments-not-passed",
     '        argv += ["--attach", item]',
     "        pass",
     "an attached image: the attach flag reached the client"),
    ("write-failure-ignored",
     "    if proc.returncode != 0:",
     "    if False:",
     "a write the client refuses: stops WRITE-FAILED"),
    ("local-reference-carries-an-upload",
     "        elif len(c) > SHORT_BLOCK:\n",
     "        elif any(rewritten(f, c, lambda a: True) for f in file_blocks):\n            pass\n        elif len(c) > SHORT_BLOCK:\n",
     "a reviewer's upload where the file adds its own image under the same alt text: stops FOREIGN-TEXT"),
    ("other-host-allowed",
     '    if host.lower() != "github.com":',
     "    if False:",
     "GH_HOST naming another host: stops UNSUPPORTED-FORGE"),
    ("long-block-copy-uncounted",
     "            taken[at:at + len(wanted)] = [True] * len(wanted)\n",
     "            pass\n",
     "two copies of a long live block where the file folds one into another block: stops FOREIGN-TEXT"),
    ("place-checked-by-its-first-line",
     "not any(taken[at:at + len(wanted)])",
     "not taken[at]",
     "two long live blocks whose only places share a line: stops FOREIGN-TEXT"),
    ("places-given-in-live-order",
     "sorted(longer, key=lambda i: -len(raw(unmatched[i]).split(\"\\n\")))",
     "longer",
     "a shorter block leaves the longer one its place: written"),
    ("attachment-opened-beside-the-body",
     "    return {os.path.abspath(attached_path(item)) for item in attachments}",
     "    return {attached_path(item) for item in attachments}",
     'an attachment spelled without ./ that stays local: stops READBACK-DIFFERS'),
    ("reference-not-read-from-the-working-directory",
     " or os.path.abspath(name) in files\n",
     "\n",
     'an attachment found from the working directory that stays local: stops READBACK-DIFFERS'),
    ("percent-encoding-unread",
     "for name in (bare, plain, urllib.parse.unquote(bare), urllib.parse.unquote(plain)))",
     "for name in (bare, plain))",
     'a percent-encoded attachment that stays local: stops READBACK-DIFFERS'),
    ("fenced-example-named",
     "image_urls(prose)",
     "image_urls(sent)",
     "a reference inside a fenced example is not named as unattached"),
    ("empty-address-named",
     "if u and local(u) and not",
     "if local(u) and not",
     'an empty image address is not named as unattached'),
    ("failed-write-drops-unlisted",
     '        list_dropped("dropped, if the write landed", dropped)\n',
     "",
     'a write that exits non-zero after storing lists what it may have dropped'),
    ("failed-write-not-recorded",
     "        record_what_landed(path, args, live, own, sent)\n",
     "",
     "after a write that landed and exited non-zero, its text is this script's"),
    ("refused-write-recorded",
     "    if raw(stored) != raw(live):\n        remember(",
     "    if True:\n        remember(",
     'a write the client refused outright keeps no record'),
    ("own-uploads-not-taken",
     "            kept += uploads\n",
     "            pass\n",
     "after a failed read-back, the script's own uploaded image is still its own"),
    ("ambiguous-uploads-taken",
     "        if len(uploads) <= len(group):",
     "        if True:",
     "a reviewer's image that landed beside the script's own is not taken as its own"),
    ("record-request-untyped",
     'type(data["request"]) is not int or ',
     "",
     'a record whose request is not a number is not trusted: stops FOREIGN-TEXT'),
    ("verbatim-match-skipped-for-owned",
     "        if found is None:\n            unmatched.append(block)",
     "        if found is None or raw(block) in own:\n            unmatched.append(block)",
     "a short block the script wrote, live twice and carried once by the file: written"),
    ("blinded-title-dropped",
     '"(<image>" + (m.group(3) or "") + ")"',
     '"(<image>)"',
     "a change to a title alone is not called stale: written"),
    ("client-timeout-uncaught",
     "    except subprocess.TimeoutExpired:\n        raise Stop(what[0]",
     "    except KeyError:\n        raise Stop(what[0]",
     "a client that gives no answer in time: stops READ-FAILED"),
    ("client-start-failure-uncaught",
     "    except OSError as e:\n        raise Stop(what[0]",
     "    except KeyError as e:\n        raise Stop(what[0]",
     "a client that cannot be started: stops READ-FAILED"),
    ("record-save-failure-uncaught",
     '    except OSError as e:\n        print("the record was not saved',
     '    except KeyError as e:\n        print("the record was not saved',
     "a record that cannot be saved: written, and says so"),
    ("failed-reread-fatal",
     "    except Stop:\n        return\n",
     "    except KeyError:\n        return\n",
     "a failed write whose re-read fails too: stops WRITE-FAILED"),
    ("attachments-not-opened",
     "    check_attachments(args.attach)\n",
     "",
     "--dry-run with an --attach naming no file: stops BAD-ATTACHMENT"),
    ("info-string-closes-a-fence",
     "line.strip() == opener.group(1) and opener.group(1).startswith(fence)",
     "line.strip().startswith(fence)",
     "a drop after such a block: the paragraph it did not name is printed"),
    ("longer-closer-ignored",
     "opener.group(1).startswith(fence)",
     "opener.group(1) == fence",
     "a closing fence longer than its opener closes the block"),
    ("matched-file-block-contains-another",
     'rest = "\\n\\n".join(f for i, f in enumerate(file_blocks) if not used[i])',
     'rest = "\\n\\n".join(file_blocks)',
     "a long block whose only copy in the file belongs to another live block: stops FOREIGN-TEXT"),
    ("landed-reference-makes-room",
     "(sent_blocks - collections.Counter(raw(b) for b in blocks(stored))).items()",
     "sent_blocks.items()",
     "one of two rewritten: the reviewer's image is not taken for the script's reference: stops FOREIGN-TEXT"),
    ("sent-text-claimed-uncounted",
     "kept = list((collections.Counter(mine) & sent_blocks).elements())",
     "kept = [c for c in mine if c in sent_blocks]",
     "a copy someone added of a block the script sent is not the script's own: stops FOREIGN-TEXT"),
    ("whole-fenced-block-skipped",
     'prose = "\\n".join(line for line, code in marked_lines(sent) if not code)',
     'prose = "\\n".join(b for b in blocks(sent) if not FENCE.match(b))',
     "an image on the line after a fence is named as unattached"),
    ('attached-file-split-at-first-hash',
     '    return {os.path.abspath(attached_path(item)) for item in attachments}',
     '    return {os.path.abspath(item.partition("#")[0]) for item in attachments}',
     "a # in the attached file's name: written"),
    ('attachment-check-split-at-first-hash',
     '        name = attached_path(item)\n',
     '        name = item.partition("#")[0]\n',
     "a # in the attached file's name: written"),
    ('angle-brackets-kept',
     '    bare = reference[1:-1] if reference[:1] == "<" and reference[-1:] == ">" else reference\n',
     '    bare = reference\n',
     'a reference in angle brackets: written'),
    ('backslash-escapes-kept',
     '    plain = ESCAPED.sub(r"\\1", bare)\n',
     '    plain = bare\n',
     'a backslash-escaped reference: written'),
]


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def run_suite(script, scratch, names=()):
    env = {"PATH": "/usr/bin:/bin:" + os.path.dirname(sys.executable),
           "HOME": os.path.join(scratch, "home"), "XDG_STATE_HOME": os.path.join(scratch, "state"),
           "TMPDIR": os.path.join(scratch, "tmp"), "WRITE_PR_BODY_SCRIPT": script}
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
    scratch = tempfile.mkdtemp(prefix="mutate-write-pr-body-")
    for d in ("home", "state", "tmp"):
        os.makedirs(os.path.join(scratch, d))
    copy = os.path.join(scratch, "write-pr-body.py")
    shutil.copy(SCRIPT, copy)
    survivors, mislabelled, killed = [], [], 0
    try:
        baseline = run_suite(copy, scratch)
        base = verdicts(baseline)
        bad = [label for label, v in base.items() if v == "FAIL"]
        if bad or not base:
            print("the unmutated suite is not green: %s" % (bad[:3] or "no output"))
            return 1
        print("baseline: %d assertions, all PASS" % len(base))
        tests = {}
        import test_write_pr_body as suite  # the test names, to learn which test holds each assertion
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
    sys.exit(main(sys.argv[1:]))
