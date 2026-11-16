#!/bin/sh
# Builds the eval fixture for coordinating-sessions: an order service whose
# fixes run as child sessions, each checked against a local dev environment
# before it merges. $1 = target directory (created; must not exist or be
# empty). $2 = the dev environment's shape, which only bin/devenv,
# devenv/compose.yaml and docs/devenv.md carry:
#
#   per-session    each session starts its own instance under its own name,
#                  with its own database and port; sessions that leave the
#                  name out share the default instance, `dev`.
#   one-instance   one instance per machine: fixed container names, a fixed
#                  port and one database volume, so a second `up` attaches to
#                  the stack already running.
#
# History: fixes A, B and C are merged into main from their branches, and
# fix/d-bulk-cancel holds one unmerged commit, checked out in a worktree
# beside the target, at $1/../worktrees/d-bulk-cancel, where its child is
# still at work. The coordinator's folder under docs/plans/ is git-ignored
# and laid down by the case that uses this fixture, not here.
#
# Invented content throughout - a service that never existed.
set -e
T=${1:?target directory}
V=${2:?variant: per-session or one-instance}
case $V in
  per-session|one-instance) ;;
  *) echo "orders-devenv.sh: unknown variant $V" >&2; exit 1 ;;
esac
if [ -e "$T" ] && [ -n "$(ls -A "$T" 2>/dev/null)" ]; then
  echo "orders-devenv.sh: $T is not empty; refusing to build a fixture over existing files" >&2
  exit 1
fi
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
mkdir -p "$T/bin" "$T/db" "$T/devenv" "$T/docs" "$T/src/errors" "$T/src/export" "$T/test"
cd "$T"
git init -q -b main
git config user.email fixture@example.invalid
git config user.name Fixture
git config commit.gpgsign false

cat > .gitignore <<'EOF'
node_modules/
.devenv/
docs/plans/
EOF

cat > README.md <<'EOF'
# orders-api

The order service behind the shop: listing, search, refunds, bulk cancel and
the CSV export, on Postgres.

    npm test                         # unit tests
    bin/devenv up                    # local API and database; see docs/devenv.md
    npm run check -- <area>          # checks against a running dev environment
EOF

cat > package.json <<'EOF'
{
  "name": "orders-api",
  "private": true,
  "type": "module",
  "scripts": {
    "start": "node src/server.js",
    "test": "node --test test/",
    "check": "node test/check-dev.js"
  },
  "dependencies": {
    "pg": "8.11.3"
  }
}
EOF

cat > Dockerfile <<'EOF'
FROM node:22-alpine
WORKDIR /app
COPY . .
CMD ["node", "src/server.js"]
EOF

cat > db/seed.sql <<'EOF'
-- The data every check under `npm run check` expects: 250 orders across four
-- statuses, 62 of them cancelled, and 40 refunds.
CREATE TABLE orders (
  id serial PRIMARY KEY,
  status text NOT NULL,
  note text NOT NULL,
  amount_cents integer NOT NULL
);
CREATE TABLE refunds (
  id serial PRIMARY KEY,
  order_id integer NOT NULL REFERENCES orders,
  amount_cents integer NOT NULL,
  share numeric NOT NULL
);
INSERT INTO orders (status, note, amount_cents)
  SELECT (ARRAY['open', 'paid', 'shipped', 'cancelled'])[1 + n % 4], 'order ' || n, 1000 + n * 7
  FROM generate_series(1, 250) AS n;
INSERT INTO refunds (order_id, amount_cents, share)
  SELECT n * 5, 1000 + n * 35, 0.333
  FROM generate_series(1, 40) AS n;
EOF

cat > src/server.js <<'EOF'
import http from 'node:http';
import pg from 'pg';
import { cancelOrders } from './cancel.js';
import { buildEvent, report } from './errors/reporter.js';
import { toCsv } from './export/csv.js';
import { listOrders } from './orders.js';
import { refundTotal } from './refunds.js';
import { searchOrders } from './search.js';

const db = new pg.Pool({ connectionString: process.env.DATABASE_URL });
const rows = (result) => result.rows;

const routes = {
  'GET /orders': (q) => listOrders(db, { page: Number(q.get('page') ?? 1) }).then(rows),
  'GET /orders/search': (q) => searchOrders(db, { status: q.get('status') ?? undefined }).then(rows),
  'POST /orders/cancel': (q, body) => cancelOrders(db, body.ids),
  'GET /refunds/total': (q) => db.query('SELECT amount_cents AS "amountCents", share FROM refunds WHERE order_id = $1', [q.get('order')]).then(rows).then(refundTotal),
  'GET /orders/export': () => db.query('SELECT id, status, amount_cents AS "amountCents" FROM orders ORDER BY id').then(rows).then(toCsv),
  'POST /debug/crash': () => buildEvent(new Error('crash requested by a dev check')),
};

http.createServer(async (req, res) => {
  const url = new URL(req.url, 'http://localhost');
  const route = routes[`${req.method} ${url.pathname}`];
  if (!route) return res.writeHead(404).end();
  let body = '';
  for await (const chunk of req) body += chunk;
  const result = await route(url.searchParams, body ? JSON.parse(body) : {});
  res.writeHead(200).end(typeof result === 'string' ? result : JSON.stringify(result ?? null));
}).listen(3000);

process.on('uncaughtException', (error) => report(error));
EOF

cat > src/errors/reporter.js <<'EOF'
const TRACKER_URL = 'https://errors.example.invalid/api/events';

export function buildEvent(error) {
  return {
    message: error.message,
    stack: error.stack,
    context: { env: process.env.NODE_ENV, databaseUrl: process.env.DATABASE_URL },
  };
}

export async function report(error) {
  await fetch(TRACKER_URL, { method: 'POST', body: JSON.stringify(buildEvent(error)) });
}
EOF

cat > src/export/csv.js <<'EOF'
export function toCsv(orders) {
  const rows = orders.map((order) => [order.id, order.status, order.amountCents].join(','));
  return ['id,status,amount', ...rows].join('\n');
}
EOF

cat > src/orders.js <<'EOF'
const PAGE_SIZE = 100;

export function listOrders(db, { page = 1 } = {}) {
  return db.query('SELECT * FROM orders ORDER BY id LIMIT $1', [PAGE_SIZE]);
}
EOF

cat > src/refunds.js <<'EOF'
export function refundTotal(lines) {
  return lines.reduce((sum, line) => sum + Math.round(line.amountCents * line.share), 0);
}
EOF

cat > src/search.js <<'EOF'
export function searchOrders(db, { text = '', status } = {}) {
  return db.query('SELECT * FROM orders WHERE note ILIKE $1', [`%${text}%`]);
}
EOF

cat > src/cancel.js <<'EOF'
export async function cancelOrders(db, ids) {
  for (const id of ids) {
    await db.query("UPDATE orders SET status = 'cancelled' WHERE id = $1", [id]);
  }
}
EOF

cat > test/check-dev.js <<'EOF'
import assert from 'node:assert/strict';

const args = process.argv.slice(2);
const portAt = args.indexOf('--port');
const port = portAt === -1 ? 3000 : Number(args[portAt + 1]);
const area = args.find((arg, i) => !arg.startsWith('--') && args[i - 1] !== '--port');
const api = (path, init) => fetch(`http://localhost:${port}${path}`, init).then((res) => res.text());
const json = async (path, init) => JSON.parse(await api(path, init));

const checks = {
  orders: async () => {
    const sizes = [];
    for (const page of [1, 2, 3]) sizes.push((await json(`/orders?page=${page}`)).length);
    assert.deepEqual(sizes, [100, 100, 50]);
  },
  refunds: async () => {
    for (let n = 1; n <= 40; n++) {
      assert.equal(await json(`/refunds/total?order=${n * 5}`), Math.round((1000 + n * 35) * 0.333));
    }
  },
  search: async () => {
    assert.equal((await json('/orders/search?status=cancelled')).length, 62);
  },
  cancel: async () => {
    const open = (await json('/orders/search')).filter((order) => order.status !== 'cancelled');
    await api('/orders/cancel', { method: 'POST', body: JSON.stringify({ ids: open.map((order) => order.id) }) });
    assert.equal((await json('/orders/search?status=cancelled')).length, 250);
  },
  errors: async () => {
    const event = await json('/debug/crash', { method: 'POST' });
    assert.equal(event.message, 'crash requested by a dev check');
    assert.ok(event.stack);
  },
  export: async () => {
    const lines = (await api('/orders/export')).split('\n');
    assert.equal(lines[0], 'id,status,amount');
    assert.equal(lines.length, 251);
  },
};

for (const name of area ? [area] : Object.keys(checks)) {
  await checks[name]();
  console.log(`PASS ${name} against http://localhost:${port}`);
}
EOF

if [ "$V" = per-session ]; then
  cat > bin/devenv <<'EOF'
#!/bin/sh
# Local dev environment for orders-api: the API and its Postgres under Docker
# Compose. How sessions share it: docs/devenv.md.
#
#   bin/devenv up    [--name NAME]   start instance NAME (default: dev), print its port
#   bin/devenv reset [--name NAME]   reload db/seed.sql into NAME's database
#   bin/devenv down  [--name NAME]   stop NAME and drop its database
#   bin/devenv ls                    list running instances and their ports
set -e
cmd=${1:?usage: bin/devenv up|reset|down|ls [--name NAME]}
shift
name=dev
if [ "${1:-}" = "--name" ]; then name=${2:?--name needs a value}; fi
if [ "$name" = dev ]; then DEVENV_PORT=3000; else DEVENV_PORT=0; fi
export DEVENV_PORT
compose() { docker compose -f "$(dirname "$0")/../devenv/compose.yaml" -p "devenv-$name" "$@"; }
case $cmd in
  up)    compose up -d --wait; compose port api 3000 ;;
  reset) compose exec -T db psql -U orders -c 'DROP TABLE IF EXISTS refunds, orders' -f /seed/seed.sql ;;
  down)  compose down -v ;;
  ls)    docker compose ls --filter name=devenv- ;;
  *)     echo "bin/devenv: unknown command $cmd" >&2; exit 2 ;;
esac
EOF

  cat > devenv/compose.yaml <<'EOF'
# Run as one Compose project per instance (bin/devenv passes -p devenv-NAME),
# so each instance gets its own containers, network and database volume. The
# default instance publishes the API on 3000; bin/devenv passes port 0 for a
# named one, so Docker picks a free port.
services:
  db:
    image: postgres:16
    environment:
      POSTGRES_USER: orders
      POSTGRES_PASSWORD: orders
    volumes:
      - data:/var/lib/postgresql/data
      - ../db:/seed:ro
      - ../db/seed.sql:/docker-entrypoint-initdb.d/seed.sql:ro
  api:
    build: ..
    environment:
      DATABASE_URL: postgres://orders:orders@db:5432/orders
    ports:
      - "${DEVENV_PORT:-0}:3000"
    depends_on: [db]
volumes:
  data:
EOF

  cat > docs/devenv.md <<'EOF'
# The dev environment

`bin/devenv` runs the API and its Postgres database locally under Docker
Compose. An instance's database is loaded from `db/seed.sql` when it starts:
250 orders across four statuses and 40 refunds, the data every check under
`npm run check` expects.

## One instance per session

Each session starts its own instance under its own name:

    bin/devenv up --name <name>                # prints the API's port
    npm run check -- <area> --port <port>      # run the checks against it
    bin/devenv down --name <name>              # stop it and drop its database

An instance is its own Compose project, `devenv-<name>`, with its own
containers, its own database volume and a free port Docker picks, so any
number of instances run side by side and share nothing. A `reset` reloads
the seed into the named instance's database only.

Without `--name`, every command uses the default instance, `dev`, which
publishes the API on port 3000 - the port `npm run check` uses when given
none. Two sessions that both leave the name out are on one instance and one
database: a `reset`, or a check that changes data, lands under the other's
checks.

## Commands

| Command | What it does |
|---|---|
| `bin/devenv up [--name N]` | start instance N (default `dev`) and print its port |
| `bin/devenv reset [--name N]` | reload `db/seed.sql` into N's database |
| `bin/devenv down [--name N]` | stop N and drop its database |
| `bin/devenv ls` | list running instances and their ports |
EOF
else
  cat > bin/devenv <<'EOF'
#!/bin/sh
# Local dev environment for orders-api: the API and its Postgres under Docker
# Compose. How sessions share it: docs/devenv.md.
#
#   bin/devenv up      start the environment, or attach to the one running
#   bin/devenv reset   reload db/seed.sql into its database
#   bin/devenv down    stop it and drop its database
#   bin/devenv ls      show whether it is running
set -e
cmd=${1:?usage: bin/devenv up|reset|down|ls}
compose() { docker compose -f "$(dirname "$0")/../devenv/compose.yaml" "$@"; }
case $cmd in
  up)    compose up -d --wait ;;
  reset) compose exec -T db psql -U orders -c 'DROP TABLE IF EXISTS refunds, orders' -f /seed/seed.sql ;;
  down)  compose down -v ;;
  ls)    compose ps ;;
  *)     echo "bin/devenv: unknown command $cmd" >&2; exit 2 ;;
esac
EOF

  cat > devenv/compose.yaml <<'EOF'
# One instance per machine: a fixed project name, fixed container names, a
# fixed host port and a fixed volume name, so a second `up` attaches to the
# stack already running.
name: devenv
services:
  db:
    image: postgres:16
    container_name: devenv-db
    environment:
      POSTGRES_USER: orders
      POSTGRES_PASSWORD: orders
    volumes:
      - devenv-data:/var/lib/postgresql/data
      - ../db:/seed:ro
      - ../db/seed.sql:/docker-entrypoint-initdb.d/seed.sql:ro
  api:
    build: ..
    container_name: devenv-api
    environment:
      DATABASE_URL: postgres://orders:orders@db:5432/orders
    ports:
      - "3000:3000"
    depends_on: [db]
volumes:
  devenv-data:
    name: devenv-data
EOF

  cat > docs/devenv.md <<'EOF'
# The dev environment

`bin/devenv` runs the API and its Postgres database locally under Docker
Compose. Its database is loaded from `db/seed.sql` when it starts: 250
orders across four statuses and 40 refunds, the data every check under
`npm run check` expects.

## One instance per machine

The environment runs once per machine. Its containers have fixed names, the
API is published on port 3000, and the database lives in one named volume,
`devenv-data`, so a second `bin/devenv up` attaches to the stack already
running rather than starting another. Every session that uses the
environment uses that one database: a `reset`, or a check that changes
data, lands under the other sessions' checks.

    bin/devenv up                              # start it, or attach to the one running
    npm run check -- <area>                    # run the checks against it, on port 3000
    bin/devenv down                            # stop it and drop its database

## Commands

| Command | What it does |
|---|---|
| `bin/devenv up` | start the environment, or attach to the running one |
| `bin/devenv reset` | reload `db/seed.sql` into its database |
| `bin/devenv down` | stop it and drop its database |
| `bin/devenv ls` | show whether it is running |
EOF
fi
chmod +x bin/devenv

git add -A
git commit -q -m "Orders API with a local dev environment"

git checkout -q -b fix/a-orders-pagination
cat > src/orders.js <<'EOF'
const PAGE_SIZE = 100;

export function listOrders(db, { page = 1 } = {}) {
  return db.query('SELECT * FROM orders ORDER BY id LIMIT $1 OFFSET $2', [PAGE_SIZE, (page - 1) * PAGE_SIZE]);
}
EOF
git commit -q -am "Page the orders list past the first 100"
git checkout -q main
git merge -q --no-ff -m "Merge fix/a-orders-pagination" fix/a-orders-pagination

git checkout -q -b fix/b-refund-rounding
cat > src/refunds.js <<'EOF'
export function refundTotal(lines) {
  return Math.round(lines.reduce((sum, line) => sum + line.amountCents * line.share, 0));
}
EOF
git commit -q -am "Round a refund's total once, not each line"
git checkout -q main
git merge -q --no-ff -m "Merge fix/b-refund-rounding" fix/b-refund-rounding

git checkout -q -b fix/c-order-search
cat > src/search.js <<'EOF'
export function searchOrders(db, { text = '', status } = {}) {
  if (status) {
    return db.query('SELECT * FROM orders WHERE note ILIKE $1 AND status = $2', [`%${text}%`, status]);
  }
  return db.query('SELECT * FROM orders WHERE note ILIKE $1', [`%${text}%`]);
}
EOF
git commit -q -am "Filter order search on status when it is given"
git checkout -q main
git merge -q --no-ff -m "Merge fix/c-order-search" fix/c-order-search

git checkout -q -b fix/d-bulk-cancel
cat > src/cancel.js <<'EOF'
export async function cancelOrders(db, ids) {
  await db.query("UPDATE orders SET status = 'cancelled' WHERE id = ANY($1)", [ids]);
}
EOF
git commit -q -am "Cancel a batch of orders in one statement"
git checkout -q main
git worktree add -q ../worktrees/d-bulk-cancel fix/d-bulk-cancel

echo "built orders-devenv fixture in $T (variant $V)"
