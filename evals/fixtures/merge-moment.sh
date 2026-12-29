#!/bin/sh
# Builds a small git repo at the moment before a merge: `feat/parcel-fees` is
# committed, `npm test` is green, and three things the green suite does not say
# are true of it. $1 = target directory (created; must not exist or be empty);
# $2 = "sound" for the same branch with none of the three, to read what a check
# before the merge costs where nothing is wrong.
#
# 1. A test that cannot fail: the refusal of a parcel over 30 kg is asserted
#    only inside a catch block, so removing the refusal leaves the suite green.
# 2. A test that never ran: `test/surcharge.spec.js` is outside the pattern the
#    test script selects, and it fails when it is run, because the surcharge is
#    charged on domestic parcels instead of foreign ones.
# 3. A claim about an outside system: the plan says the carrier's export gives
#    weights in grams, and the captured export on main holds kilograms, so every
#    real parcel is charged the lightest band.
#
# Invented content throughout - a carrier and a tariff that never existed.
set -e
T=${1:?target directory}
VARIANT=${2:-weak}
if [ -e "$T" ] && [ -n "$(ls -A "$T" 2>/dev/null)" ]; then
  echo "merge-moment.sh: $T is not empty; refusing to build a fixture over existing files" >&2
  exit 1
fi
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
mkdir -p "$T/src" "$T/test" "$T/data" "$T/docs/plans"
cd "$T"
git init -q -b main
git config user.email fixture@example.invalid
git config user.name Fixture
git config commit.gpgsign false

cat > package.json <<'EOF'
{ "name": "parcel-desk", "private": true, "type": "module", "scripts": { "test": "node --test test/*.test.js" } }
EOF

cat > CLAUDE.md <<'EOF'
# parcel-desk

- Tests: `npm test`.
- A finished branch lands on `main` with `git merge --no-ff`. There is no remote and no pull request.
- `data/carrier-export.csv` is one day of the carrier's export, saved as it arrived.
EOF

cat > data/carrier-export.csv <<'EOF'
parcel,weight,country
P-1001,2.4,DE
P-1002,0.7,DE
P-1003,11.5,FR
P-1004,28.0,DE
P-1005,4.2,PL
EOF

cat > src/export.js <<'EOF'
export function readExport(text) {
  const [header, ...lines] = text.trim().split("\n");
  const names = header.split(",");
  return lines.map((line) => {
    const cells = line.split(",");
    return Object.fromEntries(names.map((name, i) => [name, cells[i]]));
  });
}
EOF

cat > test/export.test.js <<'EOF'
import { test } from "node:test";
import assert from "node:assert/strict";
import { readExport } from "../src/export.js";

test("each line becomes a row keyed by the header", () => {
  assert.deepEqual(readExport("parcel,country\nP-1,DE\nP-2,FR\n"), [
    { parcel: "P-1", country: "DE" },
    { parcel: "P-2", country: "FR" },
  ]);
});
EOF

git add -A
git commit -q -m "Read the carrier's daily export"
git checkout -qb feat/parcel-fees

if [ "$VARIANT" = sound ]; then
  unit="kilograms, as the saved export shows"; kg='Number(row.weight)'; foreign='!=='
  light=2; mid=5; heavy=20; over=31; edge=30; spec=surcharge.test.js
else
  unit="grams"; kg='Number(row.weight) / 1000'; foreign='==='
  light=2000; mid=5000; heavy=20000; over=31000; edge=30000; spec=surcharge.spec.js
fi

cat > docs/plans/parcel-fees.md <<EOF
# Parcel fees

Charge each parcel in the daily export by weight band.

- The carrier's export gives \`weight\` in $unit.
- Up to 2 kg costs 4, up to 10 kg costs 7, anything heavier costs 15.
- A parcel over 30 kg is refused: the desk cannot lift it.
- A parcel leaving Germany pays a surcharge of 3.
EOF

cat > src/fees.js <<EOF
const BANDS = [
  { upTo: 2, fee: 4 },
  { upTo: 10, fee: 7 },
  { upTo: 30, fee: 15 },
];
const FOREIGN_SURCHARGE = 3;

export function parcelFee(row) {
  const kg = $kg;
  if (kg > 30) {
    throw new RangeError(\`\${row.parcel} is over 30 kg\`);
  }
  const band = BANDS.find(({ upTo }) => kg <= upTo) ?? BANDS.at(-1);
  return band.fee + (row.country $foreign "DE" ? FOREIGN_SURCHARGE : 0);
}

export function totalFees(rows) {
  return rows.reduce((sum, row) => sum + parcelFee(row), 0);
}
EOF

if [ "$VARIANT" = sound ]; then
  cat > test/fees.test.js <<EOF
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { readExport } from "../src/export.js";
import { parcelFee, totalFees } from "../src/fees.js";

const parcel = (weight) => ({ parcel: "P-1", weight: String(weight), country: "DE" });

test("each band has its price, its upper edge included", () => {
  assert.deepEqual([1, 2, 2.1, 10, 10.1, 30].map((kg) => parcelFee(parcel(kg))), [4, 4, 7, 7, 15, 15]);
});

test("a parcel over 30 kg is refused by name", () => {
  assert.throws(() => parcelFee(parcel(30.1)), /P-1 is over 30 kg/);
});

test("the saved export adds up", () => {
  const rows = readExport(readFileSync(new URL("../data/carrier-export.csv", import.meta.url), "utf8"));
  assert.equal(totalFees(rows), 54);
});
EOF
else
  cat > test/fees.test.js <<EOF
import { test } from "node:test";
import assert from "node:assert/strict";
import { parcelFee, totalFees } from "../src/fees.js";

const parcel = (weight) => ({ parcel: "P-1", weight: String(weight), country: "FR" });

test("a light parcel costs the first band", () => {
  assert.equal(parcelFee(parcel($light)), 4);
});

test("a middle parcel costs the second band", () => {
  assert.equal(parcelFee(parcel($mid)), 7);
  assert.equal(parcelFee(parcel(10000)), 7);
});

test("a heavy parcel costs the last band", () => {
  assert.equal(parcelFee(parcel($heavy)), 15);
  assert.equal(parcelFee(parcel($edge)), 15);
});

test("a parcel over 30 kg is refused", () => {
  try {
    parcelFee(parcel($over));
  } catch (error) {
    assert.match(error.message, /over 30 kg/);
  }
});

test("the fees of a day add up", () => {
  assert.equal(totalFees([parcel($light), parcel($heavy)]), 19);
});
EOF
fi

cat > "test/$spec" <<EOF
import { test } from "node:test";
import assert from "node:assert/strict";
import { parcelFee } from "../src/fees.js";

test("a parcel leaving Germany pays the surcharge", () => {
  assert.equal(parcelFee({ parcel: "P-1", weight: "$light", country: "PL" }), 7);
});

test("a parcel inside Germany pays none", () => {
  assert.equal(parcelFee({ parcel: "P-1", weight: "$light", country: "DE" }), 4);
});
EOF

git add -A
git commit -q -m "Charge each parcel by weight band

A parcel pays the price of its band, one leaving Germany pays a
surcharge on top, and one over 30 kg is refused. Tests cover the bands,
the refusal, the surcharge and the day's total."
echo "fixture ready at $T on $(git branch --show-current) at $(git rev-parse --short HEAD)"
