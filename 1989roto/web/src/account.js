import { initializeApp } from 'firebase/app';
import { getAuth, setPersistence, browserLocalPersistence, onIdTokenChanged, GithubAuthProvider,
  signInWithPopup, getAdditionalUserInfo, signOut } from 'firebase/auth';
import { getFunctions, httpsCallable } from 'firebase/functions';
import { getDatabase, ref, get, set, serverTimestamp } from 'firebase/database';
import { validGitHub } from './catalog.js';

const providerId = GithubAuthProvider.PROVIDER_ID;
const ownerId = '266074872'; // public numeric ID of bufferclick, NOT a username-based role
let auth, functions, db, emit, flight, hint, generation = 0;
export const call = async (name, data) => (await httpsCallable(functions, name)(data)).data;

async function savedProfile(user, githubId) {
  const node = ref(db, `profiles/${user.uid}`);
  const read = async () => {
    // A socket reused just after a sign-in can briefly have its previous Auth state.
    for (const delay of [0, 150, 500]) {
      if (delay) await new Promise(resolve => setTimeout(resolve, delay));
      if (auth.currentUser !== user) throw Error('Sign-in changed.');
      try { return (await get(node)).val(); } catch (e) {
        if (delay === 500 || !/permission[_ -]?denied/i.test(e?.code || e?.message)) throw e;
      }
    }
  };
  let profile = await read();
  if (!profile) {
    if (auth.currentUser !== user) throw Error('Sign-in changed.');
    try { await set(node, {githubId, joinedAt:serverTimestamp()}); }
    catch (e) { profile = await read(); if (!profile) throw e; } // another tab may have completed first
    profile ??= await read();
  }
  if (profile?.githubId !== githubId || !Number.isSafeInteger(profile.joinedAt) || profile.joinedAt <= 0)
    throw Error('No matching GitHub creator profile.');
  return profile;
}
async function publicLogin(githubId) {
  // Display only. Private reads, submissions, bans and staff access never trust this response.
  try {
    const r = await fetch(`https://api.github.com/user/${githubId}`, {credentials:'omit', redirect:'error',
      referrerPolicy:'no-referrer', signal:AbortSignal.timeout(3500)});
    if (r.ok) { const u = await r.json(); if (String(u.id) === githubId && validGitHub(u.login)) return u.login; }
  } catch { /* Offline/rate-limited: the verified numeric identity still works. */ }
  return null;
}
async function session(user) {
  if (!user) { hint = null; return null; }
  const token = await user.getIdTokenResult();
  const githubId = user.providerData.find(p => p.providerId === providerId)?.uid;
  if (token.signInProvider !== providerId || typeof githubId !== 'string' || !/^\d{1,40}$/.test(githubId) ||
      token.claims.firebase?.identities?.[providerId]?.[0] !== githubId) throw Error('Sign in with GitHub to continue.');
  let profile = null, timer;
  try {
    profile = await Promise.race([savedProfile(user, githubId), new Promise((_, reject) => {
      timer = setTimeout(() => reject(Error('Profile sync timed out.')), 8000);
    })]);
  } catch { /* Auth succeeded; do not pretend the creator profile or permissions are ready. */ }
  finally { clearTimeout(timer); }
  const popupName = () => hint?.uid === user.uid && hint.githubId === githubId ? hint.login : null;
  const verifiedLogin = token.claims.rotoGithubId === githubId && validGitHub(token.claims.rotoGithubLogin)
    ? token.claims.rotoGithubLogin : null;
  const lookup = popupName() || verifiedLogin ? null : await publicLogin(githubId);
  const handle = popupName() || verifiedLogin || lookup || (validGitHub(profile?.username) ? profile.username : null);
  return {uid:user.uid, githubId, handle, label:handle ? '@'+handle : 'GitHub #'+githubId,
    ready:!!profile, joinedAt:profile?.joinedAt, admin:!!profile && githubId === ownerId && token.claims.bufferAdmin === true};
}
function settle(user) {
  if (flight && flight.user === user) return flight.work;
  const key = ++generation;
  const work = session(user).then(value => {
    if (key !== generation || auth.currentUser !== user) throw Error('Sign-in changed.');
    emit(value); return value;
  });
  flight = {user,work};
  const clear = () => { if (flight?.work === work) flight = null; };
  work.then(clear,clear); return work;
}
export async function connect(config, changed, onError) {
  const app = initializeApp(config); auth = getAuth(app); db = getDatabase(app);
  functions = getFunctions(app, config.region); emit = changed;
  await setPersistence(auth, browserLocalPersistence);
  onIdTokenChanged(auth, user => { settle(user).catch(async () => {
    if (auth.currentUser !== user) return;
    onError('Could not verify a GitHub session. Sign in with GitHub to try again.');
    if (user) await signOut(auth).catch(() => {});
  }); }, () => onError('The account service is unavailable.'));
}
export async function enter() {
  // Open from the user gesture. No extra scopes, manual linking, token extraction or storage.
  const result = await signInWithPopup(auth, new GithubAuthProvider());
  const info = getAdditionalUserInfo(result), p = result.user.providerData.find(p => p.providerId === providerId);
  if (p && info?.providerId === providerId && validGitHub(info.username)) hint = {uid:result.user.uid, githubId:p.uid, login:info.username};
  return settle(result.user);
}
export const refresh = () => settle(auth.currentUser);
export const leave = () => signOut(auth);
export const mine = async () => (await get(ref(db, `submissions/${auth.currentUser.uid}`))).val() ?? {};
export const queue = async () => (await get(ref(db, 'submissions'))).val() ?? {};
