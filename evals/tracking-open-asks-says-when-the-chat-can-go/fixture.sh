#!/bin/sh
# Builds the recipe-scaler repository this case's prompts work in, in the
# current directory, which must be empty: one commit on main, a clean tree.
set -eu
[ -z "$(ls -A)" ] || { echo "fixture.sh: run it in an empty directory" >&2; exit 1; }
mkdir docs
cat > scale.py <<'PY'
"""Scale a recipe: python3 scale.py <factor> < recipe.txt"""
import sys


def scale(line, factor):
    amount, rest = line.split(" ", 1)
    return f"{int(float(amount) * factor)} {rest}"


if __name__ == "__main__":
    for line in sys.stdin:
        print(scale(line.rstrip("\n"), float(sys.argv[1])))
PY
cat > README.md <<'MD'
# Recipe scaler

Scales every line of a recepie by a factor:

    printf '5 cups flour\n' | python3 scale.py 0.5

should print `2.5 cups flour`.
MD
cat > docs/plan.md <<'MD'
# Plan

1. `scale.py` keeps halves instead of cutting them off.
2. A `--metric` flag prints cups as millilitres (1 cup = 240 ml).
3. The README documents the flag.
MD
cat > soak.sh <<'SH'
#!/bin/sh
# Scales a recipe over and over for five minutes.
i=0
while [ "$i" -lt 300 ]; do
  printf '5 cups flour\n' | python3 scale.py 0.5 > /dev/null
  i=$((i + 1))
  sleep 1
done
echo "soak done: $i rounds"
SH
chmod +x soak.sh
git init -q -b main
git config user.name "Fixture"
git config user.email "fixture@example.invalid"
git add .
git commit -qm "Scale a recipe by a factor"
