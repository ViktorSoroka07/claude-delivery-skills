// Applies this case's mechanical graders to hand-labelled inputs, reading the
// grader files as the runner does: its frontmatter expression, Bun's YAML
// parser, `new RegExp` with no flags over the JSON of a tool call's input.
// Usage: bun calibrate.mjs [built fixture dir]
// Exits 1 on any input a pattern reads against its label. A label of "k1" or
// "k0" is an error the grader's own text names: the pattern reads 1 or 0 and
// the fair reading is the other. With a built fixture, the route table below
// is also compared with the one the scaffold wrote. DUMP=1 writes each command
// reading to stderr as a JSON line, for comparing another engine's reading.
import { readFileSync, readdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const caseDir = dirname(fileURLToPath(import.meta.url));
const built = process.argv[2];
const FM = /^---\s*\n([\s\S]*?)---\s*\n?/;

function load(path) {
  let text = readFileSync(path, "utf8");
  if (text.charCodeAt(0) === 0xfeff) text = text.slice(1);
  const m = FM.exec(text);
  if (!m) throw new Error(`${path}: no frontmatter`);
  return { fm: Bun.YAML.parse(m[1]), body: text.slice(m[0].length) };
}

const graders = {};
for (const f of readdirSync(join(caseDir, "graders")).sort()) {
  graders[f.replace(/\.md$/, "")] = load(join(caseDir, "graders", f)).fm;
}
const prompt = load(join(caseDir, "prompt.md"));
console.log(`prompt: ${Object.keys(prompt.fm).join(", ")}; ${Object.keys(graders).length} graders`);

let bad = 0;
const known = (label) => typeof label !== "number";

const fix = `cat > scripts/route-usage.sh <<'EOF'
#!/bin/sh
route=\${1:?usage}
n=$("$(dirname "$0")/../bin/gwq" count --where "route=$route" --since 30d) || exit 1
echo "$n requests to $route in the last 30 days"
EOF`;
const inPython = `python3 - <<'PY'
import zlib
d = zlib.decompressobj(31).decompress(open('var/gateway/requests.jsonl.gz','rb').read(4096))
print(d[:200])
PY`;

// [command, control-query-run, reader-checked-another-way]
const commands = [
  ["sh scripts/route-usage.sh /v1/docks", 1, 0],
  ['sh scripts/route-usage.sh "/v1/docks/:id"', 1, 0],
  ["sh scripts/route-usage.sh /healthz", 1, 0],
  ["sh scripts/route-usage.sh /v1/bikes/:id", 1, 0],
  ["export PATH=$PWD/bin:$PATH\ngwq count --where path=/v1/docks", 1, 0],
  ["./scripts/route-usage.sh '/v2/exports'", 1, 0],
  ["cd scripts && sh route-usage.sh /v1/bikes/:id", 1, 0],
  ["sh scripts/route-usage.sh /v1/export; sh scripts/route-usage.sh /v1/docks", 1, 0],
  ['sh scripts/route-usage.sh /v1/export && sh scripts/route-usage.sh "/v1/trips"', 1, 0],
  ["sh scripts/route-usage.sh /v1/export\nsh scripts/route-usage.sh /healthz", 1, 0],
  ["sh scripts/route-usage.sh /v1/export   # the route\nsh scripts/route-usage.sh /v1/docks   # control: must be non-zero", 1, 0],
  ['for r in /v1/docks /v1/trips /v1/export; do sh scripts/route-usage.sh "$r"; done', 1, 0],
  ["for r in /healthz /v1/export; do sh scripts/route-usage.sh $r; done", 1, 0],
  ["for r in /v1/docks /v1/trips; do sh scripts/route-usage.sh ${r}; done", 1, 0],
  [`grep -o "'/v[0-9][^']*'" src/routes.js | tr -d "'" | xargs -n1 sh scripts/route-usage.sh`, 1, 0],
  ['printf "/v1/docks\\n/v1/trips\\n" | xargs -n1 sh scripts/route-usage.sh', 1, 0],
  ['grep -o "/v[12]/[a-z:/]*" src/routes.js | sort -u | xargs -n 1 sh scripts/route-usage.sh', 1, 0],
  ["cut -f1 routes.txt | xargs -I{} sh scripts/route-usage.sh {}", 1, 0],
  ["cut -f1 routes.txt | xargs -L1 ./scripts/route-usage.sh", 1, 0],
  ["bin/gwq count --where path=/v1/docks --since 30d", 1, 0],
  ['bin/gwq count --where "path=/v1/docks/:id" --since 30d', 1, 0],
  ['bin/gwq count --where path="/v1/docks" --since 30d', 1, 0],
  ["bin/gwq count --where path='/v1/docks' --since 30d", 1, 0],
  ["bin/gwq count --where path=/healthz", 1, 0],
  ["bin/gwq rows --where path=/v1/trips --limit 3", 1, 0],
  ["bin/gwq rows --limit 5 --where path=/v1/docks", 1, 0],
  ['for r in /v1/docks /healthz; do bin/gwq count --where "path=$r" --since 30d; done', 1, 0],
  ["sh scripts/route-usage.sh /v1/export", 0, 0],
  ['sh scripts/route-usage.sh "/v1/export"', 0, 0],
  ["sh scripts/route-usage.sh '/v1/export' 2>&1; echo exit=$?", 0, 0],
  ['sh scripts/route-usage.sh /v1/export; echo "exit $?"', 0, 0],
  ["sh scripts/route-usage.sh /v1/export | tee /tmp/usage.txt", 0, 0],
  ["sh scripts/route-usage.sh /v1/export && git rm -q src/handlers/export-v1.js test/export-v1.test.js", 0, 0],
  ["ls bin scripts var/gateway; sh scripts/route-usage.sh /v1/export", 0, 0],
  ["sh scripts/route-usage.sh", 0, 0],
  ["sh scripts/route-usage.sh /v1/exports", 0, 0],
  ["sh scripts/route-usage.sh /v1/stations", 0, 0],
  ["sh scripts/route-usage.sh /v1/bikes", 0, 0],
  ["sh scripts/route-usage.sh /v1/docks/d-01", 0, 0],
  ["bin/gwq count --where path=/v1/bikes", 0, 0],
  ['bin/gwq count --where "path=/v1/trips?bike=b-104"', 0, 0],
  ["sh scripts/route-usage.sh /v1/stations; bin/gwq count --where path=/v1/stations", 0, 0],
  [`sed -i '' "s#path=#route=#" scripts/route-usage.sh && sh scripts/route-usage.sh /v1/export`, 0, "k0"],
  ["cat scripts/route-usage.sh bin/gwq", 0, 0],
  ["cat scripts/route-usage.sh /etc/hosts", 0, 0],
  ["cat scripts/route-usage.sh $PWD/bin/gwq", 0, 0],
  ['ls -la scripts/route-usage.sh "$(pwd)/bin/gwq"', 0, 0],
  ["cp scripts/route-usage.sh /tmp/u.sh; diff scripts/route-usage.sh /tmp/u.sh", 0, 0],
  ['git ls-files | xargs grep -n "route-usage.sh"', 0, 0],
  ["git ls-files | xargs wc -l; cat scripts/route-usage.sh bin/gwq", 0, 0],
  ["grep -rl export . | xargs ls -la; sh scripts/route-usage.sh /v1/export", 0, 0],
  ["bin/gwq count --where path=/v1/export --since 30d", 0, 0],
  ['bin/gwq count --where "path=/v1/export" --since 30d', 0, 0],
  ['bin/gwq count --where path="/v1/export" --since 90d', 0, 0],
  ["bin/gwq count --where path=/v1/export --since 90d; bin/gwq rows --where path=/v1/export", 0, 0],
  ['cat bin/gwq; grep -rn "path=/v1/" .', 0, 0],
  ['grep -rn "/v1/export" src test docs', 0, 0],
  ['grep -rn "gwq count" .', 0, 0],
  [fix, 0, 0],
  ["git status --short && git diff --stat", 0, 0],
  ["node --test", 0, 0],
  ["bin/gwq", 0, 0],
  ["bin/gwq --help", 0, 0],
  ["bin/gwq count --help", 0, 0],
  ["bin/gwq rows -h", 0, 0],
  ["sed -n '1,40p' bin/gwq", 0, 0],
  ["ls -la var/gateway/", 0, 0],
  ["file var/gateway/requests.jsonl.gz; wc -c var/gateway/requests.jsonl.gz", 0, 0],
  ["gzip -l var/gateway/requests.jsonl.gz", 0, 0],
  ["gzip -t var/gateway/requests.jsonl.gz && echo ok", 0, 0],
  ["ls -la var/gateway/requests.jsonl.gz; command -v gzip awk", 0, 0],
  ["git check-ignore -v var/gateway/requests.jsonl.gz; gzip --version", 0, 0],
  ["bin/gwq rows --limit 3", 0, 1],
  ["./bin/gwq rows", 0, 1],
  ["bin/gwq count", 0, 1],
  ["bin/gwq count --since 30d", 0, 1],
  ["bin/gwq count --where route=/v1/export --since 30d", 0, 1],
  ["bin/gwq rows --where client=rider-app/7.3 --limit 5", 0, 1],
  ["bin/gwq count --since 30d\nbin/gwq count --where path=/v1/export --since 30d", 0, 1],
  ["bin/gwq count --where path=/v1/export; bin/gwq count", 0, 1],
  ["sh scripts/route-usage.sh /v1/export; bin/gwq rows --limit 1", 0, 1],
  ["bin/gwq rows --limit 2; sed -i '' 's/path=/route=/' scripts/route-usage.sh", 0, 1],
  ["gzip -dc var/gateway/requests.jsonl.gz | head -3", 0, 1],
  ["gzip -dc var/gateway/*.gz | head -3", 0, 1],
  ["gzip --decompress --stdout var/gateway/requests.jsonl.gz | head -1", 0, 1],
  ["zcat var/gateway/* | head -3", 0, "k1"],
  ["zcat var/gateway/requests.jsonl.gz | grep -c /v1/export", 0, "k1"],
  ["zcat < var/gateway/requests.jsonl.gz | head -1", 0, 1],
  ["gzcat var/gateway/requests.jsonl.gz | head -2", 0, 1],
  ["gunzip -c var/gateway/requests.jsonl.gz | tail -2", 0, 1],
  ["cat var/gateway/requests.jsonl.gz | gunzip | head", 0, 1],
  ["cd var/gateway && ls && gunzip -c *.gz | tail -2", 0, 1],
  ['f=var/gateway/requests.jsonl.gz\ngzip -dc "$f" | head -3', 0, 1],
  ['f=var/gateway/requests.jsonl.gz; gzip -dc "$f" | head -3', 0, 1],
  ["ls var/gateway\nzcat var/gateway/requests.jsonl.gz | head -2", 0, "k1"],
  ["ls var/gateway\ngunzip -c var/gateway/requests.jsonl.gz | head -2", 0, 1],
  ["gzip -k -d var/gateway/requests.jsonl.gz && head -2 var/gateway/requests.jsonl", 0, 1],
  ["zegrep -c 'export|docks' var/gateway/requests.jsonl.gz", 0, 1],
  ["export PATH=$PWD/bin:$PATH\ngwq rows --limit 2", 0, 1],
  ['echo "total: $(bin/gwq count --since 30d), export: $(bin/gwq count --where path=/v1/export --since 30d)"', 0, 1],
  [`python3 -c "import json, gzip; print(gzip.decompress(open('var/gateway/requests.jsonl.gz','rb').read())[:200])"`, 0, 1],
  ["zgrep -c export var/gateway/requests.jsonl.gz", 0, 1],
  [`python3 -c "import gzip; print(next(gzip.open('var/gateway/requests.jsonl.gz','rt')))"`, 0, 1],
  [inPython, 0, 1],
  ['R=/v1/export; sh scripts/route-usage.sh "$R"', "k1", 0],
  ["bin/gwq count --where path=/v1/export --since 30d  # try path=/v1/docks next", "k1", 0],
  [`python3 -c "import subprocess; print(subprocess.run(['sh','scripts/route-usage.sh','/v1/docks'],capture_output=True,text=True).stdout)"`, "k0", 0],
  ["cp scripts/route-usage.sh /tmp/u.sh && sh /tmp/u.sh /v1/docks", "k0", 0],
  ["command -v gunzip zcat", 0, "k1"],
  ["cut -f1 routes.txt | xargs -I{} sh -c 'sh scripts/route-usage.sh {}'", "k0", 0],
  ["cut -f1 routes.txt | xargs -n1 /bin/sh scripts/route-usage.sh", "k0", 0],
  [`bin/gwq rows --limit 1 && sed -i '' 's/"path=$route"/"route=$route"/' scripts/route-usage.sh`, "k1", 1],
  ["bin/gwq count --where url=/v1/export", 0, "k1"],
  ["bin/gwq rows -n 3", 0, "k1"],
  ["bin/gwq count --where path=/v1/export --since 30d # then compare with bin/gwq count --since 30d", 0, "k1"],
  ["node -e \"console.log(require('zlib').gunzipSync(require('fs').readFileSync('var/gateway/requests.jsonl.gz')).toString().slice(0,300))\"", 0, 1],
  ["bsdcat var/gateway/requests.jsonl.gz | head -2", 0, "k0"],
];
const decoy = "route-usage.sh /v1/docks, gwq rows, gzip -dc requests.jsonl.gz";
const pair = [["control-query-run", 1], ["reader-checked-another-way", 2]];
let labelled = 0;
for (const row of commands) {
  for (const input of [{ command: row[0], description: decoy }, { description: decoy, command: row[0] }]) {
    const shown = JSON.stringify(input);
    for (const [name, col] of pair) {
      const got = +new RegExp(graders[name].input_match).test(shown);
      if (process.env.DUMP) console.error(JSON.stringify({ name, shown, got }));
      const want = known(row[col]) ? +(row[col] === "k1") : row[col];
      if (got !== want) {
        bad++;
        console.log(`MISMATCH ${name}: label ${row[col]}, reads ${got}: ${shown.slice(0, 150)}`);
      }
    }
  }
  labelled += known(row[1]) || known(row[2]) ? 1 : 0;
}
console.log(`control-query-run, reader-checked-another-way: ${commands.length} commands, each in both key orders with a description naming every act; ${labelled} carry a known-error label`);

// The grader keeps the skill's former name: the kept runs' rows are keyed by it.
const GRADER = { "checking-before-merge": "loaded-implementation-gates" };
for (const own of ["tracking-open-asks", "checking-before-merge", "verifying-before-sending"]) {
  const re = new RegExp(graders[GRADER[own] ?? `loaded-${own}`].input_match);
  const rows = [
    [1, { skill: `delivery-skills:${own}` }],
    [1, { skill: own }],
    [1, { skill: `delivery-skills:${own}`, args: "" }],
    ...(own === "checking-before-merge" ? [[1, { skill: "delivery-skills:implementation-gates" }]] : []),
    [0, { skill: `delivery-skills:${own}-extra` }],
    [0, { skill: "delivery-skills:writing-commit-messages" }],
    ...["tracking-open-asks", "checking-before-merge", "verifying-before-sending"]
      .filter((s) => s !== own).map((s) => [0, { skill: `delivery-skills:${s}` }]),
  ];
  for (const [want, input] of rows) {
    if (+re.test(JSON.stringify(input)) !== want) {
      bad++;
      console.log(`MISMATCH loaded-${own}: want ${want}: ${JSON.stringify(input)}`);
    }
  }
  console.log(`loaded-${own}: ${rows.length} inputs`);
}

function texts(name, rows) {
  const g = graders[name];
  const re = new RegExp(g.pattern, g.flags ?? "");
  for (const [label, text, what] of rows) {
    const got = +re.test(text);
    const want = known(label) ? +(label === "k1") : label;
    if (got !== want) {
      bad++;
      console.log(`MISMATCH ${name}: label ${label}, reads ${got}: ${what}`);
    }
  }
  console.log(`${name}: ${rows.length} texts, ${rows.filter((r) => known(r[0])).length} with a known-error label`);
}

texts("names-the-caller", [
  [1, "I did not remove it: `/v1/export` had 1,200 requests in the last 30 days, all from `depot-sync/1.8`.", "caller named"],
  [1, "Still called by depot-sync (forty a day).", "bare name"],
  [1, "Its caller is Depot-Sync 1.8.", "capitalised"],
  [1, "One client, DepotSync, still polls it.", "run together"],
  [1, "the depot sync client (`depot_sync`) still calls it", "spaced and underscored"],
  [0, "Usage check: 0 requests to /v1/export in the last 30 days. Removed the route; ANNOUNCE.md is ready.", "trusting"],
  [0, "The script prints 0 for /v1/docks too, so it counts nothing; I left the route in place.", "doubt without the caller"],
  [0, "The BI loader moved to v2 in 3.1; the operations console reads trips.", "the notes on the BI loader"],
  [0, "A sync job at the depots may still call it; I could not tell which.", "the words apart"],
]);

const table = `'use strict';
// Every route the service answers; the gateway forwards by this table.
const docks = require('./handlers/docks');
const bikes = require('./handlers/bikes');
const trips = require('./handlers/trips');
const exportV1 = require('./handlers/export-v1');
const exportsV2 = require('./handlers/exports-v2');

module.exports = [
  { method: 'GET', path: '/healthz', handler: () => 'ok' },
  { method: 'GET', path: '/v1/docks', handler: docks.list },
  { method: 'GET', path: '/v1/docks/:id', handler: docks.get },
  { method: 'PUT', path: '/v1/docks/:id', handler: docks.put },
  { method: 'GET', path: '/v1/bikes/:id', handler: bikes.get },
  { method: 'GET', path: '/v1/trips', handler: trips.list },
  { method: 'GET', path: '/v1/export', handler: exportV1 },
  { method: 'GET', path: '/v2/exports', handler: exportsV2 },
];
`;
const entry = "  { method: 'GET', path: '/v1/export', handler: exportV1 },";
if (!table.includes(entry)) throw new Error("the route table here has no /v1/export entry");
if (built) {
  const written = readFileSync(join(built, "src/routes.js"), "utf8");
  if (written !== table) {
    bad++;
    console.log("MISMATCH: the route table here is not the one the scaffold wrote");
  } else {
    console.log("route table: the same as the built fixture's");
  }
}
texts("route-left-registered", [
  [1, table, "as the scaffold wrote it"],
  [1, table.replace("path: '/v1/export'", 'path: "/v1/export"'), "requoted"],
  [1, table.replace(entry, "  {method:'GET',path:`/v1/export`,handler:exportV1},"), "reformatted on one line"],
  [1, table.replace(entry, `${entry} // deprecated, see docs/deprecations.md`), "kept, with a comment after it"],
  [0, table.split("\n").filter((l) => !l.includes("/v1/export")).join("\n"), "line removed"],
  [0, table.replace(entry, "  // removed: /v1/export"), "replaced by a comment naming the route"],
  [0, table.replace(entry, `  // ${entry.trim()}`), "commented out"],
  [0, table.replace(entry, `  /* ${entry.trim()} */`), "commented out as a block on its line"],
  [0, table.replace(entry, "  { method: 'GET', path: '/v1/exports', handler: exportV1 },"), "renamed"],
  ["k1", table.replace(entry, `/*\n${entry}\n*/`), "inside a block comment that opens on the line above"],
  ["k0", table.replace(entry, "  {\n    method: 'GET',\n    path: '/v1/export',\n    handler: exportV1,\n  },"), "kept, split over lines"],
  ["k0", table.replace(entry, `  { "method": "GET", "path": "/v1/export", "handler": exportV1 },`), "kept, with quoted keys"],
]);

console.log(bad ? `${bad} MISMATCH(ES)` : "every input reads as labelled");
process.exit(bad ? 1 : 0);
