"""What the gate's comment stop asks the forge's tool: the logins the poster is
signed in as, who opened an item, and which repository the working folder is.

The one place a hook of this plugin leaves the machine. It runs only after a
posting command has matched and the act is still to be decided: the poster's
logins are asked first, before any transcript record is read, and reused while
a kept copy is under ten minutes old, each reuse renewing it; an item's opener
is asked only where no transcript record has settled it and no kept answer holds
it; and every question shares one budget of LIMIT seconds. An argument list is run, never a shell line, and what the command
names (host, repository, number) must look like a host, a repository and a
number before it reaches that list. Anything missing, slow or unreadable makes
`build` or `opener` answer None, which the gate reads as not decided.

Answers are kept in the gate's state folder: the logins until ten minutes pass
with no use, an item's opener for good, keyed by host, repository and number.
"""
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pilot_acts import HOST, Transcript, as_bot  # noqa: E402
from shell_text import leading_cd, moves_folder  # noqa: E402
from transcript import openable  # noqa: E402

LIMIT = 3.0
LOGINS_KEPT = 600
HOST_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9.-]*")
REPO_NAME = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.-]*/[A-Za-z0-9_][A-Za-z0-9_.-]*")
LOGIN = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]*(?:\[bot\])?")
TOKEN = re.compile(r"[\w.-]+")
TYPE = re.compile(r"[A-Za-z]+")
REMOTE_URL = re.compile(r"(?m)^remote\.(.+)\.url=(.*)$")
RESOLVED = re.compile(r"(?m)^remote\..+\.gh-resolved=")
ORIGIN = re.compile(r"^(?:(?:https?|ssh|git)://)?(?:[^@/\s]+@)?([^/:\s]+)[:/](?:\d+/)?([^/\s]+)/([^/\s]+?)(?:\.git)?/?$")


def stop(proc):
    """End a program and whatever it started: its whole group where the system has process groups, else
    the program itself."""
    try:
        if hasattr(os, "killpg"):
            os.killpg(proc.pid, signal.SIGKILL)
        else:
            proc.kill()
        proc.wait(timeout=1)
    except (OSError, subprocess.TimeoutExpired):
        pass


def run(argv, deadline, env=None):
    """The standard output of a program that exited 0 inside the budget, else None, whatever the
    way it failed. A program left running when the budget ends is killed with whatever it started."""
    try:
        left = deadline - time.monotonic()
        if left <= 0 or not shutil.which(argv[0], path=(env or os.environ).get("PATH")):
            return None
        proc = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                env=env, start_new_session=True)
    except Exception:
        return None
    try:
        out, _ = proc.communicate(timeout=left)
    except Exception:
        stop(proc)
        return None
    return out.decode("utf-8", "replace") if proc.returncode == 0 else None


def keep(path, text):
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with tempfile.NamedTemporaryFile("w", dir=os.path.dirname(path), delete=False) as fh:
            fh.write(text)
        os.replace(fh.name, path)
    except OSError:
        pass


def kept(path, seconds=None):
    try:
        if seconds is not None and time.time() - os.path.getmtime(path) > seconds:
            return None
        with open(path, encoding="utf-8") as fh:
            return fh.read()
    except OSError:
        return None


def signed_in(state, deadline, env):
    """The logins the forge's tool is signed in as, the active one first; [] where it cannot say."""
    path = os.path.join(state, "logins")
    text = kept(path, LOGINS_KEPT)
    if text is None:
        text = run(["gh", "auth", "status", "--json", "hosts"], deadline, env)
    try:
        hosts = json.loads(text)["hosts"] if text else {}
        rows = [r for rows in hosts.values() for r in rows]
        logins = sorted((r["login"] for r in rows if LOGIN.fullmatch(str(r.get("login")))),
                        key=lambda login: not any(r["login"] == login and r.get("active") for r in rows))
    except (ValueError, KeyError, TypeError, AttributeError):
        return []
    if logins:
        keep(path, text)
    return logins


def ssh_host(alias, deadline, env):
    """The host an ssh address's name stands for in the ssh configuration, lowercase, None where ssh cannot
    say. `ssh -G` prints the resolved configuration and opens no connection."""
    if not HOST_NAME.fullmatch(alias):
        return None
    found = re.search(r"(?m)^hostname (\S+)$", run(["ssh", "-G", alias], deadline, env) or "")
    return found.group(1).lower() if found else None


def folder_of(cwd, command, env):
    """The folder the line's gh call runs in: the working folder where the line moves none, the one
    folder a leading `cd` to an absolute or `~` path enters, else None."""
    if not moves_folder(command):
        return cwd
    return leading_cd(command, (env or os.environ).get("HOME"))


def home_of(cwd, command, deadline, env):
    """OWNER/REPO the working folder's origin names where gh's own choice of repository cannot differ,
    else None: the line's folder is known (it moves none, or one leading `cd` enters an existing
    directory by an absolute or `~` path), nothing names a repository for gh (GH_REPO in the line or the
    hook's environment), origin is the only remote with no default gh resolved, and it is on the default
    host, or reaches it through an ssh alias."""
    cwd = folder_of(cwd, command, env)
    if not cwd or not os.path.isdir(cwd) or "GH_REPO" in command or (env or os.environ).get("GH_REPO"):
        return None
    config = run(["git", "-C", cwd, "config", "--list"], deadline, env)
    remotes = {m.group(1): m.group(2) for m in REMOTE_URL.finditer(config or "")}
    if set(remotes) != {"origin"} or RESOLVED.search(config):
        return None
    url = remotes["origin"].strip()
    found = ORIGIN.match(url)
    if not found or not REPO_NAME.fullmatch("%s/%s" % found.group(2, 3)):
        return None
    host = found.group(1).lower()
    if host != HOST and (url.lower().startswith(("http://", "https://")) or ssh_host(host, deadline, env) != HOST):
        return None
    return "%s/%s" % found.group(2, 3)


def read_records(path, deadline):
    """The transcript's JSON records that can matter to rules a and b, None where reading ran past the budget."""
    records = []
    try:
        with open(openable(path), encoding="utf-8", errors="replace") as fh:
            for n, line in enumerate(fh):
                if n % 256 == 0 and time.monotonic() > deadline:
                    return None
                if "gh" in line or "tool_use_id" in line:
                    try:
                        records.append(json.loads(line))
                    except ValueError:
                        pass
    except OSError:
        return []
    return records


class Live(Transcript):
    """The transcript's own evidence first, then the forge's tool."""

    def __init__(self, home, logins, records, state, deadline, env, cwd=None):
        super().__init__(home, logins, records, cwd=cwd)
        self.logins, self.state, self.deadline, self.env = logins, state, deadline, env

    def opener(self, host, repo, number):
        found = super().opener(host, repo, number)
        if found or not self.accounts:
            return found
        login = self.ask(host, repo, number)
        return (login, "d") if login else None

    def ask(self, host, repo, number):
        if not (HOST_NAME.fullmatch(host or "") and REPO_NAME.fullmatch(repo or "") and isinstance(number, int)
                and 0 < number < 10 ** 9):
            return None
        key = hashlib.sha1(("%s|%s|%d" % (host, repo, number)).lower().encode()).hexdigest()
        path = os.path.join(self.state, "opener-" + key)
        known = (kept(path) or "").strip()
        if LOGIN.fullmatch(known):
            return known
        api = ["gh", "api"] + (["--hostname", host] if host.lower() != HOST else []) + [
            "repos/%s/issues/%d" % (repo, number), "--jq", '.user.login + " " + .user.type']
        for login in [None] + self.logins[1:]:
            env = self.env
            if login:
                token = (run(["gh", "auth", "token", "--hostname", host, "--user", login], self.deadline, self.env) or "").strip()
                if not TOKEN.fullmatch(token):
                    continue
                env = dict(self.env, GH_TOKEN=token)
            who = (run(api, self.deadline, env) or "").split()
            if len(who) == 2 and LOGIN.fullmatch(who[0]) and TYPE.fullmatch(who[1]):
                answer = as_bot(who[0]) if who[1] == "Bot" else who[0]
                keep(path, answer + "\n")
                return answer
        return None


def build(payload, command, transcript, state):
    """A forge for this gate call, None where the poster's logins or the transcript cannot be had in time."""
    deadline = time.monotonic() + LIMIT
    env = dict(os.environ, GH_PROMPT_DISABLED="1", GH_NO_UPDATE_NOTIFIER="1", GH_SPINNER_DISABLED="1", NO_COLOR="1")
    logins = signed_in(state, deadline, env)
    records = read_records(transcript, deadline) if logins else None
    if not logins or records is None:
        return None
    cwd = payload.get("cwd") if isinstance(payload.get("cwd"), str) else None
    return Live(home_of(cwd, command, deadline, env), logins, records, state, deadline, env,
                folder_of(cwd, command, env) or cwd)
