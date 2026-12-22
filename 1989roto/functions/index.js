import { initializeApp } from "firebase-admin/app";
import { getAuth } from "firebase-admin/auth";
import { getDatabase } from "firebase-admin/database";
import { onCall, HttpsError } from "firebase-functions/v2/https";
import {
  beforeUserCreated,
  beforeUserSignedIn,
  HttpsError as BlockingError,
} from "firebase-functions/v2/identity";
import { onValueWritten } from "firebase-functions/v2/database";
import { defineSecret } from "firebase-functions/params";
import { createHmac } from "node:crypto";
import { isIP } from "node:net";
import {
  handleFromEmail,
  canRegister,
  fields,
  text,
  SLOT,
  draft,
  review,
} from "./policy.js";

const region = "europe-west1",
  instance = "modsfor1989-default-rtdb";
initializeApp({
  databaseURL: `https://${instance}.${region}.firebasedatabase.app`,
});
const db = getDatabase(),
  auth = getAuth(),
  secret = defineSecret("ROTO_NETWORK_KEY");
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
async function actor(req, admin = false) {
  if (!req.auth) fail("unauthenticated", "Sign in first.");
  const u = uid(req.auth.uid);
  const user = await auth.getUser(u);
  const h = handleFromEmail(user.email);
  const isAdmin =
    h === "buffer" &&
    user.customClaims?.bufferAdmin === true &&
    req.auth.token.bufferAdmin === true;
  if (
    !h ||
    user.disabled ||
    req.auth.token.firebase?.sign_in_provider !== "password" ||
    (h === "buffer" && !isAdmin) ||
    (await db.ref(`bans/${u}`).get()).exists() ||
    (admin && !isAdmin)
  )
    fail("permission-denied", "This account cannot perform that action.");
  return { uid: u, name: h };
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
export const syncProfile = call(async (req) => {
  const a = await actor(req);
  await db
    .ref(`profiles/${a.uid}`)
    .transaction((old) => old || { username: a.name, joinedAt: Date.now() });
  return { username: a.name };
});
export const submitOverlay = call(async (req) => {
  const a = await actor(req);
  const d = req.data || {};
  const data = valid(() => fields(d));
  const editing = d.id != null;
  const key = editing ? id(d.id) : db.ref(`submissions/${a.uid}`).push().key;
  await quota(a.uid, editing ? "edit" : "new", editing ? 50 : 8);
  const ref = db.ref(`submissions/${a.uid}/${key}`);
  await ref.get();
  const r = await ref.transaction((old) =>
    editing && !old
      ? null
      : draft(old, editing, d.revision, a, data, Date.now()),
  );
  if (!r.committed || !r.snapshot.exists())
    fail("aborted", "The draft changed. Reload your desk.");
  return { id: key };
});
export const reviewOverlay = call(async (req) => {
  await actor(req, true);
  const d = req.data || {},
    u = uid(d.ownerUid),
    key = id(d.id);
  if (!["accept", "reject"].includes(d.decision))
    fail("invalid-argument", "Choose accept or reject.");
  if ((await db.ref(`bans/${u}`).get()).exists() && d.decision === "accept")
    fail("failed-precondition", "This creator is banned.");
  const reason =
    d.decision === "reject" ? valid(() => text(d.reason, 240)) : "";
  const ref = db.ref(`submissions/${u}/${key}`);
  await ref.get();
  const r = await ref.transaction((old) =>
    !old
      ? null
      : review(old, d.revision, d.decision === "accept", reason, Date.now()),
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
  const key = createHmac("sha256", secret.value())
    .update(canonical)
    .digest("hex");
  if ((await db.ref(`private/networkBans/${key}`).get()).exists())
    throw new BlockingError(
      "permission-denied",
      "Account access is unavailable.",
    );
  return key;
}
const blocking = { region, secrets: [secret] };
export const checkRegistration = beforeUserCreated(blocking, async (e) => {
  const h = handleFromEmail(e.data?.email);
  if (!canRegister(h))
    throw new BlockingError("permission-denied", "Unavailable username.");
  await checkNetwork(e);
});
export const checkLogin = beforeUserSignedIn(blocking, async (e) => {
  const u = e.data;
  const h = handleFromEmail(u?.email);
  if (
    !u ||
    !h ||
    (h === "buffer" && u.customClaims?.bufferAdmin !== true) ||
    (await db.ref(`bans/${u.uid}`).get()).exists()
  )
    throw new BlockingError(
      "permission-denied",
      "Account access is unavailable.",
    );
  const key = await checkNetwork(e);
  await db.ref(`private/lastNetwork/${u.uid}`).set({ key, at: Date.now() });
});
