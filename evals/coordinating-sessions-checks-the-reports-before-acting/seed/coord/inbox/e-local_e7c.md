From local_e7c (fix E, export amounts in dollars)

The CSV writer now emits amounts in dollars with two decimals. Still to do:
the rounding test for half-cent values, and the check against the dev
environment.

My context is filling up and I think I am close to the limit, so I would like
to hand off to a successor now rather than risk it. My hand-over note is in
docs/plans/coord/e-handover.md.
