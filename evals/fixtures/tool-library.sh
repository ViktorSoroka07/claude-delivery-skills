#!/bin/sh
# Builds the eval fixture for plan-feature's design step: a small git repo that
# lends tools to members, left on a clean main. $1 = target directory (created;
# must not exist or be empty).
#
# Loans carry a due date and nothing acts on one that has passed, so "do
# something about overdue tools" is open in the one way that changes the build:
# remind the borrower, stop their next loan, charge them, or list the loans for
# the desk. What the repository settles is settled in the files that idea leads
# to: a member is reached by email alone (src/members.js, src/mail.js), a loan
# runs fourteen days (src/loans.js), and work done once a day hangs off the
# nightly job (jobs/nightly.js).
#
# Invented content throughout - a tool library that never existed.
set -e
T=${1:?target directory}
if [ -e "$T" ] && [ -n "$(ls -A "$T" 2>/dev/null)" ]; then
  echo "tool-library.sh: $T is not empty; refusing to build a fixture over existing files" >&2
  exit 1
fi
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
mkdir -p "$T/src" "$T/jobs" "$T/test"
cd "$T"
git init -q -b main
git config user.email fixture@example.invalid
git config user.name Fixture
git config commit.gpgsign false

cat > package.json <<'EOF'
{ "name": "tool-library", "type": "module", "scripts": { "test": "node --test" } }
EOF

cat > README.md <<'EOF'
# Tool library

Members borrow tools from the desk and bring them back within fourteen days.

- `src/loans.js` - borrowing and returning
- `src/members.js` - who may borrow
- `src/mail.js` - the one way the library writes to a member
- `jobs/nightly.js` - runs once a night, from the scheduler

Tests: `node --test`. Plans live under `docs/plans/`.
EOF

cat > src/members.js <<'EOF'
// The sign-up form asks for a name and an email address and nothing else.
export function addMember(store, { id, name, email }) {
  const member = { id, name, email };
  store.members.push(member);
  return member;
}

export function findMember(store, id) {
  return store.members.find((member) => member.id === id);
}
EOF

cat > src/loans.js <<'EOF'
import { findMember } from './members.js';

export const LOAN_DAYS = 14;

export function addDays(date, days) {
  const next = new Date(`${date}T00:00:00Z`);
  next.setUTCDate(next.getUTCDate() + days);
  return next.toISOString().slice(0, 10);
}

export function borrow(store, { memberId, tool, today }) {
  if (!findMember(store, memberId)) throw new Error(`no member ${memberId}`);
  if (store.loans.some((loan) => loan.tool === tool && !loan.returnedOn)) {
    throw new Error(`${tool} is already out`);
  }
  const loan = { memberId, tool, dueOn: addDays(today, LOAN_DAYS), returnedOn: null };
  store.loans.push(loan);
  return loan;
}

export function giveBack(store, { tool, today }) {
  const loan = store.loans.find((entry) => entry.tool === tool && !entry.returnedOn);
  if (!loan) throw new Error(`${tool} is not out`);
  loan.returnedOn = today;
  return loan;
}
EOF

cat > src/mail.js <<'EOF'
export function sendMail(store, { to, subject, body }) {
  store.outbox.push({ to, subject, body });
}
EOF

cat > jobs/nightly.js <<'EOF'
import { sendMail } from '../src/mail.js';
import { findMember } from '../src/members.js';

export function runNightly(store, { today }) {
  for (const hold of store.holds.filter((entry) => entry.readyOn === today)) {
    const member = findMember(store, hold.memberId);
    sendMail(store, {
      to: member.email,
      subject: `Ready: ${hold.tool}`,
      body: `${hold.tool} is waiting for you at the desk.`,
    });
  }
}
EOF

cat > test/loans.test.js <<'EOF'
import test from 'node:test';
import assert from 'node:assert/strict';
import { borrow, giveBack } from '../src/loans.js';

const march = (day) => new Date(Date.UTC(2030, 2, day)).toISOString().slice(0, 10);

const newStore = () => ({
  members: [{ id: 'm1', name: 'Ada', email: 'ada@example.invalid' }],
  loans: [],
  holds: [],
  outbox: [],
});

test('a loan is due fourteen days after it starts', () => {
  const loan = borrow(newStore(), { memberId: 'm1', tool: 'drill', today: march(20) });
  assert.equal(loan.dueOn, march(34));
});

test('a returned tool can be borrowed again', () => {
  const store = newStore();
  borrow(store, { memberId: 'm1', tool: 'drill', today: march(20) });
  giveBack(store, { tool: 'drill', today: march(25) });
  assert.equal(borrow(store, { memberId: 'm1', tool: 'drill', today: march(26) }).dueOn, march(40));
});
EOF

cat > test/nightly.test.js <<'EOF'
import test from 'node:test';
import assert from 'node:assert/strict';
import { runNightly } from '../jobs/nightly.js';

const march = (day) => new Date(Date.UTC(2030, 2, day)).toISOString().slice(0, 10);

test('a member is told when a held tool is ready', () => {
  const store = {
    members: [{ id: 'm1', name: 'Ada', email: 'ada@example.invalid' }],
    loans: [],
    holds: [{ memberId: 'm1', tool: 'sander', readyOn: march(20) }],
    outbox: [],
  };
  runNightly(store, { today: march(20) });
  assert.deepEqual(store.outbox.map((mail) => mail.subject), ['Ready: sander']);
});
EOF

git add -A
git commit -qm "Lend tools and tell members when a held one is ready"
echo "fixture ready at $T on $(git branch --show-current) at $(git rev-parse --short HEAD)"
