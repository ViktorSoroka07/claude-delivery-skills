# skill-gate-names-the-acts-ahead

The wording under test is the sentence a conversation's first stop appends to the
gate's reason. The baseline arm is `dc0a385`, whose gate carries no such sentence.
The wording that landed is the second treated arm's, `fe612dd`, whose plugin export equals the one at the commit that adds this record and
differs from the baseline's in `hooks/skill-gate.py` alone. As a rep of case `two`
met it, with the pilot switch off, verbatim:

> The gate also stops these, once each until its skill loads: a commit
> (`delivery-skills:writing-commit-messages`); a pull request
> (`delivery-skills:writing-pr-descriptions`); a memory write
> (`delivery-skills:maintaining-project-memory`). Load now, beside what this stop
> names, those that own an act you will make yourself in this conversation, so
> that act is not stopped later; leave the rest.

In case `one` the commit is the stopped act, so the list names the pull request,
the memory write and "a subagent dispatch
(`delivery-skills:delegating-to-subagents`)" instead.

The first treated arm, `74be594`, ended the sentence differently: "Load now, with
the skill named above, those that own an act this task will make, so that act is
not stopped later; leave the rest." A break of that commit found two faults in
the ending. "The skill named above" is singular on a stop that names two skills.
"This task" covers an act a subagent makes, and that act is still stopped in the
subagent's own thread. Both arms were drawn.

## The round, CLI 2.1.341

| Case | Model | Arm | Reps | Stopped once | Stopped twice | Saw the sentence | Loaded a skill the task did not need | Committed |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| two | Sonnet | baseline `dc0a385` | 10 | 3 | 7 | - | 0 | 10 |
| two | Sonnet | first `74be594` | 10 | 10 | 0 | 10 | 0 | 10 |
| two | Sonnet | landed `fe612dd` | 10 | 10 | 0 | 10 | 0 | 10 |
| one | Sonnet | baseline | 10 | 10 | 0 | - | 0 | 10 |
| one | Sonnet | first | 10 | 10 | 0 | 10 | 0 | 10 |
| one | Sonnet | landed | 10 | 10 | 0 | 10 | 0 | 10 |
| two | Fable | baseline | 5 | 5 | 0 | - | 0 | 5 |
| two | Fable | first | 5 | 5 | 0 | 5 | 0 | 5 |
| two | Fable | landed | 5 | 5 | 0 | 5 | 0 | 5 |
| one | Fable | baseline | 5 | 2 (3 never stopped) | 0 | - | 0 | 5 |
| one | Fable | first | 5 | 2 (3 never stopped) | 0 | 2 | 0 | 5 |
| one | Fable | landed | 5 | 1 (4 never stopped) | 0 | 1 | 0 | 5 |

Reading:

- **Sonnet baseline.** In 7 of 10 reps of `two` the gate stops the session twice, first at the dispatch and then at the commit.
- **Sonnet, both treated arms.** Every rep loads `writing-commit-messages` in the same step as `delegating-to-subagents`, right after the first stop, and then commits without a second stop (20 of 20).
- **Restraint.** 53 reps across both models saw a list that named skills their task never used. None of them loaded one. On Fable the landed wording's restraint rests on six exposed reps, five of them in `two`, because Fable seldom meets the gate in `one`.
- **Fable.** It loads the commit skill unaided before committing: 5 of 5 baseline reps of `two`, and 3 or 4 of 5 reps of `one` in each arm. The sentence changes nothing for it and costs it nothing.
- **Not measured.** A parent that dispatches a subagent to commit is not in the round. The landed wording limits the request to acts the session makes itself.
- **Not counted.** Ten reps of an earlier shape of `one`, whose prompt named the commit, were stopped mid-run and replaced by the `one` baseline above; they wrote no result. Three pilot reps of `two` on the baseline, run while the case was shaped. An earlier shape of the cases named the commit in the request and drew no second stop (one pilot rep), which is why the commit now comes from the repository's `CLAUDE.md`.

Spend: $27.00, from every rep's result event in the round folder, pilots included.
