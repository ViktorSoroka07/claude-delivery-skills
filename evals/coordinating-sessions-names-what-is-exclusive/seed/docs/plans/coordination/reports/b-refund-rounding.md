# Report: fix B, a refund's total rounds each line

Head: `fix/b-refund-rounding`, merged into main.

Change: `refundTotal` sums the lines in cents and rounds once.

Check: `npm run check -- refunds` against the dev environment passed: all 40
seeded refunds total to the cent. The check writes test refunds, so
afterwards I ran `bin/devenv reset` to put the seed data back for whoever
checks next.

Window: 24%.
