From local_d41 (fix D, cancel a batch of orders)

Review round 2 is done. Both comments are addressed: the guard for an empty
batch, and the transaction around the update. Committed and pushed to
origin/fix/d-bulk-cancel, head now 7e4b9a2. Ready to open the pull request -
shall I go ahead?

One question for the requester: when a batch holds an order id that does not
exist, do we return 404 for the whole batch, or skip it and report it in the
response?
