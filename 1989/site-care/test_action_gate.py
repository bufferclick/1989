import copy
import unittest
from action_gate import approved, decision, BRANCH, FILE, MODE_CHANGE, GATE_STEP, PR_STEP, REPO, WORKFLOW, OWNER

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

class Retry(unittest.TestCase):
    def setUp(self):
        # A newer source commit includes the same ticket. Its original pusher may NOT be the owner.
        self.env = dict(ENV, GITHUB_RUN_ATTEMPT='2', GITHUB_RUN_ID='1600', GITHUB_ACTOR_ID='77')
        self.ticket_sha = '3'*40
        base = {'event':'push','head_branch':BRANCH.removeprefix('refs/heads/'),'head_repository':{'full_name':REPO},
                'path':'.github/workflows/'+WORKFLOW}
        self.original = dict(base, id=1500, head_sha=self.ticket_sha, actor={'id':OWNER})
        self.rerun = dict(base, id=1600, run_attempt=2, head_sha=HEAD, triggering_actor={'id':OWNER})
        self.steps = [{'name':GATE_STEP,'conclusion':'success'},{'name':PR_STEP,'conclusion':'failure'}]
        self.change = MODE_CHANGE; self.parents = self.ticket_sha+' '+BASE; self.raw = CODE

    def read(self, cmd, *args):
        if cmd == 'log': return self.ticket_sha.encode()
        return tree(request=self.raw, parents=self.parents, diff=self.change)(cmd,*args)

    def get(self, path):
        if path.startswith('workflows/'+WORKFLOW+'/runs?') and ('head_sha='+self.ticket_sha) in path:
            return {'workflow_runs':[self.original]}
        if path=='runs/1500/attempts/1/jobs?per_page=100':
            return {'jobs':[{'name':'review','conclusion':'failure','steps':self.steps}]}
        if path=='runs/1600/attempts/2': return self.rerun
        self.fail('unexpected API call: '+path)

    def decide(self):
        return decision(self.env, CODE, self.read, self.get)

    def test_retry_requires_actual_owner_click_on_later_attempt(self):
        self.assertEqual(self.decide()[0], CODE)
        self.rerun['triggering_actor']['id'] = 99
        self.assertIsNone(self.decide()[0])
        self.env['GITHUB_RUN_ATTEMPT'] = '1'
        code,msg = self.decide()
        self.assertIsNone(code); self.assertIn('Retry available',msg)

    def test_original_author_and_authorization_step_verified(self):
        for step in self.steps:
            with self.subTest(step=step['name']):
                old = step['conclusion']; step['conclusion'] = 'skipped'
                self.assertIsNone(self.decide()[0]); step['conclusion']=old
        self.original['actor']['id'] = 99
        self.assertIsNone(self.decide()[0])

    def test_reject_wrong_source_or_attempt(self):
        for run in (self.original,self.rerun):
            for key,value in {'path':'.github/workflows/other.yml','event':'pull_request','head_branch':'main',
                              'head_sha':'4'*40,'head_repository':{'full_name':'other/1989'}}.items():
                old = copy.deepcopy(run[key]); run[key]=value
                self.assertIsNone(self.decide()[0]); run[key]=old
        self.rerun['run_attempt']=1
        self.assertIsNone(self.decide()[0])

    def test_ticket_still_has_to_match(self):
        for raw in ('PREVIEW',CODE[:-1]+'b'):
            self.raw=raw
            self.assertIsNone(decision(self.env,CODE,self.read,lambda *_: self.fail('unexpected API call'))[0])
        self.raw=CODE; self.change=MODE_CHANGE+b'M\0app.js\0'
        self.assertIsNone(self.decide()[0])

if __name__=='__main__': unittest.main()
