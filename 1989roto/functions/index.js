import {changeRegistrationBlock} from './registration.js';
import { initializeApp, getApp } from "firebase-admin/app";
import { getAuth } from "firebase-admin/auth";
import { getDatabase } from "firebase-admin/database";
import { onCall, HttpsError } from "firebase-functions/v2/https";
import {
  beforeUserCreated,
  beforeUserSignedIn,
  HttpsError as BlockingError,
} from "firebase-functions/v2/identity";
import { onValueWritten } from "firebase-functions/v2/database";
import { createHmac } from "node:crypto";
import { isIP } from "node:net";
import {
  PROVIDER, BUFFER_GITHUB_ID, githubPrincipal, eventIdentity, resolveLogin, profileValue, matchesProfile,
  fields,
  text,
  SLOT,
  draft,
  review,
} from "./policy.js";

const region = "europe-west1",
  instance = "modsfor1989-default-rtdb";
// Use the CLI-provided demo namespace with emulators, the intended regional instance in production.
initializeApp(process.env.FIREBASE_DATABASE_EMULATOR_HOST ? undefined : {
  databaseURL: `https://${instance}.${region}.firebasedatabase.app`,
});
const db = getDatabase(), auth = getAuth();
// Bind the existing Secret Manager name only on the two hooks that use it. A global
// defineSecret() parameter makes the CLI prompt for it even on a review-only deploy.
const networkKeyName = 'ROTO_NETWORK_KEY';
const call = (fn) => onCall({ region, maxInstances: 5 }, fn);
const fail = (code, msg) => {
  throw new HttpsError(code, msg);
};
const valid = (fn) => {
  try {
    return fn();
  } catch (e) {
    fail("invalid-argument", e.message);
  }
};
function id(v) {
  if (!SLOT.test(v || "") || typeof v !== "string")
    fail("invalid-argument", "Unknown submission.");
  return v;
}
function uid(v) {
  if (typeof v !== "string" || !/^[-_A-Za-z0-9]{1,128}$/.test(v))
    fail("invalid-argument", "Unknown creator.");
  return v;
}
async function signedGitHub(req, admin = false) {
  if (!req.auth) fail("unauthenticated", "Sign in first.");
  const u = uid(req.auth.uid);
  const user = await auth.getUser(u);
  const a = githubPrincipal(req.auth.token, user);
  if (!a || (admin && !a.admin) || (await db.ref(`bans/${u}`).get()).exists())
    fail('permission-denied', 'This account cannot perform that action.');
  return {uid:u, ...a};
}
async function actor(req, admin = false) {
  const a = await signedGitHub(req, admin);
  const previous = (await db.ref(`profiles/${a.uid}`).get()).val();
  if (!matchesProfile(previous, a.githubId))
    fail('failed-precondition', 'A matching saved creator profile is required.');
  return a;
}
// Fixed windows, bounded key per UID and operation. Protects mutations, not guest browsing.
async function quota(u, op, limit, ms = 3600000) {
  const ref = db.ref(`private/limits/${u}/${op}`),
    now = Date.now();
  const r = await ref.transaction((old) => {
    if (!old || old.until <= now) return { n: 1, until: now + ms };
    return old.n < limit ? { n: old.n + 1, until: old.until } : undefined;
  });
  if (!r.committed)
    fail("resource-exhausted", "Rate limit reached. Try again later.");
}
async function writeProfile(u, id, name, {createOnly = false} = {}) {
  const profile = db.ref(`profiles/${u}`);
  // Older versions could have drafts without a profile. Never attach them to a new GitHub identity implicitly.
  if (!(await profile.get()).exists() && (await db.ref(`submissions/${u}`).limitToFirst(1).get()).exists()) return null;
  const result = await profile.transaction(old => createOnly && old !== null ? undefined : profileValue(old,id,name,Date.now()));
  const saved = result.snapshot.val();
  return result.committed || (createOnly && matchesProfile(saved,id)) ? saved : null;
}
async function verifiedProfile(a) {
  let login;
  try { login = await resolveLogin(a); } catch { fail('unavailable','GitHub could not confirm your creator name. Try again later.'); }
  const saved = await writeProfile(a.uid,a.githubId,login);
  if (!saved) fail('failed-precondition','The saved account does not match this GitHub identity.');
  return saved;
}
export const syncProfile = call(async req => {
  // Bootstrap cannot require the very profile it is meant to create. Only here (not
  // submissions/moderation) is a missing record OK. Never accept a UID, name or role from req.data.
  const a = await signedGitHub(req);
  await quota(a.uid,'sync',10);
  const saved = await writeProfile(a.uid,a.githubId,a.login,{createOnly:true});
  if (!saved) fail('failed-precondition','This account needs operator review.');
  return {githubId:saved.githubId, joinedAt:saved.joinedAt};
});
async function submitRevision(req) {
  const a = await actor(req);
  if ((await db.ref(`submissionRestrictions/${a.uid}`).get()).exists()) fail('permission-denied','Mod submissions are restricted.');
  const d = req.data || {};
  const editing = d.id != null;
  const key = editing ? id(d.id) : db.ref(`submissions/${a.uid}`).push().key;
  await quota(a.uid, editing ? "edit" : "new", editing ? 50 : 8);
  const {username} = await verifiedProfile(a);
  const data = valid(() => fields(d,username));
  const ref = db.ref(`submissions/${a.uid}/${key}`);
  await ref.get();
  const r = await ref.transaction((old) =>
    editing && !old
      ? null
      : draft(old, editing, d.revision, {...a,name:username}, data, Date.now()),
  );
  if (!r.committed || !r.snapshot.exists())
    fail("aborted", "The draft changed. Reload your desk.");
  return { id: key };
}
// The old server silently discarded unknown fields, notably explicit false. A versioned
// callable lets a newer client fail visibly rather than submit a lossy revision.
export const submitOverlayV2 = call(async req => {
  // A Pages release must not offer an editable form before this callable exists. This
  // branch performs normal identity checks but cannot consume quota or create a draft.
  if (req.data?.operation === 'describe') {
    if (Object.keys(req.data).length !== 1) fail('invalid-argument','Expected a service check only.');
    await actor(req);
    return {revisionSchema:2};
  }
  return submitRevision(req);
});
export const submitOverlay = call(submitRevision);
export const reviewOverlay = call(async (req) => {
  await actor(req, true);
  const d = req.data || {},
    u = uid(d.ownerUid),
    key = id(d.id);
  if (!["accept", "reject"].includes(d.decision))
    fail("invalid-argument", "Choose accept or reject.");
  if (d.decision === "accept" && ((await db.ref(`bans/${u}`).get()).exists() || (await db.ref(`submissionRestrictions/${u}`).get()).exists()))
    fail("failed-precondition", "This creator is banned.");
  const reason =
    d.decision === "reject" ? valid(() => text(d.reason, 240)) : "";
  const ref = db.ref(`submissions/${u}/${key}`);
  if ((await ref.child('githubId').get()).exists()) fail('failed-precondition','Review this revision on /moderation/.');
  await ref.get();
  const r = await ref.transaction((old) =>
    !old
      ? null
      : old.githubId ? undefined : review(old, d.revision, d.decision === "accept", reason, Date.now()),
  );
  if (!r.committed || !r.snapshot.exists())
    fail("aborted", "This revision is no longer pending.");
  return { status: r.snapshot.val().status };
});
// A committed, reviewed revision is the only source of public cards. Retries and
// out-of-order events cannot publish older revisions or unreviewed edits.
export const publishRevision = onValueWritten(
  { region, instance, ref: "/submissions/{uid}/{id}/live", retry: true },
  async (e) => {
    const live = e.data.after.val();
    if (!live || live.ownerUid !== e.params.uid) return;
    await db
      .ref(`catalog/${e.params.id}`)
      .transaction((old) =>
        !old || (old.ownerUid === live.ownerUid && old.revision < live.revision)
          ? live
          : undefined,
      );
  },
);
export const announce = call(async (req) => {
  const a = await actor(req, true);
  const title = valid(() => text(req.data?.title, 72)),
    body = valid(() => text(req.data?.body, 1600));
  await quota(a.uid, "announce", 20);
  await db
    .ref("announcements")
    .push({
      title,
      body,
      createdAt: Date.now(),
      creator: "buffer",
      github: "bufferclick",
    });
  return { ok: true };
});
export const banCreator = call(async (req) => {
  const a = await actor(req, true),
    d = req.data || {},
    u = uid(d.ownerUid);
  if (
    u === a.uid ||
    !(await db.ref(`submissions/${u}/${id(d.id)}`).get()).exists()
  )
    fail(
      "failed-precondition",
      "Select an existing submission by another account.",
    );
  const user = await auth.getUser(u);
  if (user.customClaims?.bufferAdmin === true)
    fail("failed-precondition", "Cannot ban an administrator.");
  const now = Date.now(),
    updates = { [`bans/${u}`]: { by: a.uid, at: now } };
  if (d.network === true) {
    const last = (await db.ref(`private/lastNetwork/${u}`).get()).val();
    if (!last || last.at < now - 30 * 86400000 || !/^\w{64}$/.test(last.key))
      fail(
        "failed-precondition",
        "No recent server-confirmed network. Use account-only ban.",
      );
    updates[`private/networkBans/${last.key}`] = { ownerUid: u, at: now };
  }
  await db.ref().update(updates);
  await auth.updateUser(u, { disabled: true });
  await auth.revokeRefreshTokens(u);
  return { ok: true };
});
// The Identity Platform event supplies the address, never a request-body or forwarded-header value.
async function checkNetwork(e) {
  const address = e.ipAddress;
  if (!isIP(address || ""))
    throw new BlockingError("unavailable", "Network check unavailable.");
  const canonical =
    isIP(address) === 6 ? new URL(`http://[${address}]/`).hostname : address;
  const networkKey = process.env[networkKeyName];
  if (!networkKey) throw new BlockingError('unavailable', 'Network check unavailable.');
  const key = createHmac("sha256", networkKey)
    .update(canonical)
    .digest("hex");
  if ((await db.ref(`private/networkBans/${key}`).get()).exists())
    throw new BlockingError(
      "permission-denied",
      "Account access is unavailable.",
    );
  return key;
}
const blocking = { region, secrets: [networkKeyName] };
export const checkRegistration = beforeUserCreated({...blocking, labels:{roto_registration:'signup-v2'}}, async (e) => {
  if (e.additionalUserInfo?.providerId !== PROVIDER)
    throw new BlockingError('permission-denied', 'Use GitHub to create an account.');
  const key = await checkNetwork(e);
  if ((await db.ref('private/registrationBlocks').orderByChild('key').equalTo(key).limitToFirst(1).get()).exists())
    throw new BlockingError('permission-denied','New account registration is unavailable on this network.');
});
export const checkLogin = beforeUserSignedIn(blocking, async e => {
  const a = eventIdentity(e), u = e.data;
  if (!a || (await db.ref(`bans/${u.uid}`).get()).exists())
    throw new BlockingError('permission-denied', 'Account access is unavailable.');
  const key = await checkNetwork(e);
  if (!await writeProfile(u.uid,a.githubId,a.login))
    throw new BlockingError('permission-denied', 'Account migration requires operator review.');
  await db.ref(`private/lastNetwork/${u.uid}`).set({key,at:Date.now()});
  // Verified IdP metadata only. Neither a username nor this display claim grants a role.
  if (a.login) return {sessionClaims:{rotoGithubId:a.githubId,rotoGithubLogin:a.login}};
});

// Auth-only records and platform-observed networks are not available to RTDB clients.
// These two optional operations require the verified owner, even if the client knows a UID.
async function ownerActor(req) {
  const a = await actor(req);
  if (a.githubId !== BUFFER_GITHUB_ID) fail('permission-denied','Owner access required.');
  return a;
}
export const listSiteAccounts = call(async req => {
  await ownerActor(req);
  const page = req.data?.pageToken;
  if (page != null && (typeof page !== 'string' || !page.length || page.length > 4096)) fail('invalid-argument','Invalid account page.');
  const {users,pageToken}=await auth.listUsers(100,page);
  return {users:users.map(u=>({uid:u.uid,githubId:u.providerData.find(p=>p.providerId===PROVIDER)?.uid ?? null,
    joinedAt:Date.parse(u.metadata.creationTime)})),next:pageToken ?? null};
});
// Refuse to announce a working signup block based only on a successful RTDB write.
// Check the registered beforeCreate URI and our versioned, ACTIVE function in the control plane.
async function registrationHookActive() {
  if(process.env.FIREBASE_AUTH_EMULATOR_HOST) return false;
  const project='modsfor1989', name=`projects/${project}/locations/${region}/functions/checkRegistration`;
  try {
    const {access_token}=await getApp().options.credential.getAccessToken();
    const query=async url=>{const r=await fetch(url,{headers:{Authorization:'Bearer '+access_token},redirect:'error',signal:AbortSignal.timeout(4500)});
      if(!r.ok)throw Error();return r.json();};
    const [config,fn]=await Promise.all([
      query(`https://identitytoolkit.googleapis.com/admin/v2/projects/${project}/config?fields=blockingFunctions.triggers`),
      query(`https://cloudfunctions.googleapis.com/v2/${name}?fields=name,state,labels,serviceConfig.uri`)]);
    const uri=config.blockingFunctions?.triggers?.beforeCreate?.functionUri;
    return typeof uri==='string' && fn.name===name && fn.state==='ACTIVE' && fn.labels?.roto_registration==='signup-v2' &&
      [fn.serviceConfig?.uri,`https://${region}-${project}.cloudfunctions.net/checkRegistration`].includes(uri);
  } catch {return false;}
}
export const registrationBlock = call(async req => {
  const a=await ownerActor(req), target=uid(req.data?.uid), action=req.data?.action;
  const person=await auth.getUser(target);
  if (target===a.uid || person.providerData.some(p=>p.providerId===PROVIDER && p.uid===BUFFER_GITHUB_ID)) fail('failed-precondition','Cannot block the owner.');
  return changeRegistrationBlock(db,{target,action,by:a.uid,observedAt:req.data.observedAt},registrationHookActive);
});
