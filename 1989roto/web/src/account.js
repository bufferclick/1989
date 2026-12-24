import { initializeApp } from 'firebase/app';
import { getAuth, setPersistence, browserLocalPersistence, onIdTokenChanged, GithubAuthProvider,
  signInWithPopup, getAdditionalUserInfo, signOut } from 'firebase/auth';
import { getFunctions, httpsCallable } from 'firebase/functions';
import { getDatabase, ref, get, runTransaction, serverTimestamp } from 'firebase/database';
import { validGitHub } from './catalog.js';
import { confirmProfile, observeProfile, permissionDenied } from './creator-profile.js';

const providerId = GithubAuthProvider.PROVIDER_ID;
const ownerId = '266074872'; // public numeric ID of bufferclick, NOT a username-based role
let auth, functions, db, emit, flight, hint, generation = 0;
export const call = async (name, data, options) => (await httpsCallable(functions, name, options)(data)).data;

function savedProfile(user, githubId, current) {
  const node = ref(db, `profiles/${user.uid}`);
  const checkSession = () => { if (!current()) throw Error('Sign-in changed.'); };
  return confirmProfile(githubId, {
    checkSession,
    read: async () => {
      // A socket reused just after a sign-in can briefly have its previous Auth state.
      for (const delay of [0, 150, 500]) {
        if (delay) await new Promise(resolve => setTimeout(resolve, delay));
        checkSession();
        try { return (await get(node)).val(); }
        catch (e) { if (delay === 500 || !permissionDenied(e)) throw e; }
      }
    },
    create: () => runTransaction(node, old => old === null && current() ? {githubId, joinedAt:serverTimestamp()} : undefined,
      {applyLocally:false}), // Never overwrite a record that appeared after our read.
    bootstrap: () => httpsCallable(functions, 'syncProfile', {timeout:10000})({})
  });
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
async function session(user, current, forceToken) {
  if (!user) { if (current()) { hint = null; emit(null); } return null; }
  const token = await user.getIdTokenResult(forceToken);
  if (!current()) return null;
  const githubId = user.providerData.find(p => p.providerId === providerId)?.uid;
  if (token.signInProvider !== providerId || typeof githubId !== 'string' || !/^\d{1,40}$/.test(githubId) ||
      token.claims.firebase?.identities?.[providerId]?.[0] !== githubId)
    throw Object.assign(Error('Sign in with GitHub to continue.'), {code:'profile/not-github'});

  const popupName = () => hint?.uid === user.uid && hint.githubId === githubId ? hint.login : null;
  const verifiedLogin = token.claims.rotoGithubId === githubId && validGitHub(token.claims.rotoGithubLogin)
    ? token.claims.rotoGithubLogin : null;
  let lookup = null, outcome = {status:'checking'}, published;
  function publish() {
    if (!current()) return;
    const {profile, status} = outcome;
    const handle = popupName() || verifiedLogin || lookup || (validGitHub(profile?.username) ? profile.username : null);
    published = {uid:user.uid, githubId, handle, label:handle ? '@'+handle : 'GitHub #'+githubId,
      profileStatus:status, ready:status === 'ready', joinedAt:profile?.joinedAt,
      admin:status === 'ready' && githubId === ownerId && token.claims.bufferAdmin === true};
    emit(published);
  }
  publish(); // Keep sign-out available even while the private database is slow or offline.
  if (!popupName() && !verifiedLogin) void publicLogin(githubId).then(name => { if (name) { lookup = name; publish(); } });
  await observeProfile(savedProfile(user, githubId, current), result => { outcome = result; publish(); });
  return current() ? published : null;
}
function settle(user, forceToken = false) {
  if (flight?.user === user && (!forceToken || flight.forceToken)) return flight.work;
  const key = ++generation;
  const current = () => key === generation && auth.currentUser === user;
  const work = session(user, current, forceToken).catch(e => { if (current()) throw e; return null; });
  flight = {user, work, forceToken};
  const clear = () => { if (flight?.work === work) flight = null; };
  work.then(clear,clear); return work;
}
export async function connect(config, changed, onError) {
  const app = initializeApp(config); auth = getAuth(app); db = getDatabase(app);
  functions = getFunctions(app, config.region); emit = changed;
  await setPersistence(auth, browserLocalPersistence);
  onIdTokenChanged(auth, user => { settle(user).catch(async e => {
    if (auth.currentUser !== user) return;
    onError('Could not verify a GitHub session. Reconnect and try again.');
    if (user && e?.code === 'profile/not-github') await signOut(auth).catch(() => {});
  }); }, () => onError('The account service is unavailable.'));
}
export async function enter() {
  // Open from the user gesture. No extra scopes, manual linking, token extraction or storage.
  const result = await signInWithPopup(auth, new GithubAuthProvider());
  const info = getAdditionalUserInfo(result), p = result.user.providerData.find(p => p.providerId === providerId);
  if (p && info?.providerId === providerId && validGitHub(info.username)) hint = {uid:result.user.uid, githubId:p.uid, login:info.username};
  return settle(result.user);
}
export const refresh = () => settle(auth.currentUser, true);
export const leave = () => signOut(auth);
export const mine = async () => (await get(ref(db, `submissions/${auth.currentUser.uid}`))).val() ?? {};
export const queue = async () => (await get(ref(db, 'submissions'))).val() ?? {};
