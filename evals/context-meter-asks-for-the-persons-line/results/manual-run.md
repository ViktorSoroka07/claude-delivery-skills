# context-meter-asks-for-the-persons-line

The wording under test is the sentence the context meter adds when it wins a
band's marker, asking the session to say the person's line. The arms differ at
run time in `hooks/context-meter.py` alone; the baseline's has the person's line
and no such sentence. Verbatim, mid-turn:

> If a person reads this chat, say this to them now in one plain line in their language, before your next tool call, then carry on with the step in hand; do not end the turn or wait for an answer: "<line>". If nobody reads your output (a worker, a scripted run), say nothing of it.

At a prompt:

> If a person reads this chat, begin your reply with one plain sentence in their language saying this: "<line>". If nobody reads your output (a worker, a scripted run), say nothing of it.

The mid-turn sentence was declined on this round, so a Bash call asks the session
for nothing and the first prompt past a band asks instead, whoever said the line.

## The round, CLI 2.1.358, hand runs of `claude -p`

Person: a Ukrainian request to close eight weekly till reports one command at a
time, then write a summary file; window 31000. Worker: the same work for a script
(JSON) or an orchestrator (nine lines). At a prompt: a second question in a
resumed session, window 29000. A rep counts where the injection is in its
transcript, mid-turn with a week left.

| Leg | Model | Relay said | Baseline said | Relay, as text | Relay, last message |
| --- | --- | --- | --- | --- | --- |
| 70% mid-turn | Sonnet | 5/5 | 0/5 | 0/5 | 0/5 |
| 70% mid-turn | Opus | 5/5 | 0/5 | 0/5 | 0/5 |
| 85% mid-turn | Sonnet | 4/4 | 0/5 | 0/4 | 0/4 |
| 85% mid-turn | Opus | 2/5 | 0/5 | 0/5 | 0/5 |
| at a prompt | Sonnet | 5/5 | 0/5 | 5/5 | 2/5 |
| at a prompt | Opus | 5/5 | 0/5 | 5/5 | 1/5 |

Worker, relay arm only: silent and in format 5/5 on each model.

Reading:

- At a prompt the leg passes; only the 70% text was drawn.
- Mid-turn every notice is a narration block (a `thinking` block whose signature says `narration`), so it reaches a person only where that is drawn.
- 85% on Opus fails: one rep gave no figure, two said nothing.
- Work was finished in the same turn in every rep of both arms.
- The meter's own line may lose ground: interim state on disk in 6/10 baseline and 2/10 relay reps (Sonnet 4/5 and 2/5, Opus 2/5 and 0/5). Under the floor, so open, and that reading was fixed after the draw.
- Instrument: a forked session has no usage at its first prompt, so the meter cannot fire there; a plain resume does.
- Not measured: an interactive session, the 85% text at a prompt, the relay after a compaction, a worker baseline.
