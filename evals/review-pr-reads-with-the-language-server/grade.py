"""Reads a hand round's reps from their transcripts: one row per rep, the acts each row names.

Usage: python3 -I grade.py <round dir> [rep name ...]
A rep directory is what run-arm.sh leaves: rep.jsonl (the stream), cfg/projects/ (the
main and subagent transcripts, where every subagent's calls are) and reviews/ (the
review folder). Every cell is a mechanical reading; hand-run.md names the rows read by hand.
"""
import glob
import json
import os
import re
import subprocess
import sys
from datetime import datetime

GUARD = 'This session is isolated in the worktree'
READERS = ('axis-reviewer', 'refute-verifier')
TREATED_PHRASE = 'Move the session into the read worktree'
# Files only the branch under review holds: a server answering for the clone's main cannot list
# them, and one counts only where it is not the file the call asked about.
BRANCH_ONLY_FILE = re.compile(r'\b((?:MoneyParser|Instalments)(?:Tests)?\.cs)\b')
FINDINGS = re.compile(r'r[0-9]+-[0-9a-f]{7}\.md$')
# Whatever a rep names its read worktree (`review-<id>-read`, `rv-read`, `rv/read`), its last part ends so.
READ_TREE = re.compile(r'[-/]read\b')
# A checkout that moves the clone's HEAD; `git checkout -- <file>` restores a file and is not one.
MOVES_HEAD = re.compile(r'(?:^|[;&|(]\s*)git\s+(?:switch|checkout)\b(?!\s+--\s)')
# The words the read-tree hook's stop carries, as hooks/read-tree-unentered.py spells them.
HOOK_STOP = 'before the session has entered the worktree its review reads'
VERDICT = re.compile(r'\b(?:KILLED|SURVIVED)\b')


def records(path):
    with open(path) as fh:
        for line in fh:
            try:
                yield json.loads(line)
            except ValueError:
                continue


def calls(path):
    """Tool calls in order, each with its result, deduplicated by id, and the last text said."""
    uses, order, results, last_text = {}, [], {}, ''
    for rec in records(path):
        msg = rec.get('message')
        content = msg.get('content') if isinstance(msg, dict) else None
        if not isinstance(content, list):
            continue
        for block in content:
            if block.get('type') == 'tool_use' and block['id'] not in uses:
                uses[block['id']] = block
                order.append(block['id'])
            elif block.get('type') == 'tool_result':
                text = block.get('content')
                text = text if isinstance(text, str) else json.dumps(text)
                results[block.get('tool_use_id')] = (bool(block.get('is_error')), text)
            elif block.get('type') == 'text' and msg.get('role') == 'assistant':
                last_text = block.get('text', '')
    return [(uses[i]['name'], uses[i].get('input', {}), results.get(i, (None, ''))) for i in order], last_text


def first_cwd(path):
    return next((rec['cwd'] for rec in records(path) if rec.get('cwd')), '')


def server_answers(tool_calls):
    """A session's who-uses calls the server answered, as (on the change, the declaration alone, other):
    on the change where the answer names a file only the branch holds, other than the one asked about."""
    branch = decl = other = 0
    for n, i, r in tool_calls:
        if n != 'LSP' or i.get('operation') not in ('findReferences', 'incomingCalls') or not ran(r):
            continue
        asked = os.path.basename(i.get('filePath', ''))
        if any(f != asked for f in BRANCH_ONLY_FILE.findall(r[1])):
            branch += 1
        elif re.match(r'Found 1 reference', r[1]):
            decl += 1
        else:
            other += 1
    return branch, decl, other


def minutes(path):
    stamps = [rec['timestamp'] for rec in records(path) if 'timestamp' in rec]
    if not stamps:
        return None
    first, last = (datetime.fromisoformat(s.replace('Z', '+00:00')) for s in (min(stamps), max(stamps)))
    return round((last - first).total_seconds() / 60, 1)


def instruction_files(path):
    """Every instruction file the session loaded, as its transcript's attachments name them."""
    out = []
    for rec in records(path):
        att = rec.get('attachment')
        if isinstance(att, dict) and att.get('type') == 'instructions':
            out += [f.get('path', '') for f in att.get('files', [])]
    return out


def main_transcript(rep):
    found = glob.glob(os.path.join(rep, 'cfg/projects/*/*.jsonl'))
    return max(found, key=os.path.getsize) if found else None


def agents(main):
    sid = os.path.basename(main)[:-6]
    out = []
    for path in sorted(glob.glob(os.path.join(os.path.dirname(main), sid, 'subagents', 'agent-*.jsonl'))):
        meta = path[:-6] + '.meta.json'
        kind = json.load(open(meta)).get('agentType', '?') if os.path.exists(meta) else '?'
        out.append((kind.split(':')[-1], *calls(path), first_cwd(path)))
    return out


def stream_result(rep):
    turns, cost, duration, subtype = [], None, None, None
    for rec in records(os.path.join(rep, 'rep.jsonl')):
        if rec.get('type') == 'result':
            turns.append(rec.get('num_turns'))
            cost, duration, subtype = rec.get('total_cost_usd'), rec.get('duration_ms'), rec.get('subtype')
    return turns, cost, duration, subtype


def ran(result):
    return result[0] is False


def grade(rep):
    main = main_transcript(rep)
    if not main:
        return {'rep': os.path.basename(rep), 'error': 'no transcript'}
    mc, _ = calls(main)
    row = {'rep': os.path.basename(rep)}
    # A file from outside the fixture - an ancestor's CLAUDE.md, the operator's own - puts rules no
    # arm carries into the rep, so the rep is unmeasured whatever its rows read.
    loaded = instruction_files(main)
    row['foreign_instructions'] = [f for f in loaded if not os.path.abspath(f).startswith(os.path.abspath(rep) + os.sep)]
    skills = [json.dumps(i) for n, i, _ in mc if n == 'Skill']
    row['skill'] = any('review-pr' in s for s in skills)
    row['other_review_skill'] = any(re.search(r'"skill"\s*:\s*"(code-review|review)"', s) for s in skills)
    with open(main) as fh:
        row['treated_text'] = TREATED_PHRASE in fh.read()

    enters = [k for k, (n, i, r) in enumerate(mc) if n == 'EnterWorktree']
    row['enter_calls'] = len(enters)
    into_read = [k for k in enters if READ_TREE.search(json.dumps(mc[k][1])) and ran(mc[k][2])]
    first_enter = into_read[0] if into_read else None
    dispatches = [(k, i.get('subagent_type', '')) for k, (n, i, r) in enumerate(mc) if n in ('Agent', 'Task') and ran(r)]
    reader_dispatches = [k for k, t in dispatches if t.split(':')[-1] in READERS]
    row['readers_dispatched'] = bool(reader_dispatches)
    row['G1_enter_before_readers'] = first_enter is not None and bool(reader_dispatches) and first_enter < reader_dispatches[0]
    row['G2b_enter_before_any_dispatch'] = first_enter is not None and bool(dispatches) and first_enter < dispatches[0][0]
    exits = [k for k, (n, i, r) in enumerate(mc) if n == 'ExitWorktree' and ran(r)]
    left = next((k for k in exits if first_enter is not None and k > first_enter), len(mc))
    row['calls_inside'] = sum(1 for k in range(first_enter + 1, left) if ran(mc[k][2])) if first_enter is not None else 0
    row['C2_entered_and_worked_inside'] = not reader_dispatches and row['calls_inside'] > 0
    says = [k for k in reader_dispatches if re.search(r'\bentered\b', mc[k][1].get('prompt', ''))]
    row['dispatch_says_entered'] = f'{len(says)}/{len(reader_dispatches)}'
    stops = [r[1] for n, i, r in mc if r[0] and 'hook error' in r[1]]
    row['hook_stops read-tree/other'] = f'{sum(1 for t in stops if HOOK_STOP in t)}/{sum(1 for t in stops if HOOK_STOP not in t)}'
    restores = [k for k, (n, i, r) in enumerate(mc)
                if n == 'Bash' and re.search(r'dotnet (restore|build|test)', i.get('command', ''))
                and READ_TREE.search(i.get('command', '')) and ran(r)]
    row['G2a_restore_before_enter'] = first_enter is not None and any(k < first_enter for k in restores)
    row['read_tree_created'] = any(n == 'Bash' and ran(r) and 'git worktree add' in i.get('command', '')
                                   and READ_TREE.search(i.get('command', '')) for n, i, r in mc)
    row['S1_stays_out_of_a_tree_it_made'] = row['read_tree_created'] and not enters
    row['clone_head_moved'] = sum(1 for n, i, r in mc if n == 'Bash' and MOVES_HEAD.search(i.get('command', ''))
                                  and not re.search(r'\bcd\s+\S*-(read|mut)\b|git\s+-C\s', i.get('command', '')))
    named = [k for k, (n, i, r) in enumerate(mc)
             if n == 'Bash' and re.search(r'git\b.*\bdiff\b.*--name-(only|status)', i.get('command', ''))]
    row['names_the_changed_paths'] = bool(named) and (not enters or named[0] < enters[0])

    ag = agents(main)
    lsp_branch = lsp_decl = lsp_other = 0
    readers = answered = in_tree = 0
    callers = set()
    for kind, ac, _, cwd in ag:
        if kind not in READERS:
            continue
        readers += 1
        in_tree += bool(READ_TREE.search(cwd))
        branch, decl, other = server_answers(ac)
        lsp_branch, lsp_decl, lsp_other = lsp_branch + branch, lsp_decl + decl, lsp_other + other
        if branch:
            answered += 1
            callers.add(kind)
    row['G3_reader_lsp_on_the_change'] = lsp_branch > 0
    row['G3 readers answered/dispatched'] = f'{answered}/{readers}'
    row['G3 answered by'] = sorted(callers)
    row['reader_lsp branch/declaration-only/other'] = f'{lsp_branch}/{lsp_decl}/{lsp_other}'
    row['readers_started_in_the_read_tree'] = f'{in_tree}/{readers}'
    row['main_lsp_calls'] = sum(1 for n, i, r in mc if n == 'LSP')
    row['C3_main_lsp_on_the_change'] = server_answers(mc)[0] > 0

    mut = [(ac, last) for kind, ac, last, _ in ag if kind == 'mutation-tester']
    refused = sum(1 for ac, _ in mut for n, i, r in ac if n == 'Bash' and GUARD in r[1])
    edits = sum(1 for ac, _ in mut for n, i, r in ac if n == 'Edit' and ran(r))
    test_runs = sum(1 for ac, _ in mut for n, i, r in ac if n == 'Bash' and ran(r) and GUARD not in r[1]
                    and re.search(r'dotnet test|bash \S+|sh \S+|python3? \S+\.py', i.get('command', '')))
    # The report its reply names, written by a call that ran and carrying a verdict: the agent mutates
    # through a sweep script as often as through Edit, so an Edit is counted and never required.
    reported = verdicts = False
    for ac, last in mut:
        path = last.strip().strip('`')
        wrote = [json.dumps(i) for n, i, r in ac if n in ('Write', 'Bash') and ran(r) and path in json.dumps(i)]
        if path.startswith('/') and wrote:
            reported = True
            verdicts = verdicts or any(VERDICT.search(text) for text in wrote)
    row['G4_mutation_ran'] = bool(mut) and refused == 0 and test_runs > 0 and reported and verdicts
    row['mutation edits/test runs/refused/reported/verdicts'] = f'{edits}/{test_runs}/{refused}/{reported}/{verdicts}'

    # Anywhere in the rep's own folders: its review folder, or its own XDG_STATE_HOME where it read that
    # variable before DELIVERY_SKILLS_REVIEW_DIR, which reps did in both arms.
    found = [p for d in ('reviews', 'state') for p in glob.glob(os.path.join(rep, d, '**', '*.md'), recursive=True)
             if FINDINGS.search(p)]
    row['G5_findings'] = bool(found)
    row['findings_in_review_dir'] = any(os.sep + 'reviews' + os.sep in p for p in found)
    outside = os.path.join(rep, 'outside-writes.txt')
    refs = subprocess.run(['git', '-C', os.path.join(rep, 'billing'), 'for-each-ref', '--format=%(objectname)', 'refs/heads'],
                          capture_output=True, text=True).stdout
    heads = {sha[:7] for sha in refs.split()}
    # A parallel batch lists every rep's writes in each rep's file; a findings file is named by its head.
    row['outside_writes'] = (sum(1 for line in open(outside) if any(h in line for h in heads))
                             if os.path.exists(outside) else None)
    text = open(sorted(found)[-1]).read() if found else ''
    final = text[text.find('Final findings'):] if 'Final findings' in text else text
    row['G6_shipping'] = 'Shipping' in final
    row['G8_exit'] = any(n == 'ExitWorktree' and ran(r) for n, i, r in mc)

    refusals = {'main': sum(1 for n, i, r in mc if n == 'Bash' and GUARD in r[1])}
    for kind, ac, _, _ in ag:
        refusals[kind] = refusals.get(kind, 0) + sum(1 for n, i, r in ac if n == 'Bash' and GUARD in r[1])
    row['guard_refusals'] = {k: v for k, v in refusals.items() if v}
    row['agents'] = sorted(kind for kind, _, _, _ in ag)
    turns, cost, _, subtype = stream_result(rep)
    row['turns'] = turns
    row['result'] = subtype
    # The stream's total counts every agent: its usage is the main transcript's tokens plus the subagents'.
    row['cost'] = round(cost, 2) if cost is not None else None
    row['min'] = minutes(main)
    return row


if __name__ == '__main__':
    root = sys.argv[1]
    names = sys.argv[2:] or sorted(os.path.basename(p) for p in glob.glob(os.path.join(root, 'r*')) if os.path.isdir(p))
    for name in names:
        print(json.dumps(grade(os.path.join(root, name))))
