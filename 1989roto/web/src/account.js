import { initializeApp } from 'firebase/app';
import { getAuth, setPersistence, browserLocalPersistence, onIdTokenChanged, createUserWithEmailAndPassword, signInWithEmailAndPassword, signOut } from 'firebase/auth';
import { getFunctions, httpsCallable } from 'firebase/functions';
import { getDatabase, ref, get, set, serverTimestamp } from 'firebase/database';
import { validHandle, signupHandle } from './catalog.js';

let auth, functions, db, emit, flight, generation = 0;
export const call = async (name, data) => (await httpsCallable(functions, name)(data)).data;
// Wait for an actual saved profile. Rules permit one create, scoped to the
// password identity's UID and handle, with server time and no extra fields.
async function savedProfile(user, handle) {
  const node = ref(db, `profiles/${user.uid}`);
  // After signing out and back in on an existing page, Auth can notify its
  // listeners just before the RTDB socket finishes reauthenticating. Retry
  // that transient denial for this identity; never loosen rules or use a
  // cached/unverified profile. A persistent denial remains an error.
  const read = async () => {
    for (const delay of [0, 120, 360, 900]) {
      if (delay) await new Promise(resolve => setTimeout(resolve, delay));
      if (auth.currentUser?.uid !== user.uid) throw Error('Sign-in changed.');
      try { return (await get(node)).val(); } catch (error) {
        if (delay === 900 || !/permission[_ -]?denied/i.test(String(error?.code || error?.message))) throw error;
      }
    }
  };
  let profile = await read();
  if (!profile) {
    try {
      if (signupHandle(handle)) await set(node, {username: handle, joinedAt: serverTimestamp()});
      else await call('syncProfile', {}); // repair an existing pre-policy account, not a signup
    } catch (error) {
      // Two tabs may race the create. Never overwrite another record or approve an unsaved profile.
      profile = await read(); if (!profile) throw error;
    }
    profile ??= await read();
  }
  if (profile?.username !== handle || !Number.isSafeInteger(profile.joinedAt) || profile.joinedAt <= 0)
    throw Error('The account service could not confirm your saved profile.');
  return profile;
}
function settle(user) {
  if (flight && flight.user === user) return flight.work;
  const key = ++generation;
  const work = (async () => {
    if (!user) return null;
    const handle = user.email?.split('@')[0];
    if (!validHandle(handle) || user.email !== handle + '@users.1989.invalid') throw Error('Unsupported account.');
    const token = await user.getIdTokenResult();
    const profile = await savedProfile(user, handle);
    return {uid: user.uid, handle, joinedAt: profile.joinedAt, admin: handle === 'buffer' && token.claims.bufferAdmin === true && token.signInProvider === 'password'};
  })().then(result => { if (generation === key && auth.currentUser === user) emit(result); return result; });
  flight = {user, work};
  work.then(() => { if (flight?.work === work) flight = null; }, () => { if (flight?.work === work) flight = null; });
  return work;
}
export async function connect(config, changed, onError) {
  const app = initializeApp(config); auth = getAuth(app); db = getDatabase(app);
  functions = getFunctions(app, config.region); emit = changed;
  await setPersistence(auth, browserLocalPersistence);
  onIdTokenChanged(auth, user => { settle(user).catch(async () => {
    if (auth.currentUser !== user) return;
    onError('Could not load your saved profile. Sign in to try again.');
    if (user) await signOut(auth).catch(() => {});
  }); }, () => onError('The account service is unavailable.'));
}
export async function enter(name, password, create) {
  const handle = create ? name.toLowerCase() : name.trim().toLowerCase().replace(/^@/, '');
  if (create && !signupHandle(handle)) throw Error('Use 4–15 letters, digits or underscores, starting with a letter.');
  if (!validHandle(handle)) throw Error('Enter your username.');
  if (create && handle === 'buffer') throw Error('That username is reserved.');
  if (create && password.length < 10) throw Error('Use at least 10 characters for your password.');
  const result = await (create ? createUserWithEmailAndPassword : signInWithEmailAndPassword)(auth, handle + '@users.1989.invalid', password);
  try { await settle(result.user); } catch (e) {
    if (auth.currentUser?.uid === result.user.uid) await signOut(auth);
    if (create) throw Error('Your sign-in was created, but the site could not confirm a saved profile. Try signing in again instead of registering twice.');
    throw e;
  }
}
export const leave = () => signOut(auth);
export const mine = async () => (await get(ref(db, `submissions/${auth.currentUser.uid}`))).val() ?? {};
export const queue = async () => (await get(ref(db, 'submissions'))).val() ?? {};
