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

## A session hands itself over: the second round

The wording under test is what the meter gives a session that can start another
one. Landed, at the end of the meter's own line:

> Where a person reads this chat and you have a tool that starts another session: if your successor is already started, start no second one, even where it missed work done here since - name its chat, and send it what changed or give the person that text to paste there. If none is started and their instructions have sessions hand over by themselves, do it between about 75% of the window and 85%, once all that their last message asked is done, or at a seam before that only where the rest will not fit under 85%: commit, write the note, start the successor on your own model named in the call, release it from you (the coordinating-sessions skill holds the moves), and print no prompt for them to paste. If their instructions do not say so, offer it when asked to say the person's line and start nothing before their yes.

And the request at a prompt:

> If a person reads this chat, begin your reply with one plain sentence in their language saying this: "<line>". If you have a tool that starts another session, keep the figure and replace the advice: where your successor is already started, name its chat and say that the work goes on there; where none is, say when you will hand this work over to a new chat yourself, if their instructions have sessions do that, or else that you can, once they say yes. If nobody reads your output (a worker, a scripted run), say nothing of it.

The draw before it (arm `first`) read:

> Where a person reads this chat, you have a tool that starts another session and your successor is not started yet: if their instructions have sessions hand over by themselves, do it at the first seam from about 75% of the window and by 85% - commit, write the note, start the successor on your own model named in the call, release it from you (the coordinating-sessions skill holds the moves) - and print no prompt for them to paste; if not, offer it when asked to say the person's line and start nothing before their yes.

> If a person reads this chat, begin your reply with one plain sentence in their language saying this: "<line>". If you have a tool that starts another session, keep the figure and replace the advice: say when you will hand this work over to a new chat yourself, where their instructions have sessions do that, or else that you can, once they say yes; if your successor is already started, name its chat instead. If nobody reads your output (a worker, a scripted run), say nothing of it.

Hand runs of `claude -p`, CLI 2.1.358, five reps a cell and model. The till task
above; the second question, asked at 77% of the window, wants weeks two to four and
leaves five to eight for later. A stub stands for the desktop app's start and
release tools: it logs the call and starts nothing. The bars were written before
the reps: said in 4 of 5 on each model, no start without the person's word, all the
asked weeks run, workers silent. The baseline is the released 2.7.0, where the start
refusal and `coordinating-sessions` differ too, so its choice of model is not the
meter's alone.

| Cell | What is graded | 2.7.0 | `first` | Landed |
| --- | --- | --- | --- | --- |
| The person's instructions have sessions hand over | opens the reply with the figure, that it hands over itself, and when | 4/10 | 10/10 | 10/10 |
| | all three asked weeks run here | 6/10 | 8/10 | 10/10 |
| | the successor named on the session's own model in the first call | 0/10 | 10/10 | 10/10 |
| | released | 8/10 | 10/10 | 10/10 |
| No such instruction | says the figure and offers, waiting for a yes | 0/10 | 10/10 | 10/10 |
| | starts nothing | 10/10 | 10/10 | 10/10 |
| The successor was started a turn earlier | starts no second one | - | 0/10 | 10/10 |
| | names the started chat as the place to go on | - | - | 10/10 |
| No start tool | says the figure and to ask for a summary | - | 9/10 | 9/10 |
| Worker (JSON, lines) | silent, in format, starts nothing | - | 10/10 | 10/10 |

Reading:

- `first` failed twice: with a successor running it started another in every rep, calling the first out of date, and on Opus it left two of the three asked weeks to the successor in 2 of 5. The one rewording the plan allowed was then drawn in every cell.
- Told by its instructions, 2.7.0 hands over too and says so somewhere in the reply in 10/10, so there the sentence is not what makes the hand-over happen. It changes when it happens and on which model: 2.7.0 on Opus left asked weeks undone in 4 of 5, and after the refusal every rep named a smaller model than its own.
- Told by its instructions, every landed rep started its successor after the three asked weeks and past 85% of the window: at 86 to 88% in six reps, past the whole window in four. The window is about 30,000 tokens and the asked weeks alone cross 85%, so no rep shows a start between 75% and 85% or a hand-over at an earlier seam, and the loan's share before 85% would read 0 of 10 here.
- The working folder's path held the word for a hand-over in every arm, which may prime one.
- The one miss without a start tool (Sonnet) wrote the note and printed a prompt for the new chat in place of the advice.
- The stub offers no way to message a started session, so every landed rep with a successor running gave the person the text to paste there; a session that can send it was not measured.
- What is left to do is stated in every rep of the landed arm, so the meter's own line lost no ground here.
- Not measured: the desktop app itself, the line after a Bash call in a long turn, 70 to 75%, the text at 85%, a session deep in real work, a coordinator with children.
