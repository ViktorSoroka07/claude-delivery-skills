"""The pilot's acts, read from one tool call: a comment posted on an item
someone else opened, the first edit of a test, fixture, probe or grader file,
a write to a file whose name holds plan, spec, findings or analysis, and three
shell acts on a pull request, its review feedback read, its description edited
and its work landed.

One definition for the gate, the reach script and the suite, so what is
stopped and what is counted cannot drift apart. Nothing here runs a program or
opens a network connection: who opened an item comes from a forge object the
caller passes, which the gate backs with what the conversation's own transcript
shows and then the forge's tool (`forge_lookup`), the reach script with the
transcript's records alone, and the suite with invented rows; `Transcript` also
takes a `table` of openers (rule c), which no tracked caller passes. `acts_of`
reads each act behind the switch; the readers under it are the criterion alone
and run whatever the environment says. `PLAN_DOC` is the pattern `scripts/skill-reach.py` counts
its `plan_doc_write` act by, and the suite fails where the two differ; the exemption of the config
directory's `plans/` folder is the gate's alone, and the reach script still counts those writes. The pull request
acts are defined here alone: `reach_acts` names them as the reach script does, which reads
them from here, and the switch words `feedback`, `prbody` and `landing` stand for the
reach acts they stop.

A forge has `home` (the repository the session works in, or None),
`accounts` (lowercase logins the poster is signed in as) and
`opener(host, repo, number)`, which answers (login, rule) or None. A posting
whose item the forge cannot answer for is not decided, and a call not decided
is let through. The gate stops every act but the first test edit, which is
read by the reach script and by the suite, and never stops a call.
"""
import json
import os
import re
import shlex
import sys
from collections import namedtuple

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shell_text import FORGE_ARMS, HEREDOC, blank, erased, expanded, git_verb, moves_folder, segments, spans  # noqa: E402

SWITCH = "DELIVERY_SKILLS_PILOT_ACTS"
KNOWN = ("comment", "check", "plan", "feedback", "prbody", "landing")
HOST = "github.com"
OWN = "@created-here"

# form: comment, review, close, issue (a new one), reply or api (a REST post), graphql
# repo: None for the working repository, "?" for one the command does not show
# number: None where ref says why: current (no item named), branch, variable, node, new
# body: the text, or None where it is in a file the call does not show
Post = namedtuple("Post", "form host repo number ref body")
Ruling = namedtuple("Ruling", "verdict reason rule")


def enabled(environ):
    """The pilot acts the switch names; words the gate does not know name nothing."""
    words = re.split(r"[\s,]+", str(environ.get(SWITCH) or "").strip().lower())
    return frozenset(w for w in words if w in KNOWN)


# ---- a comment on an item someone else opened --------------------------------------------------------

GH_CALL = re.compile(r"(?<![\w./-])gh\s+(?:(pr|issue)\s+(comment|review|close|create)|(api))(?=\s|$)")
ITEM_URL = re.compile(r"^https?://([^/]+)/([^/]+/[^/]+)/(?:issues|pull)/(\d+)(?:[/?#].*)?$")
REPO_URL = re.compile(r"^https?://([^/]+)/([^/]+)/([^/]+?)(?:\.git)?/?$", re.I)
NUMBER = re.compile(r"^#?(\d+)$")
UNREADABLE = re.compile(r"[$`{}*]")
ASSIGNED_VALUE = re.compile(r"(?:^|&&|\|\||;|\n)\s*(?:export\s+)?[A-Za-z_]\w*=$")
REDIRECT_TOKEN = re.compile(r"^\d*(?:>>?|<<?<?-?)&?\d*$")
REDIRECTED = re.compile(r"^\d*(?:>>?|<<?<?-?)")
ENDPOINT = re.compile(
    r"^/?(?:repos/(?:(?P<var>\$[^/]*(?:/[^/]+)?)|(?P<repo>[^/$][^/]*/[^/]+))/)?"
    r"(?:(?P<issue>issues)/(?P<inum>\d+|\$[^/]*)/comments"
    r"|(?P<pull>pulls)/(?P<pnum>\d+|\$[^/]*)/(?P<tail>comments(?:/\d+/replies)?|reviews(?:/\d+/events)?)"
    r"|(?P<new>issues))$")
MUTATION = re.compile(r"\bmutation\b[^}]*\b(?:addComment|addPullRequestReview)\b")
BOT_MENTION = re.compile(r"^\s*@[\w-]+(?:\[bot\])?[ \t]+[^\n.!?,;:]{0,60}$")
BOT_MARKER = re.compile(r"^\s*(?:fixed|wontfix|declined|answered|resolved|ack(?:nowledged)?)\s+\S+(?:\s+in\s+\S+)?\s*$",
                        re.I)

# per subcommand: the flags that take a value, and the long name of each flag whose presence matters
VALUE_FLAGS = {
    "comment": {"-b": "body", "--body": "body", "-F": "body-file", "--body-file": "body-file",
                "-R": "repo", "--repo": "repo"},
    "review": {"-b": "body", "--body": "body", "-F": "body-file", "--body-file": "body-file",
               "-R": "repo", "--repo": "repo"},
    "close": {"-c": "body", "--comment": "body", "-r": "reason", "--reason": "reason", "-R": "repo", "--repo": "repo"},
    "create": {"-t": "title", "--title": "title", "-b": "body", "--body": "body", "-F": "body-file",
               "--body-file": "body-file", "-R": "repo", "--repo": "repo", "-a": "assignee", "--assignee": "assignee",
               "-l": "label", "--label": "label", "-m": "milestone", "--milestone": "milestone",
               "-p": "project", "--project": "project", "--template": "template", "--recover": "recover"},
}
BARE_FLAGS = {"-w": "web", "--web": "web", "-e": "editor", "--editor": "editor",
              "--edit-last": "edit-last", "--delete-last": "delete-last"}
API_VALUE = {"-X": "method", "--method": "method", "-f": "field", "-F": "field", "--field": "field",
             "--raw-field": "field", "--input": "input", "-H": "header", "--header": "header",
             "--hostname": "hostname", "-q": "jq", "--jq": "jq", "-t": "template", "--template": "template",
             "--cache": "cache", "-p": "preview", "--preview": "preview"}


def unbalanced(stripped):
    """Where the text first closes a parenthesis it never opened, else its length: a call
    inside `$(...)` ends there."""
    depth = 0
    for i, c in enumerate(stripped):
        depth += (c == "(") - (c == ")")
        if depth < 0:
            return i
    return len(stripped)


def words_of(raw, stripped):
    """The shell words of a command's arguments with redirections dropped, None where the
    quoting cannot be read."""
    try:
        words = shlex.split(raw[:unbalanced(stripped)])
    except ValueError:
        return None
    out, skip = [], False
    for word in words:
        if skip:
            skip = False
        elif REDIRECT_TOKEN.match(word):
            skip = not re.search(r"[&\d]$", word)
        elif not REDIRECTED.match(word):
            out.append(word)
    return out


def parse_flags(words, values):
    """(flags, positionals): a flag that takes a value gets it, a bare flag is True."""
    flags, rest, i = {}, [], 0
    while i < len(words):
        word = words[i]
        name, equals, value = word.partition("=")
        if word == "--":
            rest += words[i + 1:]
            break
        if name in values and equals:
            flags[values[name]] = value
        elif name in values:
            i += 1
            flags[values[name]] = words[i] if i < len(words) else None
        elif word in BARE_FLAGS:
            flags[BARE_FLAGS[word]] = True
        elif word.startswith("-") and len(word) > 1:
            pass
        else:
            rest.append(word)
        i += 1
    return flags, rest


def item_of(arg):
    """(host, repo, number, ref) for an item argument: a number, a URL, or what it cannot be."""
    if arg is None:
        return None, None, None, "current"
    found = NUMBER.match(arg)
    if found:
        return None, None, int(found.group(1)), ""
    url = ITEM_URL.match(arg)
    if url:
        return url.group(1), url.group(2), int(url.group(3)), ""
    return None, None, None, "variable" if UNREADABLE.search(arg) else "branch"


def repo_of(value):
    """(host, repo) from a --repo value: OWNER/REPO, HOST/OWNER/REPO or the repository's URL; "?" where it
    is a variable."""
    if value is None:
        return None, None
    if UNREADABLE.search(value):
        return None, "?"
    url = REPO_URL.match(value)
    if url:
        return url.group(1), "%s/%s" % url.group(2, 3)
    parts = value.split("/")
    if len(parts) == 3:
        return parts[0], "/".join(parts[1:])
    return None, value


def heredoc_text(command, begin, end, before):
    """The body of the heredoc opened inside [begin, end), or inside the command piped into
    this one (ending at `begin`), None where no heredoc feeds it."""
    for doc in HEREDOC.finditer(command):
        if begin <= doc.start() < end or before is not None and before[0] <= doc.start() < before[1]:
            return doc.group("body")
    return None


def body_of(flags, command, span, piped):
    """The text a body flag gives: its value, a heredoc's text where it reads standard input,
    None where it is in a file."""
    if "body" in flags:
        return flags["body"] if isinstance(flags["body"], str) else None
    if flags.get("body-file") == "-":
        return heredoc_text(command, span[0], span[1], piped)
    return None


def api_post(words, env):
    flags, fields, rest, method, i = {}, [], [], None, 0
    while i < len(words):
        word = words[i]
        name, equals, value = word.partition("=")
        if name in API_VALUE:
            if not equals:
                i += 1
                value = words[i] if i < len(words) else ""
            kind = API_VALUE[name]
            if kind == "field":
                fields.append(value)
            elif kind == "method":
                method = value.upper()
            else:
                flags[kind] = value
        elif not word.startswith("-"):
            rest.append(word)
        i += 1
    named = dict(f.partition("=")[::2] for f in fields)
    if (method or ("POST" if fields or "input" in flags else "GET")) != "POST" or not rest:
        return None
    host = flags.get("hostname") or env.get("GH_HOST")
    endpoint = rest[0]
    if endpoint == "graphql":
        if MUTATION.search(named.get("query", "")):
            return Post("graphql", host, None, None, "node", None)
        return None
    found = ENDPOINT.match(endpoint.split("?")[0])
    if not found:
        return None
    repo = found.group("repo")
    repo = "?" if found.group("var") or (repo and "$" in repo) else None if repo and "{" in repo else repo
    repo = repo or env.get("repo")
    if "body" not in named and "input" not in flags:
        return None
    body = None if "input" in flags or named.get("body", "").startswith("@") else named.get("body")
    if found.group("new"):
        return Post("issue", host, repo, None, "new", body)
    number = found.group("inum") or found.group("pnum")
    ref = ""
    if number.startswith("$"):
        number, ref = None, "variable"
    else:
        number = int(number)
    form = "reply" if (found.group("tail") or "").endswith("replies") else "api"
    return Post(form, host, repo, number, ref, body)


def gh_posts(command):
    """Every posting of the command, as the criterion's first clause reads it: a call that
    would put new text on a forge if it ran. A form that opens a browser or an editor, edits
    the last comment, approves with no words or only reads is none. Inside quotes, heredocs and
    help or dry runs nothing is read. A call the quoting cannot be read for is skipped. A word
    naming a variable the command itself assigned before the call, `R=owner/repo; gh ... -R $R`,
    reads as its value; a variable it never assigned stays unreadable."""
    posts, before = [], None
    unfenced, _ = blank(command)
    outer = erased(unfenced, (s for s in spans(unfenced) if not s[2] and not ASSIGNED_VALUE.search(unfenced, 0, s[0])))
    for begin, end, raw, stripped in segments(command):
        piped = before if command[begin - 1:begin] == "|" and begin else None
        before = (begin, end)
        for call in GH_CALL.finditer(stripped):
            words = words_of(raw[call.end():], stripped[call.end():])
            if words is None:
                continue
            at = begin + call.start()
            words = [expanded(unfenced, outer, w, at) if "$" in w else w for w in words]
            env = {}
            for name, value in re.findall(r"\b(GH_REPO|GH_HOST)=(\S+)", raw[:call.start()]):
                env["repo" if name == "GH_REPO" else "GH_HOST"] = "?" if UNREADABLE.search(value) else value
            if call.group(3):
                post = api_post(words, env)
            else:
                post = cli_post(call.group(1), call.group(2), words, env, command, (begin, end), piped)
            if post:
                posts.append(post)
    return posts


def cli_post(noun, verb, words, env, command, span, piped):
    flags, rest = parse_flags(words, VALUE_FLAGS[verb])
    if flags.get("web") or flags.get("editor") or flags.get("edit-last") or flags.get("delete-last"):
        return None
    host, repo = repo_of(flags.get("repo"))
    repo = repo or env.get("repo")
    host = host or env.get("GH_HOST")
    body = body_of(flags, command, span, piped)
    if verb == "create":
        if noun != "issue" or not ("body" in flags or "body-file" in flags or "title" in flags):
            return None
        unread = body is None and "body-file" in flags
        text = None if unread else "\n".join(t for t in (flags.get("title"), body) if t)
        return Post("issue", host, repo, None, "new", text)
    if "body" not in flags and "body-file" not in flags:
        return None
    item_host, item_repo, number, ref = item_of(rest[0] if rest else None)
    return Post(verb, item_host or host, item_repo or repo, number, ref, body)


def is_bot(login):
    """Whether a login is a bot's by its spelling: the `[bot]` suffix of REST and the `app/` prefix of GraphQL."""
    login = login.lower()
    return login.endswith("[bot]") or login.startswith("app/")


def as_bot(login):
    return login if is_bot(login) else login + "[bot]"


def prose(text):
    """Whether a body holds words for a person: not empty, and not a command to a bot."""
    return bool(text.strip()) and not BOT_MENTION.match(text) and not BOT_MARKER.match(text)


def ruling(post, forge):
    """Whether this posting is in (the item is someone else's), out, or not decided."""
    if post.body is not None and not prose(post.body):
        return Ruling("out", "no words for a person", "")
    home = (forge.home or "").lower() or None
    if post.form == "issue":
        if post.repo is None:
            return Ruling("out", "the working repository", "")
        if post.repo == "?":
            return Ruling("undecided", "the repository is not known", "")
        if post.repo.split("/")[0].lower() in forge.accounts:
            return Ruling("out", "a new issue in the poster's own repository", "")
        if home and post.repo.lower() == home:
            return Ruling("out", "the working repository", "")
        if not home or not forge.accounts:
            return Ruling("undecided", "the working repository or the poster's logins are not known", "")
        return Ruling("in", "a new issue in a repository others own", "")
    if post.number is None:
        return Ruling("undecided", "the item is " + post.ref, "")
    repo = (post.repo or home or "").lower()
    if not repo or repo == "?":
        return Ruling("undecided", "the repository is not known", "")
    found = forge.opener(post.host or HOST, repo, post.number)
    if not found:
        return Ruling("undecided", "the opener is not known", "")
    login, rule = found
    if login == OWN or login.lower() in forge.accounts:
        return Ruling("out", "the poster's own item", rule)
    if is_bot(login):
        return Ruling("out", "a bot opened it", rule)
    return Ruling("in", "someone else opened it", rule)


def comment_firings(command, forge):
    """[(Post, Ruling)] for each posting in the command."""
    return [(post, ruling(post, forge)) for post in gh_posts(command)]


# ---- what a conversation's own transcript shows: rules a and b ---------------------------------------

CREATED = re.compile(r"https?://[^/\s]+/([^/\s]+/[^/\s]+)/(?:issues|pull)/(\d+)")
ANYWHERE = object()
VIEW = re.compile(r"(?<![\w./-])gh\s+(?:pr|issue)\s+(view|list)(?=\s|$)")
GLUED_REPO = re.compile(r"\s-R(?=[^\s=])")
API_ITEM = re.compile(r"(?<![\w./-])gh\s+api\b[^\n;|&]*?(?:repos/([^/\s]+/[^/\s]+)/)?(?:issues|pulls)/(\d+)(?=\s|$|\?)")
LOGIN_KEYS = ("author", "user", "createdBy")
VIEW_FLAGS = {"-R": "repo", "--repo": "repo", "-q": "jq", "--jq": "jq", "--json": "json", "-t": "template",
              "--template": "template"}


def text_of(content):
    if isinstance(content, str):
        return content
    return "\n".join(str(b.get("text") or "") for b in content or [] if isinstance(b, dict))


def login_in(obj):
    """The login of the object's author, spelled as a bot's where the record says it is one: GraphQL's
    `is_bot`, raw GraphQL's `__typename: Bot` and REST's `type: Bot`, the only places a bot named like a
    person shows."""
    for key in LOGIN_KEYS:
        who = obj.get(key)
        if isinstance(who, dict) and isinstance(who.get("login"), str):
            bot = who.get("is_bot") is True or "Bot" in (who.get("type"), who.get("__typename"))
            return as_bot(who["login"]) if bot else who["login"]
    return None


def numbered(node):
    """[(number, login)] for each object of a JSON value that has both."""
    found = []
    if isinstance(node, dict):
        login = login_in(node)
        if login and isinstance(node.get("number"), int):
            found.append((node["number"], login))
        for value in node.values():
            found += numbered(value)
    elif isinstance(node, list):
        for value in node:
            found += numbered(value)
    return found


class Transcript:
    """A forge that knows what one conversation's records show, the poster's logins and a
    table of other rows: rule a (the conversation created the item), rule b (a result shows
    its opener) and rule c (the table). With no logins for the poster an opener cannot be told
    from the poster, so rules b and c decide nothing."""

    def __init__(self, home, accounts, records=(), table=None, cwd=None):
        self.home, self.cwd = home, cwd
        self.accounts = frozenset(a.lower() for a in accounts)
        self.table = {(r.lower(), n): login for (r, n), login in (table or {}).items()}
        self.created, self.openers, self.pending = set(), {}, {}
        for record in records:
            self.feed(record)

    def feed(self, record):
        """Learn from one transcript record, in file order."""
        message = record.get("message")
        content = message.get("content") if isinstance(message, dict) else None
        for block in content if isinstance(content, list) else ():
            if not isinstance(block, dict):
                continue
            if block.get("type") == "tool_use" and block.get("name") == "Bash":
                given = block.get("input")
                if isinstance(given, dict) and "gh" in str(given.get("command")):
                    self.pending[block.get("id")] = (str(given.get("command")), record.get("cwd"))
            elif block.get("type") == "tool_result" and block.get("tool_use_id") in self.pending:
                command, cwd = self.pending.pop(block.get("tool_use_id"))
                if not block.get("is_error"):
                    self.learn(command, text_of(block.get("content")), cwd)

    def key(self, repo):
        repo = (repo or "").lower()
        return None if not repo or repo == (self.home or "").lower() else repo

    def learn(self, command, text, cwd=None):
        here = None if moves_folder(command) or not isinstance(cwd, str) or not cwd else cwd
        repo_set = "GH_REPO" in command
        for _, _, raw, stripped in segments(command):
            if re.search(r"(?<![\w./-])gh\s+(?:pr|issue)\s+create(?=\s|$)", stripped):
                for repo, number in CREATED.findall(text):
                    self.created.add((self.key(repo), int(number)))
            if repo_set:
                continue
            view = VIEW.search(stripped)
            if view:
                if GLUED_REPO.search(raw):
                    continue
                words = words_of(raw[view.end():], stripped[view.end():])
                if words is None:
                    continue
                flags, rest = parse_flags(words, VIEW_FLAGS)
                _, repo = repo_of(flags.get("repo"))
                _, named, number, _ = item_of(rest[0] if rest and view.group(1) == "view" else None)
                self.read(text, self.key(named or repo), number, named or repo, here)
                continue
            api = API_ITEM.search(stripped)
            if api:
                self.read(text, self.key(api.group(1)), int(api.group(2)), api.group(1), here)

    def read(self, text, repo, number, named, here):
        """Keep the openers a result shows. A command that names its repository shows them for it
        wherever it ran; one that does not shows them for the working folder it ran in, and only
        where it moved no folder."""
        where = ANYWHERE if named else here
        if where is None:
            return
        try:
            data = json.loads(text)
        except ValueError:
            data = None
        found = numbered(data)
        if isinstance(data, dict) and number is not None and not found:
            login = login_in(data)
            found = [(number, login)] if login else []
        for n, login in found:
            self.openers.setdefault((repo, n), []).append((login, where))

    def opener(self, host, repo, number):
        key = self.key(repo)
        if (key, number) in self.created:
            return OWN, "a"
        if not self.accounts:
            return None
        for login, where in self.openers.get((key, number), ()):
            if where is ANYWHERE or (self.cwd and where == self.cwd):
                return login, "b"
        if (repo, number) in self.table:
            return self.table[(repo, number)], "c"
        return None


# ---- the first edit of a test, fixture, probe or grader file -----------------------------------------

CODE = r"(?:[cm]?[jt]sx?|py|rb|go|rs|java|kt|cs|swift|sh|bash|php|ex|exs)"
TEST_NAME = re.compile(
    r"\.(?:test|spec)\.%(c)s$|_(?:test|spec)\.%(c)s$|(?:^|/)test_[^/]+\.py$|(?:^|/)[^/]*Tests?\.(?:cs|java|kt|swift)$"
    r"|\.bats$|(?:^|/)conftest\.py$|(?:^|/)test(?:[-_][^/]*)?\.(?:sh|bash|py|[cm]?js|ts)$"
    r"|(?:^|/)[^/]*-suite\.(?:sh|py)$|[.-]test-?helpers?\.%(c)s$|\.snap$" % {"c": CODE})
TEST_DIR = re.compile(r"(?:^|/)(?:tests?|__tests__|e2e)/(?:[^/]+/)*[^/]+\.(?!md$|mdx$|txt$)[A-Za-z0-9]+$")
FIXTURE_DIR = re.compile(r"(?:^|/)(?:fixtures?|__fixtures__|testdata|__mocks__|__snapshots__|graders?)/(?:[^/]+/)*[^/]+$")
EVAL_INPUT = re.compile(r"(?:^|/)evals?/[^/]+/(?:case\.ya?ml|prompt\.(?:md|txt)|fixture\.sh|make-history\.py"
                        r"|history\.jsonl|seed/.+)$")
PROBE = re.compile(r"(?:^|/)probes?/[^/]+$|(?:^|/)(?:[^/]*[-_.])?probe(?:[-_.][^/]*)?\.[A-Za-z0-9]+$"
                   r"|(?:^|/)(?:check|verify)[-_][^/]*\.(?:py|sh|bash|[cm]?js|ts|rb)$")
RECORD = re.compile(r"(?:^|/)results?/|(?:^|/)docs?/|\.github/workflows/|(?:^|/)node_modules/")
WRITE = re.compile(r">>?\|?")
LEAD = r"^\s*(?:[({!]\s*|(?:do|then|else|elif|time|sudo|env|command|nohup|exec)\s+|[A-Za-z_]\w*=\S*\s+)*"
COPY = re.compile(LEAD + r"(?:git\s+)?(?P<command>mv|cp|tee)(?=\s|$)")
DUMP = re.compile(LEAD + r"(?P<command>cat|git(?:\s+-C\s+\S+)?\s+show)(?=\s|$)")
UNRESOLVED = re.compile(r"[$`*?\[\]{}]")
GROUP_END = re.compile(r"[)}]\s*$")
IN_PLACE = re.compile(r"\b(?:sed|perl)\b.*\s(?:-[a-zA-Z]*i\b|--in-place\b)")
WRITE_TOOLS = ("Write", "Edit", "MultiEdit", "NotebookEdit")
TARGET_FLAG = re.compile(r"^--target-directory=")


def is_check_path(path):
    """Whether a file's job is to check other work or feed a check: what a check reads or runs
    is in; a record of a run and the settings that say where checks run are out."""
    path = path.replace("\\", "/")
    if RECORD.search(path) and not EVAL_INPUT.search(path):
        return False
    return bool(TEST_NAME.search(path) or TEST_DIR.search(path) or FIXTURE_DIR.search(path)
                or EVAL_INPUT.search(path) or PROBE.search(path))


def command_words(raw, found):
    """The words of the command `found` starts, up to its first redirect; None where they
    do not split."""
    try:
        words = shlex.split(raw[found.start("command"):])
    except ValueError:
        return None
    return words[:next((i for i, w in enumerate(words) if REDIRECTED.match(w)), len(words))]


def dumped(raw, stripped):
    """The files a cat, or the paths a git show of REV:PATH, prints for a redirect to write;
    None where the segment prints anything else, its standard input among it."""
    found = DUMP.search(stripped)
    words = command_words(raw, found) if found else None
    if not words:
        return None
    if words[0] == "git" and "show" not in words:
        return None
    args = words[words.index("show") + 1:] if words[0] == "git" else words[1:]
    if not args or any(a.startswith(("-", "/dev/")) for a in args):
        return None
    if words[0] == "cat":
        return args
    paths = [a.split(":", 1)[1] for a in args if ":" in a]
    return paths if len(paths) == len(args) else None


def shell_writes(command):
    """(target, sources, start) for each path a shell command creates or appends to: a
    redirect's target, tee's arguments, and what cp or mv puts onto a path or into a
    directory. `sources` names what a cp or mv takes, or what a redirected cat or git show
    prints, and is None for a write of anything else; `start` is the segment's offset, where
    its variables are read from."""
    writes = []
    for start, _, raw, stripped in segments(command):
        printed = dumped(raw, stripped)
        for found in WRITE.finditer(stripped):
            rest = raw[found.end():].split(None, 1)
            grouped = GROUP_END.search(stripped[:found.start()])
            if rest and not rest[0].startswith(("&", "(")):
                writes.append((rest[0].strip("'\""), None if grouped else printed, start))
        copy = COPY.search(stripped)
        words = command_words(raw, copy) if copy else None
        if not words:
            continue
        args = [w for w in words[1:] if not w.startswith("-")]
        if words[0] == "tee":
            writes += [(a, None, start) for a in args]
            continue
        targets = [w.split("=", 1)[1] for w in words if TARGET_FLAG.match(w)]
        targets += [t for flag, t in zip(words, words[1:]) if flag == "-t"]
        if targets:
            writes += [(os.path.join(t, os.path.basename(a)), [a], start)
                       for t in targets for a in args if a not in targets]
        elif len(args) >= 2 and args[-1].endswith("/"):
            writes += [(args[-1] + os.path.basename(a), [a], start) for a in args[:-1]]
        elif len(args) >= 2:
            writes.append((args[-1], args[:-1], start))
    return writes


def written_paths(command):
    """The paths a shell command creates or appends to."""
    return [target for target, _, _ in shell_writes(command)]


def check_paths(tool, given):
    """The check files a Write, an Edit or a shell command writes."""
    if not isinstance(given, dict):
        return []
    if tool in ("Write", "Edit"):
        paths = [str(given.get("file_path") or "")]
    elif tool == "Bash":
        paths = written_paths(str(given.get("command") or ""))
    else:
        return []
    return [p for p in paths if p and is_check_path(p)]


# ---- a plan, spec or findings document ---------------------------------------------------------------

PLAN_DOC = re.compile(r"(?:plan|spec|findings|analysis)[^/]*\.md$|/(?:plans?|specs?)/(?:[^/]+/)*[^/]+\.md$", re.I)


def real(path):
    """A path with its separators unified, `~` expanded, dots and links resolved and its case
    folded by the platform's own rule, so two spellings of one place compare equal."""
    return os.path.normcase(os.path.realpath(os.path.expanduser(path.replace("\\", "/"))))


DRIVE_PATH = re.compile(r"^[A-Za-z]:/")


def in_config_plans(path):
    """Whether a path lies under the Claude config directory's `plans/` folder, where the
    harness keeps its plan-mode scratch file; the directory is $CLAUDE_CONFIG_DIR where that is
    set and not empty, else ~/.claude. Only an absolute path counts: a relative one is read
    against this process's directory, which a command may have left with `cd`."""
    spelled = os.path.expanduser(path.replace("\\", "/"))
    if not (os.path.isabs(spelled) or DRIVE_PATH.match(spelled)):
        return False
    try:
        folder = real(os.path.join(os.environ.get("CLAUDE_CONFIG_DIR") or "~/.claude", "plans"))
        return real(path).startswith(folder + os.sep)
    except (OSError, ValueError):
        return False


def is_plan_path(path):
    return bool(PLAN_DOC.search(path.replace("\\", "/"))) and not in_config_plans(path)


def resolved(command, stripped, word, start):
    """A path as the shell reads it, its variables taken from the command's own assignments;
    None where a variable, glob or substitution is left that the command does not show."""
    for name in re.findall(r"\$\{?(\w+)", word):
        if len(re.findall(r"(?<![\w$])%s=" % re.escape(name), command)) > 1:
            return None
    path = os.path.expanduser(expanded(command, stripped, word, start))
    return None if not path or UNRESOLVED.search(path) else path


def shell_targets(command):
    """Each shell write's target as the shell reads it, or as written where it cannot be."""
    unfenced, stripped = blank(command)
    return [resolved(unfenced, stripped, t, s) or t for t, _, s in shell_writes(command)]


def written_here(transcripts, skip=None):
    """The paths a conversation's transcripts show it writing, refused attempts among them: a
    Write, Edit or NotebookEdit's path and each shell write's target. The call `skip` names is
    left out, being the one asked about."""
    paths = []
    for transcript in transcripts:
        try:
            with open(transcript, encoding="utf-8", errors="replace") as fh:
                lines = [line for line in fh if '"tool_use"' in line]
        except OSError:
            continue
        for line in lines:
            try:
                content = (json.loads(line).get("message") or {}).get("content")
            except (ValueError, AttributeError):
                continue
            for block in content if isinstance(content, list) else ():
                if not isinstance(block, dict) or block.get("type") != "tool_use" or block.get("id") == skip:
                    continue
                given = block.get("input") if isinstance(block.get("input"), dict) else {}
                if block.get("name") == "Bash":
                    paths += shell_targets(str(given.get("command") or ""))
                elif block.get("name") in WRITE_TOOLS:
                    paths.append(str(given.get("file_path") or given.get("notebook_path") or ""))
    return [p for p in paths if p]


def touches(source, paths):
    """Whether a source may be one of `paths`: an unreadable one may be any, a readable one is
    one where its file name is, read without case as a macOS or Windows disk reads it."""
    def name(path):
        return os.path.basename(path.replace("\\", "/").rstrip("/")).lower()
    return source is None or any(name(p) == name(source) for p in paths)


def plan_paths(tool, given, written=()):
    """The plan documents a Write, an Edit or a shell command writes. A shell copy, move or
    dump whose every source already existed writes none, since its text is no new writing:
    `written` holds the paths the conversation wrote, or is a callable returning them, read
    only where such a copy lands on a plan path; a source that may be one of them, or one
    the command itself wrote first, keeps the copy a write, as does an in-place edit of the
    copy in the same command."""
    if not isinstance(given, dict):
        return []
    if tool in ("Write", "Edit"):
        path = str(given.get("file_path") or "")
        return [path] if path and is_plan_path(path) else []
    if tool != "Bash":
        return []
    command = str(given.get("command") or "")
    unfenced, stripped = blank(command)
    plans, earlier, here = [], [], None
    edited = [raw for _, _, raw, s in segments(command) if IN_PLACE.search(s)]
    for target, sources, start in shell_writes(command):
        if sources is not None and any(os.path.basename(target) in raw for raw in edited):
            sources = None
        if target and is_plan_path(target):
            if sources is not None and here is None:
                here = list(written() if callable(written) else written)
            if sources is None or any(touches(resolved(unfenced, stripped, s, start), here + earlier)
                                      for s in sources):
                plans.append(target)
        earlier.append(resolved(unfenced, stripped, target, start) or target)
    return plans


# ---- a pull request's feedback, description and landing ----------------------------------------------

PR_BODY_EDIT = re.compile(r"\bgh\s+pr\s+edit\b[^\n;|&]*--(?:body|title)")
BRANCH_CLEANUP = re.compile(git_verb("branch").pattern + r"\s+-[dD]\b")
LANDING = re.compile(r"\bgh\s+pr\s+merge\b|\baz\s+repos\s+pr\s+(?:complete\b|update\b[^\n;|&]*--status\s+completed\b)")
GIT_MERGE = git_verb("merge")
# a merge that brings a target's own line in, or leaves the merge unfinished, updates a working copy
NOT_A_LANDING = re.compile(r"^(?:(?:origin|upstream|remotes/[\w.-]+)/\S+|FETCH_HEAD|ORIG_HEAD|HEAD\S*|main|master|develop|dev|trunk|\S*@\{u(?:pstream)?\})$")
UNFINISHED = {"--abort", "--continue", "--quit", "--no-commit"}
API_POST = re.compile(r"\bgh\s+api\b(?=[^\n;|&]*/(?:comments|reviews|replies)\b)"
                      r"(?=[^\n;|&]*\s(?:(?:-f|-F|--field|--raw-field)\s+body=|--input\b))")
REST_READ = re.compile(r"\bgh\s+api\b[^\n;|&]*pulls/(?:[^/\s'\"]+/(?:comments|reviews)|comments/[^/\s'\"]+)")
OTHER_READ = re.compile(r"\bgh\s+api\b[^\n;|&]*issues/(?:[^/\s'\"]+/comments|comments/[^/\s'\"]+)"
                        r"|\bgh\s+pr\s+view\b[^\n;|&]*--json\s+\S*(?:comments|reviews)")
GH_START = re.compile(r"\bgh\s")
SHOWS_ALL = re.compile(r"(?:^|\s)(?:--verbose|--template(?:=|\s)|-t\s)|\bGH_DEBUG=")
VIEW_READ = re.compile(r"\bgh\s+pr\s+view\b[^\n;|&]*--comments")
THREADS_READ = re.compile(r"reviewThreads")
THREADS_SELECTED = re.compile(r"reviewThreads\s*(?:\([^)]*\))?\s*\{")
QUERY_FILE = re.compile(r"query=(?:@(?!-)|\"?\$\(|\"?`)|--input\s+(?!-(?:\s|$))")
TEXT_FIELD = re.compile(r"\bbody\w*|\bdiff\b", re.I)
JQ_PATH = re.compile(r"\.(?:\[-?\d*(?::-?\d*)?\]|[A-Za-z_]\w*)(?:\.?\[-?\d*(?::-?\d*)?\]|\.[A-Za-z_]\w*)*")
JQ_STRING = re.compile(r'"(?:[^"\\]|\\[^(]|\\\([^()"]*\))*"')
JQ_FORMAT = re.compile(r"@(?:tsv|csv|sh|json|text)|join\(\s*\"[^\"]*\"\s*\)|sort|unique|reverse|first|last|tostring")
CLOSER = {"(": ")", "[": "]", "{": "}"}
GH_COMMAND = re.compile(r"(?<![\w./@:-])gh(?=\s)")
GH_SUBSTITUTED = re.compile(r"(?:\$\(|`)\s*gh(?=\s)")
SHELL_WORDS = {
    "feedback": frozenset({"feedback_read"}),
    "prbody": frozenset({"pr_body_edit"}),
    "landing": frozenset({"merge", "branch_cleanup"}),
}


def lands(segment):
    """Whether a shell segment lands work: gh pr merge, an az repos pr completion, or a git merge
    whose branches are none of a target's own line (origin/main, main, FETCH_HEAD, a branch's
    upstream) and which is not left unfinished; a forge merge that only arms or disarms auto-merge
    lands nothing. Where the branch checked out is the target cannot be read from the command."""
    if LANDING.search(segment):
        return not FORGE_ARMS.search(segment)
    found = GIT_MERGE.search(segment)
    if not found:
        return False
    refs = []
    for word in segment[found.end():].split():
        if word in UNFINISHED:
            return False
        elif not word.startswith("-") and not re.search(r"[<>]", word):
            refs.append(word)
    return bool(refs) and not any(NOT_A_LANDING.match(r) for r in refs)


def top_level(text):
    """The offsets of `text` that sit outside brackets and jq strings; None where a bracket or
    quote is left open."""
    found, stack, i = [], [], 0
    while i < len(text):
        c, top = text[i], stack[-1] if stack else None
        if top == '"':
            if text.startswith("\\(", i):
                stack.append(")")
                i += 2
                continue
            if c == '"':
                stack.pop()
            i += 2 if c == "\\" else 1
            continue
        if c == '"' or c in CLOSER:
            if not stack:
                found.append(i)
            stack.append(CLOSER.get(c, '"'))
        elif stack and c == top:
            stack.pop()
        elif not stack:
            found.append(i)
        i += 1
    return None if stack else found


def split_top(text, sep):
    """`text` cut at each `sep` that sits outside brackets and jq strings, the parts stripped;
    a `text` that does not balance is one part."""
    parts, start = [], 0
    for i in top_level(text) or ():
        if i >= start and text.startswith(sep, i):
            parts.append(text[start:i].strip())
            start = i + len(sep)
    return parts + [text[start:].strip()]


def wraps(stage, opener):
    """Whether `stage` is `opener` followed by one balanced body and its closing bracket."""
    inner = stage[len(opener):-1]
    return stage.startswith(opener) and stage[-1:] == CLOSER[opener[-1]] and top_level(inner) is not None


def narrows(stage):
    """Whether a jq stage only walks into its input, drops some of it, reorders it or gathers
    what such stages leave."""
    if wraps(stage, "["):
        return all(narrows(inner) for inner in split_top(stage[1:-1], "|"))
    return bool(JQ_PATH.fullmatch(stage)) or any(wraps(stage, f) for f in ("select(", "sort_by("))


def quiet_jq(expr):
    """Whether a jq filter can output no comment text: what its last stage that is not mere
    formatting yields is a count, or paths whose last field is no text field, or brackets,
    objects, map(), strings, comma lists and sums built from those alone. Anything else is read as text."""
    stages = split_top(expr.strip(), "|")
    while len(stages) > 1 and JQ_FORMAT.fullmatch(stages[-1]):
        stages.pop()
    last = stages[-1]
    if last == "length":
        return True
    if not all(narrows(stage) for stage in stages[:-1]):
        return False
    for joint in (",", "+"):
        terms = split_top(last, joint)
        if len(terms) > 1:
            return all(quiet_jq(term) for term in terms)
    if JQ_PATH.fullmatch(last):
        names = re.findall(r"[A-Za-z_]\w*", last)
        return bool(names) and not TEXT_FIELD.fullmatch(names[-1])
    if JQ_STRING.fullmatch(last):
        return all(quiet_jq(inner) for inner in re.findall(r"\\\(([^()\"]*)\)", last))
    if wraps(last, "map("):
        return quiet_jq(last[4:-1])
    if wraps(last, "(") or wraps(last, "["):
        return quiet_jq(last[1:-1])
    if wraps(last, "{"):
        entries = split_top(last[1:-1], ",")
        return bool(entries) and all(quiet_entry(e) for e in entries)
    return False


def quiet_entry(entry):
    """Whether one entry of a jq object, `name` or `name: value`, holds no comment text."""
    pair = split_top(entry, ":")
    if len(pair) > 2:
        return False
    key = pair[0].strip('"')
    if not re.fullmatch(r"[A-Za-z_]\w*", key):
        return False
    return quiet_jq(pair[1]) if len(pair) == 2 else not TEXT_FIELD.fullmatch(key)


def call_text(text):
    """`text` up to the first `)` outside shell quotes, which closes the substitution a call
    sits in, so the next call's words are not read as its own."""
    quote, i = None, 0
    while i < len(text):
        c = text[i]
        if c == "\\" and quote != "'":
            i += 2
            continue
        if quote:
            quote = None if c == quote else quote
        elif c in "'\"":
            quote = c
        elif c == ")":
            return text[:i]
        i += 1
    return text


def jq_of(text):
    """The filter a gh call's --jq or -q gives, or a jq command's first argument; None where
    the words do not split or name none."""
    try:
        words = shlex.split(call_text(text))
    except ValueError:
        return None
    if words and words[0] == "jq":
        rest = iter(words[1:])
        for word in rest:
            if word in ("-f", "--from-file"):
                return None
            if word in ("--arg", "--argjson", "--slurpfile", "--rawfile"):
                next(rest, None)
                next(rest, None)
            elif word in ("-L", "--indent"):
                next(rest, None)
            elif not word.startswith("-"):
                return word
        return None
    filters = []
    for flag, value in zip(words, words[1:] + [None]):
        if flag in ("--jq", "-q"):
            filters.append(value)
        elif flag.startswith("--jq="):
            filters.append(flag[len("--jq="):])
        elif flag.startswith("-q") and not flag.startswith("--"):
            filters.append(flag[2:])
    if len(filters) > 1 or None in filters:
        return None
    return filters[0] if filters else None


def quiet_rest(raw, piped, pattern=REST_READ):
    """Whether a gh read of comments or reviews outputs no comment text: its --jq filter, or
    the filter of the jq it pipes straight into, is quiet, and nothing makes gh print the
    response whole."""
    if SHOWS_ALL.search(raw):
        return False
    for start in (m.start() for m in GH_START.finditer(raw)):
        call = call_text(raw[start:])
        if not pattern.match(call):
            continue
        expr = jq_of(call)
        if expr is None and piped is not None:
            expr = jq_of(piped.strip())
        if expr is None or not quiet_jq(expr):
            return False
    return True


def quiet_threads(command):
    """Whether a command's review-thread query is in its own text and names no text field."""
    unquoted = command.replace("'", "").replace('"', "")
    return bool(THREADS_SELECTED.search(command)) and not QUERY_FILE.search(command) \
        and not TEXT_FIELD.search(unquoted) and not SHOWS_ALL.search(command)


def reach_acts(command):
    """The reach script's names for the acts a shell command performs among a pull request's
    feedback reads, description edits, landings and branch clean-ups, one command at a time as
    the gate splits it: its quotes blanked to find the act, kept to read feedback from. A
    `reviewThreads` counts only in a command that also runs gh, in a segment or a substitution.
    A feedback read counts only where it fetches comment text: a REST read whose jq output is
    quiet, and a thread query that names no text field, are no act - unless the command also
    reads an issue's comments or a view's comments or reviews loud, which alone is no act."""
    found, threads, runs_gh, quiet, loud = set(), False, False, False, False
    _, stripped_all = blank(command)
    parts = list(segments(command))
    for n, (_, end, raw, stripped) in enumerate(parts):
        nearest = parts[n + 1] if n + 1 < len(parts) and parts[n + 1][0] == end + 1 else None
        if PR_BODY_EDIT.search(stripped):
            found.add("pr_body_edit")
        if BRANCH_CLEANUP.search(stripped):
            found.add("branch_cleanup")
        if lands(stripped):
            found.add("merge")
        if not API_POST.search(stripped):
            following = nearest[2] if nearest and stripped_all[end] == "|" else None
            if VIEW_READ.search(raw):
                found.add("feedback_read")
            elif REST_READ.search(raw):
                if quiet_rest(raw, following):
                    quiet = True
                else:
                    found.add("feedback_read")
            if OTHER_READ.search(raw) and not quiet_rest(raw, following, OTHER_READ):
                loud = True
            threads = threads or bool(THREADS_READ.search(raw))
        runs_gh = runs_gh or bool(GH_COMMAND.search(stripped) or GH_SUBSTITUTED.search(raw))
    if threads and runs_gh:
        if quiet_threads(command):
            quiet = True
        else:
            found.add("feedback_read")
    if quiet and loud:
        found.add("feedback_read")
    return found


def shell_words(tool, given, named):
    """The switch words among feedback, prbody and landing whose act a Bash call performs. The
    command is split only where the switch names one of them."""
    wanted = [word for word in SHELL_WORDS if word in named]
    if not wanted or tool != "Bash":
        return []
    performed = reach_acts(str(given.get("command") or ""))
    return [word for word in wanted if SHELL_WORDS[word] & performed]


# ---- every act of one call, as the suite reads it; the gate calls the readers above ----

def acts_of(payload, environ, forge):
    """The pilot acts in a PreToolUse payload: none unless the switch names them."""
    named = enabled(environ)
    given = payload.get("tool_input") if isinstance(payload, dict) else None
    if not named or not isinstance(given, dict):
        return []
    tool, found = payload.get("tool_name"), []
    if "comment" in named and tool == "Bash" and any(
            r.verdict == "in" for _, r in comment_firings(str(given.get("command") or ""), forge)):
        found.append("comment")
    if "check" in named and check_paths(tool, given):
        found.append("check")
    if "plan" in named and plan_paths(tool, given):
        found.append("plan")
    return found + shell_words(tool, given, named)
