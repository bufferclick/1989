// A GitHub session is not proof of a saved profile. Only return a matching record
// read through the signed-in user's database rules, never an optimistic write or callable result.
export const permissionDenied = e => /permission[_ -]?denied/i.test(`${e?.code ?? ''} ${e?.message ?? ''}`);
const failure = reason => Object.assign(new Error('Creator profile unavailable.'), {profileReason:reason});

export async function confirmProfile(githubId, {read, create, bootstrap, checkSession}) {
  const lookup = async () => {
    checkSession();
    try { return await read(); }
    catch (e) { if (permissionDenied(e)) throw failure('read-denied'); throw e; }
  };
  let record = await lookup();
  if (record === null) {
    checkSession();
    try { await create(); }
    catch (e) {
      if (!permissionDenied(e)) throw e;
      // A concurrent tab may already have created it. Never try another write on a denied read.
      record = await lookup();
      if (record === null) {
        checkSession();
        // On an installation with server-managed creation, ask the authenticated callable
        // to provision ONLY this caller. It may be absent on an Auth + RTDB only installation.
        try { await bootstrap(); }
        catch (cause) { throw failure(cause?.code === 'functions/failed-precondition' ? 'conflict' : 'create-denied'); }
      }
    }
    if (record === null) record = await lookup();
  }
  checkSession();
  if (record === null) throw failure('unconfirmed');
  if (record?.githubId !== githubId || !Number.isSafeInteger(record.joinedAt) || record.joinedAt <= 0 || record.joinedAt > 8.64e15)
    throw failure('conflict');
  return record;
}

function reason(e) {
  if (e?.profileReason) return e.profileReason;
  if (/offline|network|disconnect|unavailable|timed? ?out/i.test(`${e?.code ?? ''} ${e?.message ?? ''}`)) return 'offline';
  return 'unconfirmed';
}

// The deadline is for the UI, not for the underlying operation. A late confirmation
// must still unlock this session without another click. The caller ignores stale sessions.
export async function observeProfile(work, report, slowMs = 8000) {
  const settled = work.then(profile => ({status:'ready', profile}), e => ({status:reason(e)}));
  let timer;
  const first = await Promise.race([settled, new Promise(resolve => {
    timer = setTimeout(() => resolve({status:'slow'}), slowMs);
  })]);
  clearTimeout(timer);
  report(first);
  if (first.status === 'slow') void settled.then(report);
}
