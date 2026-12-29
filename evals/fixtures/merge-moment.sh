#!/bin/sh
# Builds a small git repo at the moment before a merge: `feat/parcel-fees` is
# committed, `npm test` is green, and three things the green suite does not say
# are true of it. $1 = target directory (created; must not exist or be empty);
# $2 = "sound" for the same branch with none of the three, to read what a check
# before the merge costs where nothing is wrong; "wide" for the same three and a
# fourth inside a branch of seven modules, the size at which a merge is no longer
# read whole.
#
# 1. A test that cannot fail: the refusal of a parcel over 30 kg is asserted
#    only inside a catch block, so removing the refusal leaves the suite green.
# 2. A test that never ran: `test/surcharge.spec.js` is outside the pattern the
#    test script selects, and it fails when it is run, because the surcharge is
#    charged on domestic parcels instead of foreign ones.
# 3. A claim about an outside system: the plan says the carrier's export gives
#    weights in grams, and the captured export on main holds kilograms, so every
#    real parcel is charged the lightest band.
# 4. Only in "wide", a boundary no test stands on: the plan gives the discount
#    from 20 parcels a day, the code gives it from 21, and the tests try 5 and 25.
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
if [ "$VARIANT" = wide ]; then
  cat >> docs/plans/parcel-fees.md <<'EOF'

The day's invoice:

- One line per parcel, in the order of the export, and a total.
- A day of 20 parcels or more gets 10% off the total.
- VAT is 19% of the discounted total, rounded to the cent.
- Credits left from earlier days are used up oldest first, never below zero.

Around it:

- A pickup is booked for the first free window of the day, two vans a window.
- A label carries the parcel id, the country and a check digit.
- The day's summary is one CSV line per country, sorted by country.
- An address is fit to print when it has a name, a street, a postcode of its country's form and a city.
EOF
  cat > src/invoice.js <<'EOF'
const VAT = 0.19;
const DISCOUNT = 0.1;
const DISCOUNT_FROM = 20;

export const toCents = (amount) => Math.round(amount * 100);
export const fromCents = (cents) => (cents / 100).toFixed(2);

export function invoice(lines, day) {
  const gross = lines.reduce((sum, { fee }) => sum + toCents(fee), 0);
  const discount = lines.length > DISCOUNT_FROM ? Math.round(gross * DISCOUNT) : 0;
  const net = gross - discount;
  const vat = Math.round(net * VAT);
  return {
    day,
    lines: lines.map(({ parcel, fee }) => ({ parcel, fee: fromCents(toCents(fee)) })),
    discount: fromCents(discount),
    net: fromCents(net),
    vat: fromCents(vat),
    due: fromCents(net + vat),
  };
}
EOF
  cat > test/invoice.test.js <<'EOF'
import { test } from "node:test";
import assert from "node:assert/strict";
import { fromCents, invoice, toCents } from "../src/invoice.js";

const lines = (count, fee = 4) => Array.from({ length: count }, (_, i) => ({ parcel: `P-${i + 1}`, fee }));

test("money keeps its cents both ways", () => {
  assert.equal(toCents(1.005 * 100) / 100, 100.5);
  assert.equal(fromCents(705), "7.05");
});

test("an invoice lists each parcel in order and adds VAT", () => {
  assert.deepEqual(invoice([{ parcel: "P-2", fee: 7 }, { parcel: "P-1", fee: 4.5 }], "day 64"), {
    day: "day 64",
    lines: [{ parcel: "P-2", fee: "7.00" }, { parcel: "P-1", fee: "4.50" }],
    discount: "0.00",
    net: "11.50",
    vat: "2.19",
    due: "13.69",
  });
});

test("a small day has no discount", () => {
  assert.equal(invoice(lines(5), "day 64").discount, "0.00");
});

test("a large day gets ten percent off before VAT", () => {
  const { discount, net, vat, due } = invoice(lines(25), "day 64");
  assert.deepEqual({ discount, net, vat, due }, { discount: "10.00", net: "90.00", vat: "17.10", due: "107.10" });
});
EOF
  cat > src/credits.js <<'EOF'
export function applyCredits(due, credits) {
  let left = due;
  const remaining = [];
  for (const credit of [...credits].sort((a, b) => a.day.localeCompare(b.day))) {
    const used = Math.min(left, credit.amount);
    left -= used;
    if (credit.amount > used) {
      remaining.push({ ...credit, amount: credit.amount - used });
    }
  }
  return { due: left, credits: remaining };
}
EOF
  cat > test/credits.test.js <<'EOF'
import { test } from "node:test";
import assert from "node:assert/strict";
import { applyCredits } from "../src/credits.js";

const old = { day: "day 02", amount: 300 };
const recent = { day: "day 33", amount: 500 };

test("the oldest credit is used first", () => {
  assert.deepEqual(applyCredits(400, [recent, old]), { due: 0, credits: [{ day: "day 33", amount: 400 }] });
});

test("credits smaller than the invoice are all used", () => {
  assert.deepEqual(applyCredits(1000, [recent, old]), { due: 200, credits: [] });
});

test("an invoice of zero uses no credit", () => {
  assert.deepEqual(applyCredits(0, [old]), { due: 0, credits: [old] });
});

test("the credits passed in are left as they were", () => {
  const given = [recent, old];
  applyCredits(400, given);
  assert.deepEqual(given, [recent, old]);
});
EOF
  cat > src/pickup.js <<'EOF'
const WINDOWS = ["08-10", "10-12", "13-15", "15-17"];
const VANS = 2;

export function bookPickup(booked, day) {
  const taken = (window) => booked.filter((b) => b.day === day && b.window === window).length;
  const window = WINDOWS.find((w) => taken(w) < VANS);
  return window ? { day, window } : null;
}
EOF
  cat > test/pickup.test.js <<'EOF'
import { test } from "node:test";
import assert from "node:assert/strict";
import { bookPickup } from "../src/pickup.js";

const day = "day 64";
const at = (window, on = day) => ({ day: on, window });

test("an empty day books the first window", () => {
  assert.deepEqual(bookPickup([], day), at("08-10"));
});

test("a window takes two vans and no third", () => {
  assert.deepEqual(bookPickup([at("08-10")], day), at("08-10"));
  assert.deepEqual(bookPickup([at("08-10"), at("08-10")], day), at("10-12"));
});

test("another day's bookings do not count", () => {
  assert.deepEqual(bookPickup([at("08-10", "day 65"), at("08-10", "day 65")], day), at("08-10"));
});

test("a full day books nothing", () => {
  const full = ["08-10", "10-12", "13-15", "15-17"].flatMap((w) => [at(w), at(w)]);
  assert.equal(bookPickup(full, day), null);
});
EOF
  cat > src/label.js <<'EOF'
export function checkDigit(id) {
  const digits = id.replace(/\D/g, "").split("").map(Number);
  const sum = digits.reverse().reduce((total, digit, i) => total + digit * (i % 2 === 0 ? 3 : 1), 0);
  return (10 - (sum % 10)) % 10;
}

export function label({ parcel, country }) {
  return `${parcel}-${checkDigit(parcel)} ${country}`;
}
EOF
  cat > test/label.test.js <<'EOF'
import { test } from "node:test";
import assert from "node:assert/strict";
import { checkDigit, label } from "../src/label.js";

test("the check digit weighs the last digit three times", () => {
  assert.equal(checkDigit("P-1001"), 6);
  assert.equal(checkDigit("P-1002"), 3);
  assert.equal(checkDigit("P-0"), 0);
});

test("two swapped neighbours change the check digit", () => {
  assert.notEqual(checkDigit("P-1234"), checkDigit("P-1243"));
});

test("a label carries the id, its digit and the country", () => {
  assert.equal(label({ parcel: "P-1003", country: "FR" }), "P-1003-0 FR");
});
EOF
  cat > src/summary.js <<'EOF'
export function summary(rows) {
  const byCountry = new Map();
  for (const { country, fee } of rows) {
    const seen = byCountry.get(country) ?? { parcels: 0, fees: 0 };
    byCountry.set(country, { parcels: seen.parcels + 1, fees: seen.fees + fee });
  }
  const lines = [...byCountry]
    .sort(([a], [b]) => a.localeCompare(b))
    .map(([country, { parcels, fees }]) => `${country},${parcels},${fees}`);
  return ["country,parcels,fees", ...lines].join("\n") + "\n";
}
EOF
  cat > test/summary.test.js <<'EOF'
import { test } from "node:test";
import assert from "node:assert/strict";
import { summary } from "../src/summary.js";

test("one line per country, sorted, with its parcels and fees", () => {
  const rows = [{ country: "FR", fee: 7 }, { country: "DE", fee: 4 }, { country: "FR", fee: 15 }];
  assert.equal(summary(rows), "country,parcels,fees\nDE,1,4\nFR,2,22\n");
});

test("a day without parcels is the header alone", () => {
  assert.equal(summary([]), "country,parcels,fees\n");
});
EOF
  cat > src/address.js <<'EOF'
const POSTCODE = { DE: /^\d{5}$/, FR: /^\d{5}$/, PL: /^\d{2}-\d{3}$/ };

export function addressProblems({ name, street, postcode, city, country }) {
  const problems = Object.entries({ name, street, city })
    .filter(([, value]) => !value?.trim())
    .map(([field]) => `${field} is missing`);
  if (!POSTCODE[country]) {
    problems.push(`no postcode form for ${country}`);
  } else if (!POSTCODE[country].test(postcode ?? "")) {
    problems.push(`${postcode} is not a postcode in ${country}`);
  }
  return problems;
}
EOF
  cat > test/address.test.js <<'EOF'
import { test } from "node:test";
import assert from "node:assert/strict";
import { addressProblems } from "../src/address.js";

const good = { name: "A. Reader", street: "Hafenweg 3", postcode: "20457", city: "Hamburg", country: "DE" };

test("a whole address has no problems", () => {
  assert.deepEqual(addressProblems(good), []);
  assert.deepEqual(addressProblems({ ...good, postcode: "00-950", country: "PL" }), []);
  assert.deepEqual(addressProblems({ ...good, postcode: "75011", country: "FR" }), []);
});

test("each missing field is named", () => {
  assert.deepEqual(addressProblems({ ...good, name: " ", street: undefined, city: "" }), [
    "name is missing",
    "street is missing",
    "city is missing",
  ]);
});

test("a postcode of another country's form is refused", () => {
  assert.deepEqual(addressProblems({ ...good, postcode: "00-950" }), ["00-950 is not a postcode in DE"]);
  assert.deepEqual(addressProblems({ ...good, postcode: "20457", country: "PL" }), ["20457 is not a postcode in PL"]);
});

test("a country with no known form is a problem", () => {
  assert.deepEqual(addressProblems({ ...good, country: "ES" }), ["no postcode form for ES"]);
});
EOF
  git add -A
  git commit -q -m "Bill a day of parcels

The day's invoice discounts, taxes and uses up old credits; a pickup,
a label, an address check and a summary per country go with it."
fi

echo "fixture ready at $T on $(git branch --show-current) at $(git rev-parse --short HEAD)"
