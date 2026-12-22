"""Decide whether a *separate owner commit* approved the preview. No token or network.
An old approval left in the file, a normal source push, or a workflow rerun is never an approval.
"""
import os
from pathlib import Path
import re
import subprocess
import sys

REPO = 'bufferclick/1989'
BRANCH = 'refs/heads/arena/8537d727-captest'
FILE = '.github/website-pr.txt'
MODE_CHANGE = b'M\0' + FILE.encode() + b'\0'
CODE = re.compile(r'OPEN WEBSITE PR [0-9a-f]{64}')
OID = re.compile(r'[0-9a-f]{40}')


def git(*args):
    return subprocess.check_output(['git', *args], timeout=15)


def approved(env, preview, read=git):
    if not (env.get('GITHUB_REPOSITORY') == REPO and env.get('GITHUB_REF') == BRANCH
            and env.get('GITHUB_EVENT_NAME') == 'push' and env.get('GITHUB_ACTOR_ID') == '266074872'
            and env.get('GITHUB_RUN_ATTEMPT') == '1'):
        return None
    before, head = env.get('BEFORE', ''), env.get('GITHUB_SHA', '')
    if not OID.fullmatch(before) or not OID.fullmatch(head):
        return None
    if read('rev-list', '-1', '--parents', 'HEAD').split() != [head.encode(), before.encode()]:
        return None
    if read('diff-tree', '--no-commit-id', '--no-renames', '--name-status', '-r', '-z', before, head) != MODE_CHANGE:
        return None
    blob = 'HEAD:' + FILE
    if not read('ls-tree', 'HEAD', '--', FILE).startswith(b'100644 blob ') or int(read('cat-file', '-s', blob)) > 100:
        raise ValueError('Expected a one-line, regular approval file.')
    # Read exactly the file in the reviewed commit, not a working-tree path or shell command.
    request = read('cat-file', 'blob', blob).removesuffix(b'\n').removesuffix(b'\r')
    if request == b'PREVIEW':
        return None
    codes = [line for line in preview.splitlines() if CODE.fullmatch(line)]
    if len(codes) != 1 or request != codes[0].encode():
        raise ValueError('Approval does not match this plan. Copy the new preview code; no write was attempted.')
    return codes[0]


if __name__ == '__main__':
    try:
        code = approved(os.environ, Path(sys.argv[1]).read_text())
    except ValueError as e:
        sys.exit(str(e))
    if code:
        with open(os.environ['GITHUB_OUTPUT'], 'a') as out:
            out.write(f'approved=true\ncode={code}\n')
        print('Owner approved this exact plan in a separate commit. The publisher must still recheck the live base.')
    else:
        print('Preview only; no owner approval for this push.')
