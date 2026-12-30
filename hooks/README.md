# Hooks

The plugin's hooks are run by the harness at fixed moments of a session; nobody
invokes them. The [README](../README.md) says what the set is for; this page
holds one entry per hook: the moment it fires, what it reads, what it does, the
skill it backs and the switch that turns it off where one exists.

<!-- hooks -->

| Hook | Fires on | What it does |
|---|---|---|
| [`comment-discipline.py`](#write-time-comment-disciplinepy) | PostToolUse (`Edit\|Write`) | Warn when an edit adds narrative code comments. |
| [`comment-discipline-commit.py`](#commit-time-comment-discipline-commitpy) | PreToolUse (`Bash`) | Warn when a commit's staged diff adds narrative comments. |
| [`landed-branch.py`](#landed-branch-landed-branchpy) | PostToolUse (`Bash`), PostToolUseFailure (`Bash`) | Warn when a command lands a branch on its target. |
| [`hard-wrapped-body.py`](#hard-wrapped-body-hard-wrapped-bodypy) | PreToolUse (`Bash`) | Warn when a body about to be sent to a forge is hard-wrapped or carries a token the forge deletes. |
| [`commit-body-reference.py`](#commit-body-reference-commit-body-referencepy) | PreToolUse (`Bash`) | Warn when a commit body carries a `#` before a word where commitlint lints it. |
| [`hooks-path-missing.py`](#hooks-path-missing-hooks-path-missingpy) | PreToolUse (`Bash`) | Warn when a commit or push is about to run with its configured hooks missing. |
| [`fixup-unfolded.py`](#fix-up-unfolded-fixup-unfoldedpy) | PreToolUse (`Bash`) | Warn when a push, `gh pr create` or `gh pr ready` is about to publish fix-up commits. |
| [`skill-gate.py`](#skill-gate-skill-gatepy) | PreToolUse (`Bash\|Write\|Edit\|Agent\|Task`) | Stop an act once until the skill that owns it is loaded. |
| [`unwritable-report.py`](#unwritable-report-unwritable-reportpy) | PreToolUse (`Agent\|Task`) | Stop a dispatch once when its brief tells the agent to write a file the agent will not be able to write. |
| [`report-not-written.py`](#report-not-written-report-not-writtenpy) | SubagentStop | Send an agent back, once, when its brief told it to write its report to a file and it is about to return without having tried. |
| [`start-without-model.py`](#start-without-model-start-without-modelpy) | PreToolUse (`Bash\|mcp__ccd_session__start_session`), PreToolUse (`^mcp__.+__cmux_exec$`) | Refuse a call that starts another Claude Code session without naming its model. |
| [`read-tree-unentered.py`](#read-tree-unentered-read-tree-unenteredpy) | PreToolUse (`Agent\|Task`) | Stop a review's dispatch while the session stands outside the worktree the review reads. |
| [`findings-folder.py`](#findings-folder-findings-folderpy) | PreToolUse (`Write\|Bash`) | Stop a new findings file once when it is headed for a later folder of review-pr's chain while an earlier one is set. |
| [`wait-pattern.py`](#wait-pattern-wait-patternpy) | PreToolUse (`Bash\|Monitor`) | Keep a wait on a process from matching itself, and from never ending. |
| [`session-brief.py`](#session-brief-session-briefpy) | SessionStart (`startup\|clear\|compact`) | Inject the plugin's standing rules as session context. |
| [`cold-return.py`](#cold-return-cold-returnpy) | UserPromptSubmit | Stop the person's prompt once when it would wake a large session whose prompt cache has expired. |
| [`context-meter.py`](#context-meter-context-meterpy) | PostToolUse (`Bash`), SessionStart (`compact`), PreCompact, UserPromptSubmit | Inject how far this session is into its context window, and tell the person when it is filling or was just compacted. |
| [`poll-watch.py`](#poll-watch-poll-watchpy) | PostToolUse (`Bash`) | Say once per phase that polling a run costs a turn per check. |
| [`thread-unread.py`](#thread-unread-thread-unreadpy) | PostToolUse (`Bash`) | Say once per item that a tracker read left its comments unread. |
| [`long-wait.py`](#long-wait-long-waitpy) | PostToolUse (`Bash`), PostToolUseFailure (`Bash`) | Tell a subagent once that a wait outlasted its prompt cache. |
| [`landing-sweep.py`](#landing-sweep-landing-sweeppy) | Stop, UserPromptSubmit | At a turn's end, hand the session the lines elsewhere that still say what its change to a rule file replaced. |
| [`open-asks-drift.py`](#open-asks-drift-open-asks-driftpy) | Stop | Hand the model the numbers its list of open items reused or dropped since the last list it showed. |
| [`unverified-major.py`](#unverified-major-unverified-majorpy) | Stop | Hand a review back once when its findings file holds a major finding and no second reader ran. |
| [`review-sized.py`](#review-sized-review-sizedpy) | Stop | Hand a review back once when its readers were not dispatched for a change past review-pr's size threshold by its all-lines count. |
| [`delegate-unwatched.py`](#delegate-unwatched-delegate-unwatchedpy) | Stop | Tell a session that started another session, and stops with no wait armed on it, that nothing will wake it when the child finishes or asks. |
| [`uncommitted-changes.py`](#uncommitted-changes-uncommitted-changespy) | Stop | Name the tracked files a turn leaves uncommitted. |
| [`handover-width.py`](#hand-over-width-handover-widthpy) | Stop | Warn when the turn's final message hands over a command line too wide to copy whole. |
| [`table-command.py`](#table-command-table-commandpy) | Stop | Warn when the turn's final message puts a command inside a table cell. |

<!-- /hooks -->

### Write-time: `comment-discipline.py`

  - **Write-time** — fires the moment an edit adds a narrative-comment tell
    ("Regression:", "used to", "harmless because"); backs `writing-code-comments`.

### Commit-time: `comment-discipline-commit.py`

  - **Commit-time** — reads the staged diff when a commit is about to run, so the
    same tells are caught however the file was authored — shell heredocs and
    generator scripts never pass through the edit tools. Both comment hooks skip
    prose files.

### Landed-branch: `landed-branch.py`

  - **Landed-branch** — fires the close-out reminder the moment a command lands a
    branch, a merge through any of the three forge CLIs (not one that only
    armed auto-merge or joined a merge queue), a local merge the repository
    records as having moved its default branch, or a squash staged on it,
    because that moment arrives in a session that was not planning for it; a
    merge that stopped on a conflict, or only brought in what the branch's
    upstream already held, lands nothing and stays silent; backs
    `landing-merged-work`.

### Hard-wrapped body: `hard-wrapped-body.py`

  - **Hard-wrapped body** — reads a pull request or issue body, a comment on
    either, a review's body or a closing comment, the moment the command sends
    it, from a body file, a substitution over one, a heredoc or a quoted literal,
    and warns on a line break mid-sentence, because the forge renders every
    newline inside a paragraph as a break and the paragraph arrives chopped. A
    second check reads the same bodies, and the description and discussion of an
    `az boards work-item` create or update, for a tag-shaped token such as `<Id>` or
    the `<Result>` of `Task<Result>` whose element name the forge does not keep,
    because its sanitizer deletes the token and the send still reports success,
    leaving an empty gap mid-sentence; it asks for the token without its angle
    brackets, or as `&lt;Name&gt;`, and for the stored body read back. Through `gh`
    code spans and fenced blocks are not read, since they are kept; through `az`
    the token is read anywhere, since a work-item field is stored as HTML and a
    pull request description is read the same way, and a wrapped
    paragraph in a work-item field stays silent, since that field reflows. The
    wrapping check backs `writing-pr-descriptions`; the token rule lives in the
    hook alone.

### Commit-body reference: `commit-body-reference.py`

  - **Commit-body reference** — in a repository whose messages commitlint lints,
    reads a commit's message the moment the command runs, from each `-m`, a heredoc
    inside one, or a `-F` file or heredoc, and warns on a `#` before a word in the
    body outside the closing trailers, because commitlint's parser reads it as an
    issue reference or a footer token and starts the footer there, and a repository
    holding `footer-leading-blank` at error level refuses a message that has no
    footer; backs `writing-commit-messages`.

### Hooks path missing: `hooks-path-missing.py`

  - **Hooks path missing** — the moment a commit or push runs, in the directory a `cd`
    or `-C` gives it, reads `core.hooksPath` against the root of that worktree and
    warns where the path does not exist, or where a hook file the index tracks for
    the act is gone from it, because git then runs no hook and prints exactly what a
    gated act prints: a directory a dependency install generates is absent from a
    freshly added worktree, and a temporary-file sweep removes tracked files from an
    idle one. It names the remedy, a checkout for a tracked path and the install for
    an untracked one, and stays quiet on a hook file the repository never had and on
    a path that is not a directory, such as `/dev/null`. The rule lives in the hook
    alone: no skill is loaded at every commit and push, the one moment a missing hook
    can be seen.

### Fix-up unfolded: `fixup-unfolded.py`

  - **Fix-up unfolded** — the moment a `git push`, `gh pr create` or `gh pr ready`
    runs, in the directory a `cd` or `-C` gives it, reads the commits it would publish
    - those no remote-tracking ref holds, or for `gh pr ready` those the default
    branch does not - and warns where a subject starts `fixup! `, `squash! ` or
    `amend! `, because the merge does not fold them: under any merge method that keeps
    commits each lands on the target as written. It names the fold, `git rebase -i
    --autosquash` with its editors set to `true`, and says to run it unless the
    requester asked for the commits to be pushed as they are. It stays quiet on a push
    of tags only or a delete, and reads any other refspec as a plain push of `HEAD`. It
    does not call the forge for the repository's allowed merge methods, and a push the
    user types at the prompt with `!` is not a tool call, so no hook reads it.

### Skill gate: `skill-gate.py`

  - **Skill gate** — stops a commit, a pull request create (`gh` or `az`), a write
    into the session's memory directory, or a subagent dispatch until
    the conversation has loaded the skill that owns it: `writing-commit-messages`,
    `writing-pr-descriptions`, `maintaining-project-memory`,
    `delegating-to-subagents`. A skill the user does not invoke by name loads only
    when the model decides to - reliably only where the request names its work, and
    not always then - and in the sessions behind this repo most of those that
    committed or wrote memory did so with the owning skill unread, as did five of
    the thirteen that opened a pull request. It stops rather than warns because a
    warning reaches the session beside the call's result, one act too late for a
    commit whose message is already in the command. Each act is stopped once per
    conversation, and so is every act of the same kind sent in the message that
    carried it, since its brief or message was also written before the skill
    was read; a session that declines the skill loses one turn, and a
    subagent's acts are keyed apart from its parent's. A conversation's first stop
    also names the other acts the gate stops whose skills are not loaded, so a
    session that will make one of them loads its skill in the same step instead of
    being stopped again. Where another hook stops
    the same call the session is shown one reason only, so a stop counts once the
    stopped call's result carries the gate's words, and until it does the next act
    of its kind is stopped again, up to three stops in all. In the terminal Claude
    Code shows every hook stop as a red "hook error", so the stop also prints a line telling the
    person watching that nothing failed. It finds the memory directory
    where Claude Code keeps it - under the `projects/` of the config directory,
    `~/.claude` or the one `CLAUDE_CONFIG_DIR` names, or of the directory
    `CLAUDE_CODE_REMOTE_MEMORY_DIR` names, or at the path
    `CLAUDE_COWORK_MEMORY_PATH_OVERRIDE` or the `autoMemoryDirectory` setting names -
    but reads that setting only from the user's, the project's and the local settings
    files, so a directory named in managed settings or on the command line is not
    seen. It reads a shell command by pattern, taking a memory write only where a
    redirect, copy, move, `tee` or in-place edit names the path in full, so a form it
    does not parse passes - an act inside `sh -c` or an interpreter's own code, or a
    write by a path relative to the working directory, among them.
    `DELIVERY_SKILLS_PILOT_ACTS=comment` adds one more act to it, a `gh` comment or review on
    an item someone else opened, or a new issue in a repository that is neither the working
    one nor one under the poster's own login, stopped until `verifying-before-sending` is
    loaded, `feedback` adds a shell read of a pull request's review
    comments or threads that fetches their text - a count, or a thread query or `jq` filter
    whose output holds no `body` or `diff` field, passes; a query written out in the
    command is judged by itself; one that comes from a file, a variable or a substitution,
    or stands beside anything naming comments or reviews, another query that is not as
    plain, or a `gh api` address not shown in full, is judged by every word of the
    command - stopped until `addressing-review-feedback` is loaded, and `prbody` adds a
    `gh pr edit` of its title or description, stopped until `writing-pr-descriptions` is loaded;
    it is off unless the variable is set, and it switches on a pilot that is not yet judged.

### Unwritable report: `unwritable-report.py`

  - **Unwritable report** — stops a subagent dispatch whose brief tells the agent to
    write a file the agent will not be able to write, and says to ask for the report
    in the reply, closed by an end line so a cut shows. Nothing checks a brief
    against the role it is sent to: the agent does the work and hands the report
    back in its reply, cut where it is long, which is what the file was asked for
    to prevent. Two causes are read from the call. The role holds no Write or Edit
    tool, by its definition as the harness loads it - a plugin's, the project's or
    the user's `agents/` file - or by what a built-in role holds; in the sessions
    behind this repo no such role wrote its file with a write tool. Or the file is
    a Markdown one whose name begins with `report`, `summary`, `findings` or
    `analysis`, which Claude Code from 2.1.310 refuses a subagent ("Subagents should
    return findings as text, not write report files"): every such write in those
    sessions was refused, and in a third of those dispatches the agent then wrote
    the file through the shell. It stops rather than warns for the gate's reason, a
    warning arriving after the agent has run; once per file in a conversation, a
    dispatch sent in the stopped one's message stopped with it and the same dispatch
    sent again passing; and it stands back from a call the skill gate is about to
    stop and reads the one the gate lets through, since the harness hands a session
    one reason where two hooks stop a call. Any other hook can still put its reason
    in front of the session in place of this one, so a stop counts once the stopped
    call's result carries this hook's words, repeated until it does, three times at
    most. It under-reports: a
    role defined on the command line or in managed settings, a definition it
    cannot read cleanly, a file the brief names with no writing verb before it, a
    path with a space whose start or end the brief does not show (unquoted, with
    the space in the file name, before a lower-case word, after a word that ends
    like a sentence, or with no drive letter opening the path; quoted, with no drive,
    folder mark or slash opening it and no backslash in its first word; and a folder
    whose name reads as a file's, `site.com Files` or `v1.2 Folder`, is taken for the
    file itself, so the path is cut there), a version
    it cannot read and a write the environment's permissions refuse all pass. Backs
    `delegating-to-subagents`.

### Report not written: `report-not-written.py`

  - **Report not written** — at a subagent's stop, sends the agent back once
    where its brief told it to write its report to a file, the file does not
    exist, and neither a call the agent made nor its reply names the file: the
    agent is told to write what the brief asked for there, in full, and reply as
    the brief asked, or, if that write is refused, to reply with the full report
    again. An agent holding a write tool and given the path still hands the
    whole report back in its reply now and then, and the cut the file exists to
    prevent arrives unannounced. It acts on the agent rather than the
    dispatching session because nothing reaches that session at the return in
    time: a background dispatch's tool result arrives at launch, and its return
    comes as a notice no hook reads. Only a report file counts - a prose file
    the sentence calls a report, notes, findings or the like, or one whose path
    the brief asks back in the reply - since code, data and logs a brief names
    are often scoped out or conditional in ways a pattern does not read. A call
    or a reply that names the file means the agent tried or wrote it elsewhere -
    the harness refuses some report files to a subagent, and a permission may
    refuse any - so it stays silent there, as it does for a name the harness
    refuses unless the harness is known to predate that, a conditional write, a
    path holding a placeholder, a role holding no write tool, an agent that
    handed its report back through the harness's hand-back tool, and a reply
    that is the harness's own error or a user's interruption; it never points
    at another way to write. Backs `delegating-to-subagents`.

### Start without model: `start-without-model.py`

  - **Start without model** — refuses a call that starts another Claude Code session
    without naming its model: the desktop app's session-start tool with its `model`
    field empty, or a start through a terminal multiplexer that names none: a `cmux
    send`, `send-panel`, `terminal <terminal> send --text` or `--command` text
    that runs `claude` with neither `--model` nor `ANTHROPIC_MODEL`, a `cmux
    agent new` or `agents chat new`, a `cmux agent start` whose command is such a `claude`, or
    the same acts in a script its MCP tool runs (`agents_chat_new`, a start typed with
    `terminal_input_write`, a new workspace whose `shell` or `argv` is one). The MCP
    tool is matched as `cmux_exec` under any server name, since that name is the
    user's own configuration. `session_starts.py` holds the one definition of a start,
    which the delegate-unwatched hook and `scripts/skill-reach.py` share. A session
    started that way runs on its starter's model, and a coordinator runs on the
    dearest one, so a build meant for a smaller model runs on the largest and only
    the bill says so. The refusal gives a successor that goes on with a
    filling session's own work that session's model, with no reviewer asked, and for any
    other session, a landing one or a build included, asks for the model the requester named; with none
    named, for the one a stronger reviewer model picks, where one is configured for
    the session, and only that reviewer or the requester puts it above the
    session's own; with no reviewer configured, and a child that writes code, runs
    a bed or reviews a diff, for one tier below the session's own. The choice is
    stated in the line that announces the start. The refusal names no model id, since the hook cannot know the session's tier; a `cmux agent new`
    is told `-m claude/<model>`, since its `--model` takes a harness first, and an `agent start` to give the flag
    to its launcher behind `--`. It passes the
    start tool's shapes its schema gives no model (a proposal's start, an offer
    card, a fork, a cloud session), help, headless and subcommand runs, a start
    whose words a variable may expand to flags, one that names an agent or a settings
    file of its own, a call that sets `ANTHROPIC_MODEL`, prose typed to a session,
    a `cmux send <session> <prompt>`, a script it cannot read, a `cmux agent start`
    that gives no command, another harness, a preset or a session whose settings are
    copied, and a launcher of the user's own; a subagent's model comes from its
    agent definition and is left to `delegating-to-subagents`. It refuses rather than warns because a warning
    arrives after the session has started. Backs `coordinating-sessions`.

### Read tree unentered: `read-tree-unentered.py`

  - **Read tree unentered** — stops a review's dispatch of the plugin's reviewer,
    skeptic or mutation agent while the session stands outside the worktree the
    review reads: `review-pr` is loaded, the brief names a linked worktree of the
    session's repository, and the session stands in a tree at another commit. A
    language server answers for the checkout the session stands in, so a review read
    from the clone gets answers about the clone's branch, and an agent dispatched
    before the session enters has every command refused once it does, which makes
    the first dispatch the last moment the order can be put right. The stop names
    the tree and the call that enters it, and the calls sent in the stopped one's
    message are stopped with it. It says nothing where entering would load project
    configuration the session does not already run - a tracked `.claude/`,
    `CLAUDE.md`, `CLAUDE.local.md` or `.mcp.json`, at any depth, that differs from
    the session's working copy, or one the tree holds uncommitted or ignored - since entering
    a folder loads its instruction files and hooks, and the skill's own rule
    decides there; it compares those files, not what they import or run. It says
    nothing either for a mutation agent with no read tree beside its own, or where
    a session already in a linked worktree could not enter the tree. Where another
    hook stops the same call the session is shown one reason only, the others'
    stops spent unseen: so it leaves to the skill gate a dispatch the gate is
    about to stop and stops the next, and its own stop counts only once the stopped call's
    result carries this hook's words, repeated until it does, up to three stops in all.
    Backs `review-pr`.

### Findings folder: `findings-folder.py`

  - **Findings folder** — stops a review's new findings file, once, when it is
    headed for a later folder of the chain review-pr names its findings folder by
    (`DELIVERY_SKILLS_REVIEW_DIR`, else `XDG_STATE_HOME`'s subfolder, else the
    same under `~/.local/state`) while an earlier one is set, and names the folder
    the chain resolves to. A session writes the path from the convention it knows
    rather than reading the chain in order, so a user who moved their reviews
    finds the file back in the folder they moved away from: in a hand round that
    set the first variable, five of twenty-eight reps that wrote a findings file
    passed over it, and all four live sessions on the small model that wrote into
    the chain passed over it too; the hook stopped each, and each retry went
    where the variable points. It reads a Write and a shell
    redirect, `tee`, `cp`, `mv` or `install`, resolving the command's own
    variables and the environment's; a file that already exists, a round renamed
    within its folder, the clone-root fallback and any path outside the chain
    pass, and the same write sent again passes, since a path the requester named
    wins. It under-reports: a variable a session's shell sets for itself, a path
    assigned only under a condition, a folder a `cd` it cannot follow moves to,
    and a write inside `sh -c` or an interpreter all pass. Backs `review-pr`.

### Wait pattern: `wait-pattern.py`

  - **Wait pattern** — before a shell call or a Monitor, puts the first letter of each
    `pgrep -f` or `pkill -f` pattern the command writes out plain in brackets
    (`pgrep -f scripts/run-suite.sh` becomes `pgrep -f '[s]cripts/run-suite.sh'`), because
    the wait's own command line holds the pattern: a wait that asks whether a process is
    still running finds itself, and two such waits find each other and never end, while the
    bracketed form matches the same process and not the text of a command holding the
    brackets. A shell call is rewritten without a permission decision, so the user's own
    rules decide on the rewritten command (an allow rule naming the old spelling does not
    carry over), and a line says what was rewritten. A Monitor is refused with the
    bracketed command to run again, since the documentation says a rewrite has no effect on
    one. A pattern held in a variable, already holding a bracket, or written in quoted
    text, a heredoc, a comment or a nested `sh -c` is left alone. A background shell
    holding a loop that sleeps, with no `timeout` command, no counter it advances and compares and no
    clock in its condition, is told once per conversation that no deadline was
    found, with a counter to put in its condition, since `timeout` is missing on stock macOS;
    a subagent is told apart from its parent. Over 30 days of kept session transcripts (64,071 shell and monitor calls) it
    reads 590 calls with a plain pattern, 103 of them in an `until` or `while` loop in
    43 conversations, and 198 deadline-less background loops, 187 of them shells; a
    hand reading of 20 of each found no false hit. `DELIVERY_SKILLS_WAIT_PATTERN=0` in the
    environment of the session turns both checks off.

### Session brief: `session-brief.py`

  - **Session brief** — at session start, and again after a clear or a compaction,
    injects the standing rules that hold across every task: writing for people, one
    best fix per finding, re-derive what you promote, memory stays minimal, zero
    comments by default, every message ends with what waits on the requester. Each
    is a pointer to the skill that owns it plus its core in a sentence or three,
    so a user's `CLAUDE.md` no longer needs a copy — they travel
    with the plugin. It also makes a fresh conversation's first tool call a load of
    `tracking-open-asks`, since how a message ends is work no request names. The
    text is [`hooks/session-brief.md`](session-brief.md).

### Cold return: `cold-return.py`

  - **Cold return** — stops a prompt the person typed, once, when it would wake a
    session of 150k tokens or more whose prompt cache has expired, and says the
    price: the whole context written back at the cache-write rate, about twenty
    times a warm turn for the hour-long cache and twelve for the five-minute one,
    with every later turn carrying it again, where a fresh session started from the
    work's hand-over carries a fraction. Anything sent after the stop goes through,
    so going on costs one more send: the prompt stays in the input box. The last
    touch of the cache and its lifetime come from the transcript: the last
    main-thread answer, or request the API did not refuse, since the last
    compaction, and the lifetime the request asked for. A prompt nobody typed (one
    opening on a tag or a bracket after the app's reminders, as a background task's
    notice or another session's note does, or another session's message), a slash
    command (a path the person typed is not one), a headless or other SDK run and a
    subagent pass. The stop is remembered per session and pause
    in the temp folder; where that cannot be written it does not stop, since the
    prompt sent again would be stopped too. A cache the server drops before its
    lifetime is out cannot be seen ahead. `DELIVERY_SKILLS_COLD_RETURN_TOKENS` sets
    the size, and `0` turns it off.

### Context meter: `context-meter.py`

  - **Context meter** — on each prompt past 70% of the context window, injects one
    line naming how far into the window the session has run, so it reaches a seam and
    hands over rather than starting another task. A session has no view of its own
    meter, which is why the rule that asked it to name a seam had to become a
    measurement. The size comes from the transcript's own usage numbers - the input of
    the turn's last main-model call, since a turn that consults an advisor records the main
    model's call before the consult and the one after, and their sum reads about double.
    The transcript names the model but not the window, so the window is found the way
    Claude Code finds the size it compacts at: `DELIVERY_SKILLS_CONTEXT_WINDOW` when
    it is a token count, plain or with `k` or `M` (`500k`, `1M`; anything else falls
    through to the sources below); else `CLAUDE_CODE_AUTO_COMPACT_WINDOW` when it is a
    positive token count written the same way and read as at least 100k, as the CLI
    reads it - a runner that loads no user settings still passes it to its sessions;
    else a number in the user settings (`settings.json` in `CLAUDE_CONFIG_DIR`, or in
    `~/.claude`) under `modelSettings` for the model of the call it counted, then the
    top-level `autoCompactWindow`, where a model's own `auto` takes that model's
    default; else the default, 400k for the Fable models, Sonnet 5 and later, Haiku
    5.5 and Opus 4.7 and later, and 200k for Opus 4.6 and Sonnet 4.6.
    `CLAUDE_CODE_DISABLE_1M_CONTEXT` holds every source but the first to 200k. The
    `--autocompact` flag and project, local or managed settings are not read. Where
    no variable or setting above gives a size and the model id is not one of those -
    an older model's, a gateway's alias, a `[1m]` variant - the session gets no
    window line at all: a window guessed too small shows itself once the session
    passes it, one guessed too large never does, so where the window is unknown the
    meter says nothing of it; `DELIVERY_SKILLS_CONTEXT_WINDOW`, the compact variable or
    a size in the user settings gives such a session its size. `DELIVERY_SKILLS_CONTEXT_WINDOW=0` turns off the
    window lines and the cost line below, for sessions with no person to receive a
    hand-over; a compact window of `0` does not. It warns from 70% of the window it
    finds, and tells a session that can start another one to hand over itself between about
    75% and 85%, once what the person last asked is done, where their instructions ask
    for that, or else to offer it and start nothing before a yes; one whose successor is
    started already is told to start no second one. Where that is smaller than the window the session really runs, the warning
    comes early, so once the session passes the window
    found - the one fact that shows it wrong - it reports that the window
    is bigger than it assumes or a compaction is due and has not come, rather than
    repeating an instruction built on a number just shown to be wrong. It reads
    only usage written since the last compaction, which keeps every earlier line,
    and says nothing until the first turn after one. Below that 70%, or with the
    window unknown, past 300k
    tokens, it speaks once per compaction phase on the prompt after a turn that
    pushed, handed a push over as a `! git push` line or opened a pull request:
    every turn re-reads the whole context, so that durable point is where to write
    the next phase's brief and compact. At the prompt after the first turn
    that made a call it also reports what loaded before the first message, when the
    part this setup adds on top of Claude Code's own exceeds 20k tokens (a tenth of
    a 200k window, kept as a fixed size because every turn re-reads it whatever
    the window), naming the three largest parts: an instruction file by its path
    (the memory index by its name), the skill list (counted whole, the few skills Claude Code bundles among it,
    which its record does not tell apart), an MCP server (its tool schemas, its
    instructions and the names of its deferred tools as one part), the agent list
    (the agent types beyond Claude Code's own), the output style, a SessionStart
    hook's text. It waits for that turn because none of that is in the transcript
    before the first call writes it - a local command, or a prompt interrupted
    before its call, is no turn - and the figures come from that call: its exact
    token count, each part's share of the text it sent. A load that stays over budget is not reported
    in every session: the line comes back once the load grows by a tenth, or
    after a week, from a record in the plugin's data folder (or
    `~/.local/state/delivery-skills/`). It says nothing where the first call's
    usage or request shape was not kept. `DELIVERY_SKILLS_STARTUP_BUDGET` sets the
    budget in tokens, and `0` turns the line off.
    The person gets a line of their own, a `systemMessage` that no model reads and
    the terminal draws where its view shows hook output: at a prompt or after a Bash
    call, once past 70% of the window ("This chat is about 72% full...") and once
    past 85%, and after every automatic compaction, that the earlier part of the
    chat was replaced by a summary. The desktop app does not show it, so the session
    is also asked to say the line to the person at the start of its reply, in their
    language, or nothing where nobody reads its output: at the first prompt past 70%
    and the first past 85%, with the size measured there, even where a Bash call
    already gave the person that line; and once after an automatic compaction. At a
    prompt, a session with a tool that starts another one keeps the figure and gives
    other advice: when it will hand the work over to a new chat itself, where the
    person's instructions have sessions do that, or else that it can, on their yes; one
    whose successor is already started names that chat. The
    Bash call that brings the person's line asks for none of that and hands the
    session its own line, so a long turn, which can pass from 70% to the compaction
    with no prompt, meets the measurement before the window fills. The request at a
    prompt is tested below 85%, with a tool that starts a session at 77% only
    ([record](../evals/context-meter-asks-for-the-persons-line/results/manual-run.md)).
    The 85% text at a prompt, the request after a compaction and the session's line
    after a Bash call are unverified: they landed as a loan, and its `BACKLOG.md`
    entry holds the readings that keep them or take them out. A phase, the stretch
    between two compactions, is told once per band. After a Bash call that is held
    by marker files in a `delivery-skills-window-<user id>` folder in the temp
    folder, created exclusively, so parallel calls that return together give one
    line; at a prompt it is read from the transcript, so a prompt another hook
    stopped, which leaves nothing there, gives the line and the request again when
    it is sent again. Where that folder cannot be made, or is a link or another
    user's, only the session's line at a prompt goes out; where it is there but
    cannot be written, a prompt still gives every line, and a Bash call or a
    compaction gives none. The lines at 70% and 85% need a window that is known and
    not yet passed, and are not said where the project's own settings give an
    `autoCompactWindow` and no variable sets the size, since the meter does not
    read it and the figure would be wrong. The line
    after a compaction gives no figure and needs no window. It names no cause
    either: an automatic compaction does not mean the window filled, since Claude
    Code also compacts a large session that comes back after about an hour idle. A
    compaction the person asked for brings no line. All are silent in a subagent and
    turned off with the window lines. After a Bash call only the transcript's last
    megabyte is read. The size read as a compaction ends is the size before it, and
    is kept so that the next reading does not report it. A Bash call that fails
    fires no event the meter listens to.

### Poll watch: `poll-watch.py`

  - **Poll watch** — after a forge query (`gh`, `az` or `glab`) answers with a pending
    state - `in_progress`, `queued`, `pending` - for the third time running, injects
    one line beside the result, once per compaction phase: every turn re-reads the
    whole context, so each check costs a whole-context turn, where one blocking wait
    costs one - for a `gh pr` query of a request on github.com the bundled `watch-pr.py`,
    which also ends on a comment, a review or a waiting thread, and otherwise the tool's own
    (`gh run watch`, `gh pr checks --watch`) or a loop with a timeout in one call, or either run
    in the background, whose completion notice wakes the session once. A skill sentence would not reach that moment:
    `budgeting-agentic-work`, where it would sit, is not loaded while a session polls.
    A poll is re-typed between checks, so the query is its leading words up to the
    first flag or redirection, which carry the run or request number; a form that puts
    a flag first, such as `gh run view --repo o/r 123`, reads every run as one query,
    as every `az` query does, its ids being flags. The tool's own wait (`--watch`,
    `gh run watch`, `--live`) is the blocking call, never a check, though its output
    repeats the pending rows it printed while waiting, and it ends a run of checks.
    Only a forge CLI's answer is read, since code and documents other commands print
    say "pending" with nothing waiting. A call that exits non-zero never reaches the
    hook, so a bare `gh pr checks`, which exits 8 while checks are pending, is seen
    only through a filter such as `| head`. A background command's own output file is
    left to the harness, which since 2.1.300 tells a session not to poll it. It reads
    only the call's own line of the conversation, found from the records under the
    call's prompt id, since a transcript also holds what a rewind or a second resume
    of the session wrote; the calls and results a batch of parallel calls leaves off
    that line are read with it. Replayed
    over 675 kept session transcripts, it spoke five times: four at a run checked
    three times while it was still running, and once early, after three pushes whose
    new runs were each checked once.

### Thread unread: `thread-unread.py`

  - **Thread unread** — after a shell call that reads a tracker item's description
    without the comments under it (`gh issue view` and its `--json` body forms, a
    `gh api` read of one issue, `glab issue view`, `az boards work-item show`, a
    work item read through `az devops invoke`, `az rest` or `curl`), injects one
    line per item naming the command that reads the thread. A rule the item's author
    adds days after filing it lives only there, and work planned from the first read
    is built faithfully and closes the item without it. It is advice: the read has
    already run. It says nothing where the same command asks for the thread, where
    the conversation read it earlier, where the read's own output counts no comments,
    or where it has named the item already. A thread read counts only where it
    brought the comments back: not one sent to the background, too large to be
    shown, searched with `grep`, or cut by a `head` or `tail` whose limit the output
    reached. List and search reads, pull and merge requests, GraphQL and tracker
    tools other than these clients are not covered, nor is an item a loop's variable
    names. Replayed over 1,078 kept session transcripts and 777 subagent ones, it
    saw 358 description reads and spoke after 179 of them, once per item. A thread
    read followed unprompted after 42 of those. For 114 of the other 137 the tracker
    could still say what the item carried at the time: 58 had at least one comment,
    which went unread, and 56 had none, mostly after reads of chosen JSON fields,
    whose output holds no count to be silent on.

### Long wait: `long-wait.py`

  - **Long wait** — after a shell call in a subagent that ran longer than its prompt
    cache lasts (five minutes, an hour where its writes were made for one), at a
    context of 100k tokens or more, injects one line per agent: the next call re-reads
    the whole context at full price where a call inside the window reads it at a tenth,
    so a further wait is cut into slices under the lifetime (a poll loop capped at
    240 seconds, run again; a job that needs longer goes to the background), each
    slice costing a tenth. It speaks after the first long wait and never at the
    command, because a command does not say how long it will run: of the shell calls
    in kept subagent runs at that size, 11% of the loops that poll and 3% of the suite
    runs reached five minutes, so a stop on their text would be wrong nineteen times
    in twenty, while an agent that has waited long once waits long again (137 of
    the 218 cold shell waits followed an earlier call of four minutes or more in the
    same run). It is registered for a call that fails as well, since a wait that hit
    the tool's own ten-minute limit comes back as a failure. A main session is left to the cold-return
    stop. The call's age is the time since its record was written, so a pause before it
    ran counts, and a lifetime is read from the latest writes that carried tokens: with
    none in reach it says nothing. A marker in the temp folder keeps two calls that
    return together from both speaking before the first line reaches the transcript.
    An agent whose id's SHA-256 starts with an odd byte is never told, so the kept
    transcripts hold a control; the rule lives in the hook, one constant ends it. The hook is off until
    `DELIVERY_SKILLS_LONG_WAIT=1` is set in the environment of the session that runs
    it: unset or any other value, it says nothing and leaves no marker, so
    installing the plugin changes no session until its owner opts in.
    Replayed over the 525 kept subagent runs that made a shell call, it speaks in
    78, each after a shell call of five to twenty-one minutes; 54 of those runs wait
    five minutes or more again, 123 waits in all. Replayed over the 216 subagent runs
    kept since the CLI began moving a long foreground call to the background at about
    three minutes, it speaks in none: the longest foreground call ran 185 seconds, and
    a long wait there ends as a background-task notice, which the hook skips by design.
    Whether an agent slices its next wait once told a replay cannot show; on one live
    run of a small model given two 320-second waits it cut the second into 240 seconds
    and 80.

### Landing sweep: `landing-sweep.py`

  - **Landing sweep** — at the end of a turn that changed a rule file (a `SKILL.md`,
    `CLAUDE.md`, `CLAUDE.local.md`, `AGENTS.md`, `GEMINI.md`, `CONTRIBUTING.md` or
    `README.md`, a contract directly under `agents/`, a `.md` under
    `skills/<name>/references/` or under a `references/` beside a `SKILL.md`), hands the
    session the lines elsewhere in the repository that still carry what the change
    replaced: the headlines of a list the change added to and the heading above it, and
    five-word runs of the text it replaced or of the paragraphs beside an addition. A
    rule landed in the file that owns it leaves every other copy - a checklist further
    down, a README's paraphrase, the short form in `CLAUDE.md` - reading as complete
    while wrong, and a session asked to find them searches for the subject's name, which
    a short form need not carry; what every copy does carry is the words the change
    replaced, and nothing else in the work asks for a search on those. On two eval cases
    where one item joins a list that three other places repeat, every session without it
    left the copies in the other files stale and every session with it brought them into
    line; handed a dated review quoting the old wording and a sibling document saying
    the same things to another reader beside the real copies, every session left both,
    as every session without it did. It snapshots the rule files at each prompt, sees a
    change to a rule file outside the working tree it works in only where the turn used
    `Edit` or `Write`, speaks at most once per prompt, and tells the session to leave a
    record, a quote or a test fixture of the old wording, and every line where the
    change is a trial it will revert. It finds a copy only by those phrases, and some
    changes yield none, a new or deleted file among them; an item inserted into a list
    of fewer than two items, or a list started, is read as a prose addition, by the
    paragraphs beside it - where the same change rewrites a line beside it, by the words
    it replaced instead. Some lines that carry a phrase are left out as well, among
    them: the lines the turn itself wrote in a rule file or with `Edit` or `Write`, with
    the rest of their paragraph or list item in another file and, in the rule file a
    phrase came from, their whole list and, for a phrase read from the paragraphs beside
    a prose addition, those paragraphs; a line in a file the turn did not write that
    way, where that file holds only one of a changed rule file's phrases and the rule
    file yields several; a match starting on a Markdown heading, a line opening with `#`
    and a space outside a code block; and every file git ignores, which is an untracked
    file the ignore rules of its own working tree match - a change to one is not swept
    at all - but for a `CLAUDE.local.md`, whose usual state is ignored: a change to one
    is swept and that file itself searched, though inside an ignored directory only
    where the turn used `Edit` or `Write`, while one the turn did not change is not
    searched. So its silence does not prove every copy current. Outside a git repository
    it searches the text documents under the working directory, or, for a changed file
    outside that directory, that file alone.

### Open-asks drift: `open-asks-drift.py`

  - **Open-asks drift** — at the end of a turn whose final message closes with the
    list of open items, compares that list with the last one the session showed and
    hands the model two things: a number that held one item and now holds another,
    and a number that left with no line naming it. The requester answers the list by
    number, so a reused number sends "2: yes" to a question nobody asked them, and an
    item gone unsaid reads as settled. The model sends the corrected list before the
    turn ends, once per prompt. The list is the last table whose every row opens with
    a number and whose items are questions or whose closing cells open with Taken or
    Waits; the one before it is looked for on the stop's own line of the
    conversation, across compactions, up to twelve of the requester's messages back:
    a transcript also holds what a rewind or a second resume of the same
    conversation left, and a list there was never shown ahead of this one. An answer
    the session took itself stands above that table as a numbered line whose number
    comes back in its closing "say 3 to change it", and holds its number too: one
    given later to another question is handed over, whether the list since has shown
    it or not. A line in the message itself is never handed over, since a row becomes
    a line under its own number and the line may name it in other words. A "went
    ahead" line is dropped by rule once the requester has written, so no line's
    absence is reported: a "will do" line dropped before its act is done goes
    unreported too. Neither is any item's absence reported by a message with no
    table, where a lone waiting item is a sentence the hook does not read. Two
    limits: a line written in another language is not read, so a reuse of its number
    is missed, and a line the session only quotes from someone else is taken for its
    own. A number
    counts as said when any line outside a table names it, the requester's own reply
    included, and two items sharing a word are read as one item reworded, so the
    hook under-reports on both counts. Backs
    `tracking-open-asks`, whose rule that a number that leaves stays retired, with
    the leave said beside the list, a session keeps in a short exchange and loses
    over a long one, where each list is composed anew: replayed at every stop of the
    149 kept sessions that close messages with the list, it speaks at 227 of 1,483
    such stops, in 42 sessions. Of 40 reused numbers read by hand, 38 held another
    question and 2 the same one reworded past a shared word; of 20 unsaid leaves,
    19 were items gone with no line saying how, 8 of them never answered, and 1 was
    a pair of rows that were themselves the notice of a leave.

### Unverified major: `unverified-major.py`

  - **Unverified major** — at the end of a turn that wrote a review's findings
    file holding a major finding, hands the review back once when no second
    reader ran: review-pr's Pass 2 skips its verifier only on an inline diff
    with no major finding, and runs take the skip on the diff's size alone, so
    the finding most worth a second read reaches the author on one reader's
    word. The major is read from the file's frontmatter, or its Pass 1 section
    where the session graded one down on its own; the second reader is a
    `refute-verifier` dispatch, or another role briefed to refute the findings,
    bound to the review by the commit or path its brief names or by where it
    sits between findings files. Replayed over the kept review runs it speaks on
    eight of 131, each a major with no reader, and on none of the real sessions'
    review turns; it reproduces a measured skip of four runs in five on the
    suite's model and one in five on a weaker one. It stays silent while a
    review agent still runs, where review-pr was never loaded, on a later round
    whose only major an earlier round verified, and on a rewrite of a file an
    earlier session wrote, as posting does. Backs `review-pr`.

### Review sized: `review-sized.py`

  - **Review sized** — at the end of a turn that wrote a review's findings file,
    hands the review back once when its Pass 1 readers were not dispatched for a
    change past the skill's threshold by the diff's own count. review-pr reads a
    diff inline only under roughly 300 changed lines and does not say what a line
    is, so a run that counted source lines alone took the inline path for a change
    of about 370 lines with a third of them source. The hook counts what the
    file's frontmatter names (the range of a later round, where both its ends
    share one merge base with the base branch, else the merge base to the
    reviewed commit, else the base branch) as added plus deleted lines of every
    file in the session's own clone, speaks above 360, 120% of the threshold so
    the skill's "roughly" is not tripped by 305, and names the three largest
    files. It lets the session answer in one line instead where the requester
    asked for an inline read, or where most of the count is generated, lock or
    vendored files: it names those files and the count left in the findings
    file, and keeps the inline read only where that count is under the
    threshold. The mutation axis beside an inline read is not a reader.
    Replayed over the 113 kept reviews whose clones still hold their commits it
    speaks on 15 inline reads past 360: 3 real, 1 where the requester had said
    not to dispatch, and 11 where generated plan output made the count; over the
    11 review turns the 30-day transcript store holds it speaks twice, both on
    generated output. Backs `review-pr`.

### Delegate unwatched: `delegate-unwatched.py`

  - **Delegate unwatched** — at the end of a turn in a session that started
    another, names once each child it is stopping with no wait armed on: a
    session started in a terminal pane reports to nobody, so its finish, or its
    question for the requester, is found only when the requester asks why
    nothing is tracking it. A start is what the start-without-model hook reads as
    one, from a shell or in a script the multiplexer's MCP tool runs, a command
    there whose first word `DELIVERY_SKILLS_SESSION_LAUNCHERS` names (a
    space-separated list of launchers of your own that start a session, which
    no hook can resolve, each by its bare name, since a path typed before it is
    dropped and a path in the list matches nothing), or the
    desktop app's start tool with a proposal id or the user's ask; a start whose
    result says its turn end comes back as a note is watched already, and so is a
    `cmux agent new` with `--report-to`, or with `--parent` and no `--detach`, which
    prints the child's reply, unless the call's own result shows it failed, which a
    pipe hides, as does a background call with `--report-to`; one with `--parent`
    is not watched either where the call may have ended before that reply: sent
    or moved behind, or cut by a time limit or a stop. Work a
    script sends to a session this one did not start counts as a child too, as
    when a coordinator takes over another's workers, unless a prompt it was given
    names that session: a message sent from a shell is how a worker reports, and
    never counts. A child leaves when a later call closes its workspace, tab or
    terminal, sends it `/exit` or `/quit`, or archives, stops or deletes its session. Any
    background command, Monitor, wake-up or schedule still running counts as a
    wait, the multiplexer's own background command and watch among them, since
    the hook cannot tell a loop that reads the child from a build; a wait inside
    a script ends with the call and counts for nothing. A loop over values the
    script works out, or a chat started inside a helper function, is read as one
    child however often it runs; a start whose command text is a helper
    function's parameter, and a close whose target is one, are not seen. The
    line asks for one
    background command that ends on each event the session would act on and on
    a quiet bound, or for the child to be closed, and lets a session handing
    its work to a successor say so in one line. Replayed over 575 kept
    coordinator transcripts it speaks 14 times, each on a session that had
    started another and left it unread: 6 with a child still running or its
    report unread, 8 at a hand-off to a successor. Replayed again once it read
    the multiplexer's MCP tool, over 197 transcripts of the days that tool was in
    use, it speaks 38 times: 13 with a worker running, 1 on work handed to
    sessions that already ran, 21 at a hand-off to a successor, 2 on a session
    opened for the requester's own use and 1 on a one-prompt trial. `coordinating-sessions` holds
    the step the line asks for, under "A child's silence is not news".

### Uncommitted changes: `uncommitted-changes.py`

  - **Uncommitted changes** — at the end of a turn, names the tracked files left
    uncommitted, so a backlog entry lands in a commit of its own as soon as it is
    written and no stray change is left for a later session to explain or step
    around. It speaks once per set of paths, because the end of every turn is the
    same moment as the end of the session.

### Hand-over width: `handover-width.py`

  - **Hand-over width** — at the end of a turn, reads the final message and warns on
    a command line wider than 120 columns, in a fenced block that is unlabelled or
    names a shell, or in an inline span opening with `! `, because a command copied
    from a display that wrapped it arrives as fragments the shell runs one by one;
    the width is a guess at a plain terminal, since no hook can read the display.
    The rule lives in the hook alone: `tracking-open-asks` puts a command the
    requester must run on their list but says nothing of how wide it may be, since
    a sentence there would load into every session to guard one moment.

### Table command: `table-command.py`

  - **Table command** — at the end of a turn, reads each table in the final message
    and warns on a command inside a cell - an inline code span opening with `! ` or a
    common command word and an argument - because a cell wraps a command at its
    column's edge, where it is copied in fragments, and its unbroken length squeezes
    the other cells until the terminal stops drawing the table as a grid. Backs
    `tracking-open-asks`, which puts such a command whole in a fenced block above the
    table.
