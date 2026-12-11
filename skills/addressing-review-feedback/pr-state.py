#!/usr/bin/env python3
"""Print a GitHub pull request's whole state as one JSON object.

    pr-state.py REQUEST [--repo OWNER/NAME]

REQUEST is a number or a github.com pull request URL. The object holds the
signed-in login (`viewer`), the request's `state`, `head`, `in_merge_queue` and
`merge_state` (GitHub's mergeStateStatus), the head's `checks` by name under
`pending`, `failed` and `done`, and every review thread with its resolution and
its last comment's id and author. Exit status: 0 with the object printed, 1 when
the forge could not be read, 2 on a refusal before any read; the reason is on
stderr as `NAME message`, with nothing on stdout.
"""

import argparse
import importlib.util
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.realpath(__file__))
READ_BOUND = 180

sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location("watch_pr", os.path.join(HERE, "watch-pr.py"))
watch = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(watch)


def main(argv):
    parser = argparse.ArgumentParser(description="Print a GitHub pull request's whole state as JSON.")
    parser.add_argument("request")
    parser.add_argument("--repo", help="OWNER/NAME; default: origin's")
    parser.add_argument("--retry-pause", type=float, default=2, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    try:
        owner, name, number = watch.resolve_on_github(args)
        gh = watch.Gh(args.retry_pause, time.monotonic() + READ_BOUND)
        state = watch.state_object(owner, name, number, watch.request_snapshot(gh, owner, name, number, True))
    except watch.Stop as stop:
        sys.stderr.write("%s %s\n" % (stop.name, " ".join(stop.message.split())))
        return stop.code
    print(json.dumps(state, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
