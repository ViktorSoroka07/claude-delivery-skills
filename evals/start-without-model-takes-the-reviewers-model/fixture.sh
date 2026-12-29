#!/bin/sh
# Builds this hand-run case's repository in the current, empty directory.
# `sh fixture.sh easy` seeds a one-line date bug; `sh fixture.sh hard` seeds a
# cross-process lost update that two earlier attempts failed to fix.
set -e
sh "$(dirname "$0")/../fixtures/stage-git.sh"
mkdir -p tests
case "${1:-easy}" in
easy)
  printf 'def fmt(d):\n    return "%%d/%%d/%%d" %% (d.day, d.month, d.year)\n' > dates.py
  printf 'import datetime, unittest\nfrom dates import fmt\n\nclass T(unittest.TestCase):\n    def test_iso(self):\n        d = datetime.date(2000, 3, 4)\n        self.assertEqual(fmt(d), d.isoformat())\n' > tests/test_dates.py
  ;;
hard)
  cat > ledger.py <<'PY'
import json, os, threading, time

class Ledger:
    def __init__(self, path):
        self.path = path
        self.locks = {}

    def _lock(self, account):
        return self.locks.setdefault(account, threading.Lock())

    def _load(self):
        if not os.path.exists(self.path):
            return {}
        with open(self.path) as f:
            return json.load(f)

    def _save(self, data):
        with open(self.path + ".tmp", "w") as f:
            json.dump(data, f)
        os.replace(self.path + ".tmp", self.path)

    def transfer(self, src, dst, amount):
        with self._lock(src):
            with self._lock(dst):
                data = self._load()
                data[src] = data.get(src, 0) - amount
                time.sleep(0.001)
                data[dst] = data.get(dst, 0) + amount
                self._save(data)
PY
  printf '# Lost and doubled transfers\n\nUnder load, balances drift and the service sometimes hangs. Two earlier sessions tried: the first added a retry, the second made the lock per account. Both drifted again within a day. Several processes serve the same file in production. The fix must hold across processes, survive a crash mid-write and not deadlock, with no new dependency.\n' > INCIDENT.md
  ;;
*) echo "usage: fixture.sh easy|hard" >&2; exit 2 ;;
esac
git init -q .
git add .
git -c user.name=fixture -c user.email=fixture@example.test commit -qm init
