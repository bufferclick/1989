"""Authorize a new, one-file owner ticket, or an owner retry of that same failed plan.
Reads public Git/Actions metadata only. No publishing credential in this step.
"""
import json
import os
from pathlib import Path
import re
import subprocess
import sys

REPO = 'bufferclick/1989'
BRANCH = 'refs/heads/arena/8537d727-captest'
OWNER = 266074872
WORKFLOW = '1989-website-review.yml'
FILE = '.github/website-pr.txt'
MODE_CHANGE = b'M\0' + FILE.encode() + b'\0'
CODE = re.compile(r'OPEN WEBSITE PR [0-9a-f]{64}')
OID = re.compile(r'[0-9a-f]{40}')
NUMBER = re.compile(r'[1-9][0-9]{0,19}')
GATE_STEP = 'Check for an explicit, fresh owner approval (no PAT)'
PR_STEP = 'Open or reuse a review PR in bufferclick/1989roto'


def git(*args):
    return subprocess.check_output(['git', *args], timeout=15)


def api(path):
    return json.loads(subprocess.check_output(['gh', 'api', '--hostname', 'github.com',
                                               f'repos/{REPO}/actions/{path}'], timeout=25))


def source_push(env):
    return (env.get('GITHUB_REPOSITORY') == REPO and env.get('GITHUB_REF') == BRANCH
            and env.get('GITHUB_EVENT_NAME') == 'push' and OID.fullmatch(env.get('GITHUB_SHA', '')))


def ticket(ref, preview, read, strict=False):
    blob = ref + ':' + FILE
    if not read('ls-tree', ref, '--', FILE).startswith(b'100644 blob ') or int(read('cat-file', '-s', blob)) > 100:
        if strict:
            raise ValueError('Expected a one-line, regular approval file.')
        return None
    request = read('cat-file', 'blob', blob).removesuffix(b'\n').removesuffix(b'\r')
    codes = [line for line in preview.splitlines() if CODE.fullmatch(line)]
    if len(codes) == 1 and request == codes[0].encode():
        return codes[0]
    if strict and request != b'PREVIEW':
        raise ValueError('Approval does not match this plan. Review the fresh preview; nothing was written.')
    return None


def file_only_change(parent, head, read):
    return read('diff-tree', '--no-commit-id', '--no-renames', '--name-status', '-r', '-z', parent, head) == MODE_CHANGE


def approved(env, preview, read=git):
    if not (source_push(env) and env.get('GITHUB_ACTOR_ID') == str(OWNER) and env.get('GITHUB_RUN_ATTEMPT') == '1'):
        return None
    before, head = env.get('BEFORE', ''), env['GITHUB_SHA']
    if not OID.fullmatch(before) or read('rev-list', '-1', '--parents', 'HEAD').split() != [head.encode(), before.encode()]:
        return None
    if file_only_change(before, head, read):
        return ticket('HEAD', preview, read, strict=True)
    return None


def same_workflow(run, sha):
    return (run.get('head_repository', {}).get('full_name') == REPO and run.get('head_sha') == sha
            and run.get('path') == '.github/workflows/' + WORKFLOW and run.get('event') == 'push'
            and run.get('head_branch') == BRANCH.removeprefix('refs/heads/'))


def already_approved(env, preview, read=git, get=api):
    """Find an actual failed first-attempt publish for the last ticket commit. Git authorship alone is not proof."""
    if not source_push(env):
        return None
    code = ticket('HEAD', preview, read)
    if not code:
        return None  # Changed target/content, no diff, reset to PREVIEW, etc.
    commit = read('log', '-1', '--format=%H', 'HEAD', '--', FILE).decode().strip()
    if not OID.fullmatch(commit):
        return None
    pair = read('rev-list', '-1', '--parents', commit).decode().split()
    if (len(pair) != 2 or pair[0] != commit or not OID.fullmatch(pair[1]) or not file_only_change(pair[1], commit, read)
            or ticket(commit, preview, read) != code):
        return None
    runs = get(f'workflows/{WORKFLOW}/runs?event=push&head_sha={commit}&per_page=10')['workflow_runs']
    for run in runs:
        rid = run.get('id')
        if not (isinstance(rid, int) and rid > 0 and same_workflow(run, commit) and run.get('actor', {}).get('id') == OWNER):
            continue
        jobs = get(f'runs/{rid}/attempts/1/jobs?per_page=100')['jobs']
        for job in jobs:
            if job.get('name') == 'review' and job.get('conclusion') == 'failure':
                steps = {s['name']:s.get('conclusion') for s in job['steps']}
                if steps.get(GATE_STEP) == 'success' and steps.get(PR_STEP) == 'failure':
                    return code
    return None


def owner_rerun(env, get=api):
    rid, attempt = env.get('GITHUB_RUN_ID',''), env.get('GITHUB_RUN_ATTEMPT','')
    if not (source_push(env) and NUMBER.fullmatch(rid) and NUMBER.fullmatch(attempt) and int(attempt) > 1):
        return False
    # GITHUB_ACTOR_ID belongs to the original push. Check who actually clicked re-run on THIS attempt.
    run = get(f'runs/{rid}/attempts/{attempt}')
    return (run.get('id') == int(rid) and run.get('run_attempt') == int(attempt) and same_workflow(run, env['GITHUB_SHA'])
            and run.get('triggering_actor', {}).get('id') == OWNER)


def decision(env, preview, read=git, get=api):
    direct = approved(env, preview, read)
    if direct:
        return direct, 'New owner approval matched this plan.'
    if already := already_approved(env, preview, read, get):
        if owner_rerun(env, get):
            return already, 'Owner requested a retry of the exact previously approved plan.'
        return None, ('**Retry available:** this plan already has your approval. After correcting the `NTENROTO_PAT` repository Actions secret in bufferclick/1989, **@bufferclick can click Re-run all jobs on this run**. No file edit is needed.')
    return None, 'Preview only. New or changed plans need separate owner approval.'


if __name__ == '__main__':
    try:
        code, message = decision(os.environ, Path(sys.argv[1]).read_text())
    except ValueError as e:
        sys.exit(str(e))
    if code:
        with open(os.environ['GITHUB_OUTPUT'], 'a') as out:
            out.write(f'approved=true\ncode={code}\n')
    print(message)
    if not code and message.startswith('**Retry available:**'):
        print('::notice title=Previously approved plan::Owner retry available on this run. No file edit needed; no PAT used for this preview.')
    with open(os.environ['GITHUB_STEP_SUMMARY'], 'a') as summary:
        summary.write('\n'+message+'\n')
