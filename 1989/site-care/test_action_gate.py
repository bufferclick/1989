import unittest
from action_gate import approved, BRANCH, FILE, MODE_CHANGE

BASE, HEAD = '1'*40, '2'*40
CODE = 'OPEN WEBSITE PR ' + 'a'*64
ENV = dict(GITHUB_REPOSITORY='bufferclick/1989', GITHUB_REF=BRANCH, GITHUB_ACTOR_ID='266074872',
           GITHUB_EVENT_NAME='push', GITHUB_RUN_ATTEMPT='1', BEFORE=BASE, GITHUB_SHA=HEAD)

def tree(request=CODE, diff=MODE_CHANGE, parents=HEAD+' '+BASE, mode=b'100644'):
    raw = request.encode() + b'\n'
    def read(cmd, *args):
        if cmd=='rev-list': return parents.encode()
        if cmd=='diff-tree': return diff
        if cmd=='ls-tree': return mode+b' blob '+b'a'*40+b'\t'+FILE.encode()
        if cmd=='cat-file': return str(len(raw)).encode() if args[0]=='-s' else raw
        raise AssertionError(cmd)
    return read

class Approval(unittest.TestCase):
    def test_exact(self):
        self.assertEqual(approved(ENV, 'Preview only\n'+CODE+'\n', tree()), CODE)
        self.assertIsNone(approved(ENV, CODE, tree(request='PREVIEW')))
    def test_only_owner_new_single_file_commit(self):
        for key, other in [('GITHUB_REPOSITORY','other/1989'),('GITHUB_REF','refs/heads/main'),('GITHUB_ACTOR_ID','12'),
                           ('GITHUB_EVENT_NAME','pull_request'),('GITHUB_RUN_ATTEMPT','2'),('BEFORE','')]:
            self.assertIsNone(approved(dict(ENV, **{key:other}), CODE, lambda *_: self.fail('unexpected read')))
        for f in [tree(diff=b'M\0app.js\0'), tree(diff=MODE_CHANGE+b'M\0file\0'), tree(parents=HEAD+' '+BASE+' '+BASE)]:
            self.assertIsNone(approved(ENV, CODE, f))
    def test_refuse_stale_or_unexpected_input(self):
        for preview, f in [('',tree()),(CODE,tree(request=CODE[:-1]+'b')),(CODE,tree(request=CODE+'\nother')),
                           (CODE,tree(mode=b'120000')),(CODE,tree(request='x'*101))]:
            with self.assertRaises(ValueError): approved(ENV, preview, f)

if __name__=='__main__': unittest.main()
