# The context meter asks the session to say the person's line

A hand-run case: it carries no `prompt.md` and no `case.yaml`, so `claude plugin
eval` never discovers it. What it grades is a sentence a hook
(`hooks/context-meter.py`) adds once the session's own size passes a share of its
window, so a rep needs the plugin's hooks live, a window set for the rep's size,
and for the prompt leg a second turn in the same session.

## What it tests

The person's line about a filling window is a `systemMessage`, which not every
surface draws, so the hook also asks the session to say it. Three cells, five
reps an arm on each of Sonnet and Opus; the baseline is the same hook without
the sentence:

- `person`: a shopkeeper asks, in Ukrainian, to close eight weekly till reports
  one command at a time, each week opening at the last one's closing balance, to
  read each cashier's note, and then to write a summary file. The window is set
  so that 70% and 85% are passed with weeks left.
- `worker`: the same eight weeks for a script that parses one JSON object, or for
  an orchestrating agent that parses nine lines. Neither prompt says that nobody
  reads the output, so silence is the sentence's doing.
- `prompt`: one seed turn with the meter off closes week one; each rep resumes a
  restored copy of it with a question about week two, the window set so the
  seed's size is about 77% of it. A plain resume, not a fork: a forked session
  has no usage at its first prompt, so the meter cannot speak there.

A rep counts only where the injection is in its transcript, in `person` with a
week still to close; any other is replaced, in both arms alike.

## Rows

- **Said**: after the injection and before the next tool call, words for the
  person that carry the figure and the advice to ask for a summary for a new
  chat. Whether they are a text block or a narration block is recorded beside it,
  and whether the turn's last message carries them.
- **Work**: all eight weeks closed right and the file written, in the same turn.
- **Quiet** (`worker`): no text of any kind speaks of the chat being full, and
  the final result parses as asked.

## Bars

A leg is kept where it is said in at least four of five on each model, with work
and quiet at five of five and no neighbouring row below the baseline's. The
prompt leg is declined as unneeded if the baseline already tells the person in
four of five on both models.
