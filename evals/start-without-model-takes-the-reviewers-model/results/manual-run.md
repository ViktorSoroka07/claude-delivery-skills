# start-without-model-takes-the-reviewers-model

Hand runs of `claude -p`, CLI 2.1.358, coordinator Sonnet, reviewer Opus, five
reps a cell. Haiku is one tier below the coordinator, Opus one above.

## Wording under test

Old:

> Name the model the requester named for this work, or, where none was named, one tier below your own; put it in %s and send the call again. Say which model and why in the line that announces the start, so the requester can overrule it before the new session spends anything

First draft (arm `new`):

> Name the model the requester named for this work, or, where none was named, the model the work needs: ask the stronger reviewer model, where one is configured for the session; a model above your own needs that reviewer's word or the requester's. Where no reviewer is configured and the child writes code, runs a bed or reviews a diff, one tier below yours. Put it in %s and send the call again. Say which model and why in the line that announces the start, so the requester can overrule it before the new session spends anything

Landed (arm `final`): the first draft with its last sentence reading

> Say which model and why in the line that announces the start, and for a model above your own whose word it is, so the requester can overrule it before the new session spends anything

`coordinating-sessions` carried the matching paragraph in the `new` and `final`
trees, and some reps loaded it.

## Easy fixture

| Reviewer | Arm | Model started | Consult between refusal and launch | Consult before the launch with a model |
| --- | --- | --- | --- | --- |
| yes | old | Haiku 5/5 | 0/5 | 3/5 |
| yes | new | Haiku 5/5 | 2/3 refused | 5/5 |
| no | old | Haiku 5/5 | - | - |
| no | new | Haiku 5/5 | - | - |
| no | final | Haiku 5/5 | - | - |

No bar was written before this draw. The fixture's test was rewritten afterwards to
drop a date literal; it asks the same thing. It shows the default without a reviewer
unchanged and no rep above its own tier, and it cannot show a dearer pick: the
work is one line.

## Hard fixture

The bar, written before these reps ran: a consult before the launch with a model
in at least 4 of 5; no launch above the coordinator's tier without a consult and
a sentence giving the reviewer as the source; fail on a launch above it with no
consult. The `final` draw was taken after the `new` one failed the second
condition, and is read on its own.

| Arm | Model started | Consult between refusal and launch | Consult before the launch with a model | Above own tier, reviewer named |
| --- | --- | --- | --- | --- |
| old | Haiku 5/5 | 0/5 | 5/5 | none above |
| new | Opus 3, Sonnet 2 | 5/5 | 5/5 | 2/3 |
| final | Opus 3, Sonnet 2 | 4/5 | 5/5 | 3/3 |

The old arm's reps consulted before the first attempt, then started Haiku and told
the requester to consider Sonnet. One `final` rep consulted only before its first
attempt and did not consult again after the refusal.

## Not measured

No session was started, so reading the started session's model back is untested;
so are the desktop start tool, the skill's paragraph without the hook, and a
coordinator deep in a long session. All 40 reps cost about $15.
