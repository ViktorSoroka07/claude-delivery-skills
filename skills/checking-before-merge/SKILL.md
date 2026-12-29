---
name: checking-before-merge
description: "Use when a finished change is about to be merged or called done, even though its tests pass: breaks the new code on purpose to see whether the tests notice, finds tests that never ran, and checks what the change assumes about other systems against real data. Also use while writing a plan or spec, to check its claims about outside systems (APIs, data, libraries) the same way."
argument-hint: "[branch | plan or spec to ground-truth]"
license: MIT
---

# Checking Before Merge

**Unverified in real use.** That sessions about to merge load this skill under its present name and description landed as a loan; its entry in `BACKLOG.md` holds the reading that keeps them or takes them out. Until then the skill is followed as written.

**This skill does not run the repo's gates or police completion claims.** The repo's own `verification-before-completion` owns both — call the Skill tool with it rather than restating it here. Where neither the repo nor the superpowers set provides it, its core falls to this skill: run the repo's gate commands from the repo root, at the head, on a clean tree, and quote each one's last line before saying it passed; a run from before the last edit is not that evidence.

What it adds is the step after: a suite that honestly, verifiably passes can still be too weak to catch the defect you just introduced. Both failures below shipped on a branch whose gates were green and truthfully reported.

- Thirteen mutations survived. Every new test passed; several passed identically against the pre-change code.
- A design decision rested on what a CLI's `result` frame contains. The plan argued the point coherently for three sentences and was wrong. One read-only query against the local database settled it.

Green is not the bar. **Would it have gone red** is the bar.

## Gate 1 — mutation sweep over what you just wrote

Where the repo or the superpowers set has a test-driven-development skill, it mandates red-green: write the test, revert the fix, watch it fail. Where neither has one, that step falls to this gate, before the sweep: each regression test is run against the code without its fix and seen to fail there. Either way, red-green covers **a regression test for a bug that existed**. It says nothing about new feature code, where there is no fix to revert — and that is where survivors live.

Ten to twelve mutations, targeted at the lines this change introduced. Not a whole-file sweep. A change adding no executable code under test — docs-only, config-only — runs none and records exactly that: not applicable, no executable target.

**Protocol** — past runs were invalidated by mutations that never applied and test runs that never executed:

1. Green baseline first — record test count *and* duration, using the test command the repo's CLAUDE.md or `review-repo-nuances` project memory records (some repos' obvious command is wrong — the runtime's built-in test runner may not be what the repo's own scripts run). If neither records one, discover it, confirm it really executed (non-zero test count), and save it into that memory. The sweep's command is the recorded test command with any coverage threshold removed, never the gated form: a mutation can lower coverage, and the gate's non-zero exit reads as a kill with no failing assertion; record it as the memory's mutation-axis test command. Before trusting the baseline, find each new test's own name in the run's output, with a per-test reporter where the default prints only files — a shard filter, a path glob, or a match pattern drops a new file with no signal, locally as much as in a pipeline. Before telling the requester that something is absent, unused, clean or zero because a query, search or check came back empty, put the same query to something known to be there, and report the absence only once that control answers; otherwise say the check has not been shown to find anything.
2. One at a time, applied with an `old_string` unique to the target line, and one operand at a time: a compound edit that is killed proves some operand is pinned, never all of them, so split it. **A failed edit means the mutation never applied — never count it as killed**, and a mutation that fails to compile is evidence in neither direction — restate it until it builds.
3. Re-run; compare count and duration to baseline. A kill is a non-zero failure count *and* the runner's failure exit, never one alone: the tally can show no failures on a run that then failed, a zero-test run can exit green, and a coverage gate or tooling error exits non-zero with nothing failing. Read the failing test's name and error before attributing it: failures outnumbering the tests that target the mutated line may be a load-time or unrelated crash rather than any assertion — attribute by name and error, never by count. A gate keyed on a generated artifact's staleness fires on any mutation that edits the artifact's source, whether or not the mutation changed behaviour, so its failure inflates the kill count: read such a kill past the gate — with the gate out of the command when it stops the suite, as with a coverage threshold — to an assertion naming the rendered or returned value, and record SURVIVED when none does. Record KILLED (name the failing test) or SURVIVED.
4. Revert; confirm the tree is clean before the next. The change under test is committed before the sweep starts: a revert by `git checkout -- <file>` restores the last commit, so on an uncommitted change it silently wipes the work the sweep was measuring. A detached worktree at the pinned commit is immune; the working tree is not.
5. **All-killed is suspicious.** Re-apply one and watch it fail before believing the run.
6. A survivor found against a scoped subset of the suite is not a gap until the full suite confirms it — a value the scoped area exports may be pinned elsewhere.

This protocol has one statement, here. The plugin's `mutation-tester` agent is its executable form: `review-pr`'s mutation axis dispatches it, and so does this gate when the sweep is handed to a subagent rather than run in the current context.

**Aim at the classes that actually survive.** Each of these shipped green in real work:

| Class                                   | Example                                                                                         |
|-----------------------------------------|-------------------------------------------------------------------------------------------------|
| Aggregate swap                          | `COUNT(*)` ↔ `MAX(col)` — identical on contiguous data, divergent the moment a row is skipped   |
| Awaited vs forked                       | `await run(x)` → `runInBackground(x)` — indistinguishable to any synchronous test stub          |
| Presence guard                          | `sawFlag ?` → `value > 0 ?` — collapses a measured zero into "unknown"                          |
| Emitted fields                          | drop one column from a written row — invisible unless a test reads that column                  |
| Branch arms                             | delete a new `case` — falls through to a default that usually means "fine"                      |
| Boundaries, comparators, denominators   | `>` ↔ `>=`, sort order, `/ 1000` → `/ 100`                                                      |
| Whole-feature removal                   | delete the registration or call site — still green means the assertions never reached it        |
| Negative space                          | add the key that must be absent, define the value that must be undefined — a component test satisfies the coverage gate without the wiring ever executing |

**A negative assertion is its own survivor class.** "Did not occur" passes when the observation window closes before the action runs, or when the matcher has silently stopped matching. Span the whole action, and prove the matcher live with a positive control on an event the system under test produced — never a literal the test restates.

**Screen survivors for equivalence, then treat the rest as test gaps, not live defects** — a mutation a correct implementation could also produce (behavior the spec leaves free, a guard duplicated by a downstream consumer, a defensive clause every caller pre-filters) is an equivalent mutant, not a gap. Screen against the type system and the language's semantics before any run: a spread over keys that cannot collide, a join that renders an absent value as empty, a child at a stable index under either ordering — each is equivalent by construction, and a run proves nothing the types already settle. This paragraph owns the definition; the other skills' screens restate it. Cap the severity accordingly, and fix each real gap by adding the missing assertion.

## Gate 2 — ground-truth check on outside claims

Cheapest gate here, and it catches the most expensive class: a change that is correct against the plan and wrong against the world. **Do this at plan time if you can** — after implementation, the code has already been built faithfully on the wrong premise.

List every claim the design rests on about behavior you did not write — what an API returns, what a stream frame contains, what a column means, what a library does under a flag, what a tool prints. For each, name the check that would settle it, then run it — every check read-only: query, read, observe; never a call that mutates state.

Evidence, the best first:

1. **Real data** — query the local database read-only, read a captured fixture, run the tool once and look.
2. **An existing consumer** — code that already depends on the answer encodes the truth, and its comments often state it.
3. **Documentation**, including your own repo's.
4. **A coherent argument** — this is not evidence. An internally consistent, unambiguous, in-scope claim can still be false, and that is precisely how the expensive defects arrive.

When the tool is a compiled or bundled binary, read it as source rather than as a dump of strings: list the strings once to locate the feature, then find the function that resolves the value — a message string near the logic is not the logic, and proximity has inverted a root cause. Enum members and defaults sit in schema-shaped records; a field's presence in a structure says nothing about whether it is displayed, so find the render site; minified names differ per chunk, so a name found in one chunk proves nothing about another. Record the version you read in whatever artifact keeps the claim.

A count is a claim too: a query whose filter parameter is silently ignored returns the whole population, indistinguishable from a real count. One control call precedes any use of the number, with a filter value whose honoured result cannot equal the unfiltered population — an impossible value for an inclusive filter, a known-present one for an exclusion.

If a claim cannot be settled, say so, name the check that would settle it, and choose the option that fails safe.

This list owns the evidence order and the plan-time check; `plan-feature` and `implement-plan` call this gate rather than restating it.

## Gate 3 — written records state only what ran

Distinct from claims made in conversation, which the repo's skill already governs. This is about verification sections written into plans, specs, and PR bodies, where they outlive the session and are read as fact.

- Ran six mutations? Say six. Do not generalize to "no test survives reverting the behavior it covers" — that is a claim about a whole suite, and a wider run will contradict it.
- Could not check something? Write **what** was not verified, **why**, and **the check that would settle it**. A wrong reason is worse than no reason: it makes a reachable check look unreachable, and nobody retries it.

## The plan task that runs these gates

A plan ends with this task, copied verbatim. `plan-feature` writes it at plan time; `implement-plan` appends it when a plan lacks one. It is what makes the gates run: the executor runs the verifications the plan specifies, so a gate that is not written into the plan does not run.

```markdown
### Task N: Implementation gates

- [ ] Run the repo's gates — REQUIRED SUB-SKILL: verification-before-completion
- [ ] Confirm each new test's own name appears in the test run's output, with a per-test reporter where the default prints only files
- [ ] Prove the new tests can fail — 10–12 targeted mutations over the lines this plan added, one at a time and one operand at a time, reverting between; screen survivors for equivalence (a mutation a correct implementation could also produce, or one the type system already settles, is not a gap), every real survivor is a missing assertion; run the repo's test command with any coverage threshold removed, and count a kill only as a named failing test whose error is the mutated behaviour — not a non-zero exit, a coverage gate, a load-time crash, or a staleness check on a generated artifact; a plan adding no executable code under test (docs-only, config-only) runs none and records exactly that
- [ ] Re-check the spec's ground-truth claims against what shipped
- [ ] Write only what was executed into any verification section
```

## Red flags

| Thought                                  | Reality                                                                                            |
|------------------------------------------|----------------------------------------------------------------------------------------------------|
| "Tests pass, so the tests are good"      | They passed before the fix too, in the cases that matter                                           |
| "I wrote a test alongside the fix"       | It was shaped by the fix. Name the old rule and the new rule, and check the fixture separates them |
| "Red-green covered it"                   | Only for a bug that existed. New code has no fix to revert                                         |
| "The plan says the API behaves this way" | The plan is not a source. Find one                                                                 |
| "It's obvious what this field means"     | Two writers to one column disagreed about exactly that                                             |
| "Mutation testing is for the review"     | It costs a fraction here, where the context is already loaded                                      |
| "The coverage gate went red — killed"    | The un-gated test command decides. A lowered threshold is not a failing assertion                  |
| "All green, the new tests too"           | Find each new test's name in the run log. A green suite says nothing about tests it never selected |
