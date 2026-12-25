#!/usr/bin/env python3
"""Write a pull request's description from a local file without losing what others added.

    write-pr-body.py --repo OWNER/REPO --request N --file BODY.md
                     (--new-phrase TEXT | --removed-phrase TEXT) ...
                     [--drop TEXT ...] [--attach FILE#ALT ...] [--dry-run] [--timeout N]
    write-pr-body.py --print-status-vocab

GitHub on github.com, through the `gh` client. The write replaces the live body
whole, so the command fetches the live body at the moment of the write and
refuses where the file would erase a block, as the script cuts the body, that
the script did not put there itself, unless --drop names it; a --drop that takes a
block with a blank line inside must name each of its pieces the file does not carry.
MAINTAINING.md lists under "What it does not cover" where another party's text can
still go: where the forge shows text apart with no blank line between, and where a
block or copy the script holds as its own carries someone else's text.
Once its arguments parse, the last line printed is `STATUS message`; exit 0 only for WRITTEN and DRY-RUN.
"""

import argparse
import collections
import difflib
import hashlib
import json
import os
import re
import string
import subprocess
import sys
import time
import urllib.parse

STATUSES = (
    "WRITTEN", "DRY-RUN",
    "UNSUPPORTED-FORGE", "EMPTY-FILE", "BAD-ATTACHMENT", "READ-FAILED", "WRITE-FAILED",
    "STALE-FILE", "PHRASE-NOT-IN-FILE", "PHRASE-NOT-NEW",
    "FOREIGN-TEXT", "DROP-MATCHES-NOTHING", "LIVE-MOVED",
    "READBACK-DIFFERS", "PHRASE-CHECK-FAILED",
)

REPO = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+")
FENCE = re.compile(r"^\s{0,3}(`{3,}|~{3,})")
MD_IMAGE = re.compile(r'(!\[[^\]]*\])\(((?:[^()\s]|\([^()\s]*\))*)(\s+"[^"]*")?\)')
HTML_IMAGE_SRC = re.compile(r'(<img\b[^>]*?\ssrc=)(["\'])([^"\']*)\2', re.IGNORECASE)
UPLOAD = re.compile(r"https://(github\.com/user-attachments/[\w./-]+"
                    r"|(?:private-)?user-images\.githubusercontent\.com/[\w./%-]*)", re.IGNORECASE)
ESCAPED = re.compile(r"\\([%s])" % re.escape(string.punctuation))
SHORT_BLOCK = 40
RECORD_VERSION = 2
# A forced colour turns gh's answer into escape sequences despite NO_COLOR, and with no GH_HOST gh
# takes the host its configuration holds, which need not be github.com.
CHILD_ENV = dict({k: v for k, v in os.environ.items() if k not in ("CLICOLOR_FORCE", "GH_FORCE_TTY")},
                 GH_PROMPT_DISABLED="1", GH_NO_UPDATE_NOTIFIER="1", NO_COLOR="1", GH_HOST="github.com")


class Stop(Exception):
    def __init__(self, status, message, detail=""):
        super().__init__(message)
        self.status = status
        self.message = message
        self.detail = detail


# --- reading text the way the comparison needs it ----------------------------


def lines_of(text):
    return [line.rstrip() for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n")]


def marked_lines(text):
    """Each line, and whether it is part of a fenced code block, the two fence lines among them. A
    block closes on a fence of its opener's character, at least as long, with nothing after it."""
    fence = None
    for line in lines_of(text):
        opener = FENCE.match(line)
        code = fence is not None or opener is not None
        if fence is None and opener:
            fence = opener.group(1)[0] * len(opener.group(1))
        elif fence is not None and opener and line.strip() == opener.group(1) and opener.group(1).startswith(fence):
            fence = None
        yield line, code


def blocks(text):
    """Blank-line-separated blocks; a fenced code block is one block whatever it holds."""
    out, current = [], []
    for line, code in marked_lines(text):
        if not line.strip() and not code:
            if current:
                out.append("\n".join(current))
            current = []
        else:
            current.append(line)
    if current:
        out.append("\n".join(current))
    return out


def pieces(text):
    """The text cut at every blank line, no fence read: where the fence reading parts from the
    forge's, a blank line still ends a piece."""
    out, current = [], []
    for line in lines_of(text):
        if line.strip():
            current.append(line)
        elif current:
            out.append("\n".join(current))
            current = []
    if current:
        out.append("\n".join(current))
    return out


def local(url):
    return ":" not in url and not url.startswith("/")


def uploaded(url):
    return UPLOAD.fullmatch(url) is not None and "/../" not in url


def opaque(url):
    """A local path or a forge upload address: the two ends of the rewrite a write's attachment causes."""
    return local(url) or uploaded(url)


def image_blind(text):
    """An attached image's reference is rewritten to its upload address by the forge; any other
    image address, a bot's badge among them, stays in the text it is compared as."""
    text = MD_IMAGE.sub(lambda m: m.group(1) + "(<image>" + (m.group(3) or "") + ")" if opaque(m.group(2))
                        else m.group(0), text)
    return HTML_IMAGE_SRC.sub(
        lambda m: m.group(1) + m.group(2) + "<image>" + m.group(2) if opaque(m.group(3)) else m.group(0), text)


def image_urls(text):
    return [m.group(2) for m in MD_IMAGE.finditer(text)] + [m.group(3) for m in HTML_IMAGE_SRC.finditer(text)]


def attached_path(item):
    """The file one --attach value names, split from its alt text as the client splits it: the whole
    value where that exists, else the longest part before a # that does, else all before the last #."""
    if os.path.exists(item):
        return item
    cuts = [i for i, c in enumerate(item) if c == "#" and i > 0]
    return next((item[:i] for i in reversed(cuts) if os.path.exists(item[:i])), item[:cuts[-1]] if cuts else item)


def attached_files(attachments):
    """The files --attach names, as the client opens them: from the working directory."""
    return {os.path.abspath(attached_path(item)) for item in attachments}


def names_attachment(reference, body_file, files):
    """The client's own match of a body reference: beside the body file first, then from the working
    directory, its angle brackets taken off, backslash escapes and percent-encoding read or not."""
    folder = os.path.dirname(os.path.abspath(body_file))
    bare = reference[1:-1] if reference[:1] == "<" and reference[-1:] == ">" else reference
    plain = ESCAPED.sub(r"\1", bare)
    return bool(bare) and any(os.path.abspath(os.path.join(folder, name)) in files or os.path.abspath(name) in files
                              for name in (bare, plain, urllib.parse.unquote(bare), urllib.parse.unquote(plain)))


def skeleton(text):
    """The text with each image address taken out, and the addresses in order."""
    urls = []

    def md(m):
        urls.append(m.group(2))
        return m.group(1) + "(\0" + (m.group(3) or "") + ")"

    def html(m):
        urls.append(m.group(3))
        return m.group(1) + m.group(2) + "\0" + m.group(2)

    return HTML_IMAGE_SRC.sub(html, MD_IMAGE.sub(md, text)), urls


def rewritten(file_block, live_block, attached):
    """live_block is file_block as the forge stores it: the rest identical, the same number of images,
    and an address differs only where a reference `attached` accepts became an upload."""
    (file_text, file_urls), (live_text, live_urls) = skeleton(file_block), skeleton(live_block)
    return (file_text == live_text and len(file_urls) == len(live_urls)
            and all(a == b or (uploaded(b) and attached(a)) for a, b in zip(file_urls, live_urls)))


def comparable(text):
    return image_blind("\n".join(lines_of(text))).strip("\n")


def raw(text):
    return "\n".join(lines_of(text)).strip("\n")


# --- the record of this script's own last write -------------------------------


def state_dir():
    explicit = os.environ.get("PR_BODY_WRITE_STATE")
    if explicit:
        return explicit
    base = os.environ.get("XDG_STATE_HOME") or os.path.join(os.path.expanduser("~"), ".local", "state")
    return os.path.join(base, "delivery-skills", "pr-body-write")


def record_path(repo, request):
    return os.path.join(state_dir(), "%s__%d.json" % (repo.lower().replace("/", "__"), request))


def load_record(path, repo, request):
    """What this script last stored for the request: (body, the blocks it authored, counted, whether
    a record of an earlier version had blocks set aside), or (None, none, no) with a note why not."""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        written, own = data["written"], data["own"]
        if (not isinstance(written, str) or not isinstance(data["repo"], str)
                or type(data["request"]) is not int or not isinstance(own, list) or not all(isinstance(b, str) for b in own)):
            raise ValueError("the fields are not what a record holds")
        if data["repo"].lower() != repo.lower() or data["request"] != request:
            raise ValueError("it belongs to %s#%s" % (data["repo"], data["request"]))
        old = data.get("v") != RECORD_VERSION and bool(own)
        if data.get("v") != RECORD_VERSION:
            own = []
        return (written, own, old), ""
    except FileNotFoundError:
        return (None, [], False), ""
    except (OSError, ValueError, KeyError, TypeError) as e:
        return (None, [], False), "the record %s is unreadable (%s); read as no record" % (path, e)


def own_blocks(before, stored, previous):
    """The blocks of the stored body this script authored, counted: those that were not in the live
    body before the write, and those it already owned. A block it only carried over, or merged into
    a block of its own, stays someone else's. The cut that joined pieces the forge shows apart does
    not make them new: a piece that stood in the body before is not the script's, whatever block it
    stood in and whatever block of the file took it in whole, and a block with a blank line inside
    is its own only when every piece of it is."""
    live_before = collections.Counter(raw(b) for b in blocks(before))
    had = collections.Counter(previous)
    before_pieces = collections.Counter(pieces(before))
    had_pieces = collections.Counter(p for b in previous for p in pieces(b))
    carried_in = ([c for c in live_before if had[c] < live_before[c]]
                  + [p for p in before_pieces if had_pieces[p] < before_pieces[p]])
    out = []
    for c, n in collections.Counter(raw(b) for b in blocks(stored)).items():
        if any(x != c and contained(x, c) for x in carried_in):
            continue
        parts = pieces(c)
        stood = max(live_before[c], before_pieces[c]) if len(parts) == 1 else live_before[c]
        out += [c] * min(n, max(0, n - stood) + min(had[c], stood))
    return sorted(out)


def accounted_for(mine, sent, stored, attached):
    """Of the blocks a write added, those the sent file accounts for, counted: its own text, and an
    upload standing where it holds an attached reference that did not land as sent. Where more uploads
    fit than there are such blocks, one of them is someone else's and none is taken."""
    sent_blocks = collections.Counter(raw(b) for b in blocks(sent))
    kept = list((collections.Counter(mine) & sent_blocks).elements())
    shapes = {}
    for block, n in (sent_blocks - collections.Counter(raw(b) for b in blocks(stored))).items():
        if any(attached(url) for url in image_urls(block)):
            shapes.setdefault(skeleton(block)[0], []).extend([block] * n)
    for group in shapes.values():
        uploads = [c for c in mine if c not in sent_blocks and any(rewritten(f, c, attached) for f in group)]
        if len(uploads) <= len(group):
            kept += uploads
    return sorted(kept)


def save_record(path, repo, request, written, own):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"v": RECORD_VERSION, "repo": repo, "request": request, "written": written, "own": own,
                   "at": int(time.time())}, f)
    os.replace(tmp, path)


# --- the forge ----------------------------------------------------------------


def run_gh(argv, timeout, what):
    """what is (status, phrase): the status a failure stops with and what the call was doing."""
    try:
        proc = subprocess.run(["gh"] + argv, capture_output=True, timeout=timeout, env=CHILD_ENV)
    except subprocess.TimeoutExpired:
        raise Stop(what[0], "gh gave no answer within %ds %s" % (timeout, what[1])) from None
    except OSError as e:
        raise Stop(what[0], "gh could not be started: %s" % e) from None
    if proc.returncode != 0:
        raise Stop(what[0], "gh refused %s: %s" % (what[1], proc.stderr.decode("utf-8", "replace").strip()
                                                    or "exit %d" % proc.returncode))
    return proc.stdout.decode("utf-8", "replace")


def live_body(repo, request, timeout):
    out = run_gh(["api", "repos/%s/pulls/%d" % (repo, request)], timeout,
                 ("READ-FAILED", "reading the live body"))
    try:
        body = json.loads(out)["body"]
    except (ValueError, KeyError, TypeError):
        raise Stop("READ-FAILED", "gh answered with something that is not a pull request") from None
    return body if isinstance(body, str) else ""


def send_body(repo, request, path, attachments, timeout):
    argv = ["pr", "edit", str(request), "--repo", repo, "--body-file", path]
    for item in attachments:
        argv += ["--attach", item]
    run_gh(argv, timeout, ("WRITE-FAILED", "the write (it may still have landed: read the body before retrying)"))


# --- the guarantees -----------------------------------------------------------


def contained(text, whole):
    """text sits in whole as whole lines: no prefix or suffix of a line around it."""
    return re.search(r"(?m)^" + re.escape(text) + r"$", whole) is not None


def free_place(wanted, lines, taken):
    """Where the lines of wanted first stand in lines with none of them taken, or None."""
    for at in range(len(lines) - len(wanted) + 1):
        if lines[at:at + len(wanted)] == wanted and not any(taken[at:at + len(wanted)]):
            return at
    return None


def foreign_blocks(live_blocks, file_blocks, own):
    """Live blocks the file does not carry and the script's own writes did not put there. Each file
    block and each owned copy covers one live block, so a duplicate is not carried by one copy. A
    long block may instead stand as lines of a larger file block, on lines no other live block
    stands on. An upload no record holds is carried by its own address alone: a local reference
    says nothing about whose image it would replace."""
    file_blocks = [raw(b) for b in file_blocks]
    used = [False] * len(file_blocks)
    unmatched = []
    for block in live_blocks:
        c = raw(block)
        found = next((i for i, f in enumerate(file_blocks) if not used[i] and f == c), None)
        if found is None:
            unmatched.append(block)
        else:
            used[found] = True
    rest = "\n\n".join(f for i, f in enumerate(file_blocks) if not used[i]).split("\n")
    taken = [False] * len(rest)
    own_left = collections.Counter(own)
    longer, missing = [], set()
    for i, block in enumerate(unmatched):
        c = raw(block)
        if own_left[c] > 0:
            own_left[c] -= 1
        elif len(c) > SHORT_BLOCK:
            longer.append(i)
        else:
            missing.add(i)
    # Most lines first: a shorter block placed first can sit inside the only place a longer one has.
    for i in sorted(longer, key=lambda i: -len(raw(unmatched[i]).split("\n"))):
        wanted = raw(unmatched[i]).split("\n")
        at = free_place(wanted, rest, taken)
        if at is None:
            missing.add(i)
        else:
            taken[at:at + len(wanted)] = [True] * len(wanted)
    return [unmatched[i] for i in sorted(missing)]


def counted(n, noun):
    return "%d %s%s" % (n, noun, "" if n == 1 else "s")


def check_attachments(attachments):
    for item in attachments:
        name = attached_path(item)
        try:
            with open(name, "rb"):
                pass
        except OSError as e:
            raise Stop("BAD-ATTACHMENT", "--attach names %r, which cannot be read: %s" % (name, e)) from None


def check_phrases(new, removed, file_text, live):
    file_raw, live_raw = raw(file_text), raw(live)
    for phrase in new:
        if phrase not in file_raw:
            raise Stop("PHRASE-NOT-IN-FILE", "the file does not carry the new phrase %r: the rewrite of the "
                       "file did not land, or the phrase is misnamed" % phrase)
    for phrase in removed:
        if phrase in file_raw:
            raise Stop("PHRASE-NOT-IN-FILE", "the file still carries the phrase %r that is to go" % phrase)
    for phrase in new:
        if phrase in live_raw:
            raise Stop("PHRASE-NOT-NEW", "the live body already carries %r: a read-back of it would pass "
                       "without any write, or the write already landed" % phrase)
    for phrase in removed:
        if phrase not in live_raw:
            raise Stop("PHRASE-NOT-NEW", "the live body does not carry %r: its absence after the write "
                       "would prove nothing" % phrase)


def check_drops(foreign, drops):
    """Foreign blocks the caller named as dropped on purpose leave the list, and are returned
    beside what is left; a name that matches none stops."""
    left, dropped = list(foreign), []
    for phrase in drops:
        hit = [b for b in left if phrase in raw(b)]
        if not hit and not any(phrase in raw(b) for b in foreign):
            raise Stop("DROP-MATCHES-NOTHING", "--drop %r names no text that the file would erase" % phrase)
        dropped += hit
        left = [b for b in left if b not in hit]
    return left, dropped


def unnamed_pieces(dropped, file_text, drops):
    """Pieces of the blocks a --drop took whole that the file does not carry and no --drop names. A
    block with a blank line inside is cut where the forge may cut otherwise, so naming it by one
    phrase names only the piece holding the phrase."""
    parts = [p for block in dropped for p in pieces(block)]
    return [p for p in foreign_blocks(parts, pieces(file_text), []) if not any(d in p for d in drops)]


def attachment_test(attachments, body_file):
    files = attached_files(attachments)
    return lambda reference: names_attachment(reference, body_file, files)


def verify(sent, stored, new, removed, attachments, body_file):
    files = attached_files(attachments)
    for reference in image_urls(sent):
        if reference in image_urls(stored) and names_attachment(reference, body_file, files):
            raise Stop("READBACK-DIFFERS", "the attachment %s is still a local reference in the stored body" % reference)
    if not rewritten(raw(sent), raw(stored), attachment_test(attachments, body_file)):
        before, after = comparable(sent), comparable(stored)
        if before == after:  # only an address differs, which the blinded text hides
            before, after = raw(sent), raw(stored)
        diff = "\n".join(list(difflib.unified_diff(lines_of(before), lines_of(after),
                                                   "sent", "stored", lineterm="", n=2))[:60])
        raise Stop("READBACK-DIFFERS", "the stored body is not what was sent", diff)
    stored_raw = raw(stored)
    for phrase in new:
        if phrase not in stored_raw:
            raise Stop("PHRASE-CHECK-FAILED", "the stored body lacks the new phrase %r" % phrase)
    for phrase in removed:
        if phrase in stored_raw:
            raise Stop("PHRASE-CHECK-FAILED", "the stored body still carries %r" % phrase)


def list_dropped(verb, dropped):
    for block in dropped:
        lines = raw(block).split("\n")
        print("%s: %s%s" % (verb, lines[0][:70], " (%d lines)" % len(lines) if len(lines) > 1 else ""))


def landed(stored, new, removed):
    """The stored body shows the write: it carries every new phrase and none of the removed ones."""
    text = raw(stored)
    return all(phrase in text for phrase in new) and not any(phrase in text for phrase in removed)


def remember(path, args, live, stored, own, sent=None):
    """Keep what the forge now holds as the script's last write. When the write was not confirmed
    (sent is given), a stored body that does not show it leaves the record as it was, and from one
    that does only the blocks the file accounts for are taken as authored: whatever else is live
    may be someone's edit that landed meanwhile."""
    if sent is not None and not landed(stored, args.new_phrase, args.removed_phrase):
        return
    mine = own_blocks(live, stored, own)
    if sent is not None:
        mine = accounted_for(mine, sent, stored, attachment_test(args.attach, args.file))
    try:
        save_record(path, args.repo, args.request, stored, mine)
    except OSError as e:
        print("the record was not saved (%s): the next write reads as a first write" % e)


def record_what_landed(path, args, live, own, sent):
    """A client that exits non-zero may still have stored the body, a partly failed upload does."""
    try:
        stored = live_body(args.repo, args.request, args.timeout)
    except Stop:
        return
    remember(path, args, live, stored, own, sent)


def run(args):
    if not REPO.fullmatch(args.repo):
        raise Stop("UNSUPPORTED-FORGE", "only OWNER/REPO on github.com is covered (not %r); Azure DevOps "
                   "descriptions are written by hand" % args.repo)
    host = os.environ.get("GH_HOST") or "github.com"
    if host.lower() != "github.com":
        raise Stop("UNSUPPORTED-FORGE", "GH_HOST sends gh to %r; only github.com is covered" % host)
    try:
        with open(args.file, encoding="utf-8", newline="") as f:
            sent = f.read()
    except (OSError, UnicodeDecodeError) as e:
        raise Stop("EMPTY-FILE", "the body file cannot be read: %s" % e) from None
    if not sent.strip():
        raise Stop("EMPTY-FILE", "the body file is empty")
    check_attachments(args.attach)

    path = record_path(args.repo, args.request)
    (last, own, old_record), note = load_record(path, args.repo, args.request)
    if note:
        print(note)
    live = live_body(args.repo, args.request, args.timeout)

    if last is not None and comparable(sent) == comparable(last) == comparable(live):
        raise Stop("STALE-FILE", "the file is identical to what this script last wrote and to the live "
                   "body, yet a change is claimed: the rewrite of the file did not land")
    check_phrases(args.new_phrase, args.removed_phrase, sent, live)

    files = attached_files(args.attach)
    prose = "\n".join(line for line, code in marked_lines(sent) if not code)
    loose = sorted({u for u in image_urls(prose) if u and local(u) and not names_attachment(u, args.file, files)})
    if loose:
        print("note: the file references local images that no --attach carries: %s" % ", ".join(loose))
    left, dropped = check_drops(foreign_blocks(blocks(live), blocks(sent), own), args.drop)
    unnamed = unnamed_pieces(dropped, sent, args.drop)
    if left or unnamed:
        shown = "\n\n".join(["--- text the file does not carry ---\n" + b for b in left]
                             + ["--- piece of a block a --drop took whole, which the file does not carry and no "
                                "--drop names ---\n" + p for p in unnamed])
        hints = []
        if unnamed:
            hints.append("a block with a blank line inside is read piece by piece, and a --drop names only the "
                         "piece it matches")
        if any(FENCE.match(lines_of(p)[0]) for p in unnamed):
            hints.append("a --drop of a fence line names every dropped piece holding one: name a piece that opens "
                         "with one by another of its lines where it has one")
        if old_record:
            hints.append("the record predates this version: text this script wrote before may be listed too")
        counts = [counted(len(items), noun) for items, noun in ((left, "block"), (unnamed, "piece")) if items]
        advice = " (%s)" % "; ".join(hints) if hints else ""
        raise Stop("FOREIGN-TEXT", "%s of the live body would be erased: carry them into the file, or name each "
                   "with --drop if it goes on purpose%s" % (" and ".join(counts), advice), shown)

    if args.dry_run:
        list_dropped("would drop", dropped)
        return "DRY-RUN", "every check passed; nothing was written"

    if raw(live_body(args.repo, args.request, args.timeout)) != raw(live):
        raise Stop("LIVE-MOVED", "the live body changed while the checks ran; nothing was written, run again")
    try:
        send_body(args.repo, args.request, args.file, args.attach, args.timeout)
    except Stop:
        list_dropped("dropped, if the write landed", dropped)
        record_what_landed(path, args, live, own, sent)
        raise
    list_dropped("dropped on purpose", dropped)
    try:
        stored = live_body(args.repo, args.request, args.timeout)
    except Stop as stop:
        raise Stop("READ-FAILED", "the write was sent and may have landed, but reading it back failed: "
                   + stop.message) from None
    try:
        verify(sent, stored, args.new_phrase, args.removed_phrase, args.attach, args.file)
    except Stop:
        remember(path, args, live, stored, own, sent)
        raise
    remember(path, args, live, stored, own)
    digest = hashlib.sha256(raw(stored).encode("utf-8")).hexdigest()[:12]
    return "WRITTEN", "stored body read back and matches (%d chars, sha256 %s)" % (len(stored), digest)


def parse_args(argv):
    parser = argparse.ArgumentParser(prog="write-pr-body.py")
    parser.add_argument("--repo")
    parser.add_argument("--request", type=int)
    parser.add_argument("--file")
    parser.add_argument("--new-phrase", action="append", default=[])
    parser.add_argument("--removed-phrase", action="append", default=[])
    parser.add_argument("--drop", action="append", default=[])
    parser.add_argument("--attach", action="append", default=[])
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--timeout", type=int, default=60)
    parser.add_argument("--print-status-vocab", action="store_true")
    args = parser.parse_args(argv)
    if args.print_status_vocab:
        return args
    for name in ("repo", "request", "file"):
        if getattr(args, name) is None:
            parser.error("--%s is required" % name)
    for flag, values in (("--new-phrase", args.new_phrase), ("--removed-phrase", args.removed_phrase),
                         ("--drop", args.drop)):
        if any(not value.strip() for value in values):
            parser.error("%s names a blank text, which every body contains" % flag)
    if not (args.new_phrase or args.removed_phrase):
        parser.error("name at least one --new-phrase (carried only by the new text) or --removed-phrase "
                     "(carried only by the old): the read-back needs something to look for")
    return args


def main(argv):
    if sys.stdout is not None:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    args = parse_args(argv)
    if args.print_status_vocab:
        print("\n".join(STATUSES))
        return 0
    try:
        status, message = run(args)
        rc = 0
    except Stop as stop:
        status, message, rc = stop.status, stop.message, 1
        if stop.detail:
            print(stop.detail)
    print("%s %s" % (status, " ".join(message.split())))
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
