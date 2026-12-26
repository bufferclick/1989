"""Resolve the observations actually produced by a successful Actions run.

On --failed reruns GitHub gives successful, reused jobs new check IDs with NO
annotations; their original start/end times are retained. Failed attempts may
also retain their own screenshot archives. Never substitute a different run,
ignore an unexpected artifact, or use a failed job as the source of evidence.
"""


def outputs(get, route, run, names, writers):
    def require(value, message):
        if not value: raise ValueError(message)
    jobs = get(route+'/jobs')['jobs']; page = get(route+'/artifacts'); artifacts=page['artifacts']
    require(page.get('total_count',len(artifacts))==len(artifacts), 'Incomplete artifact history')
    require(len(jobs)==len(names) and {j['name'] for j in jobs}==names and all(j['conclusion']=='success' for j in jobs), 'Expected successful device jobs')
    observed = {j['name']:j for j in jobs}
    require({a['name'] for a in artifacts}==writers.keys(), 'Unexpected or missing device artifacts')
    if run.get('run_attempt',1)==1:
        require(len(artifacts)==len(writers), 'Ambiguous device artifact')
        return observed, {a['name']:a for a in artifacts}

    page = get(route+'/jobs?filter=all&per_page=100'); history = page['jobs']
    require(page['total_count']==len(history) and all(j['run_id']==run['id'] and j['head_sha']==run['head_sha'] for j in history), 'Incomplete or foreign attempt history')
    def span(j): return j['name'], j['started_at'], j['completed_at']
    for name,j in observed.items():
        copies = [h for h in history if span(h)==span(j) and h['conclusion']=='success' and h['run_attempt']<=run['run_attempt']]
        require(any(h['id']==j['id'] for h in copies), 'No matching successful execution')
        observed[name] = min(copies,key=lambda h:h['run_attempt'])
    active = {}
    for a in artifacts:
        name = a['name']; j = observed[writers[name]]; t = a['created_at']
        require(a['workflow_run']['id']==run['id'], 'Foreign attempt artifact')
        if j['started_at']<=t<=j['completed_at']:
            require(name not in active, 'Multiple artifacts from the selected job'); active[name]=a
        else:
            require(any(h['name']==j['name'] and h['run_attempt']<j['run_attempt'] and h.get('completed_at') and h['started_at']<=t<=h['completed_at'] for h in history), 'Artifact not accounted for by an earlier execution')
    require(active.keys()==writers.keys(), 'No artifact from the passing execution')
    return observed, active
