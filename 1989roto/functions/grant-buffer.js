// Operator-only script. Use Application Default Credentials on a trusted machine. Never ship them to the web.
import { initializeApp, applicationDefault } from "firebase-admin/app";
import { getAuth } from "firebase-admin/auth";
const [uid] = process.argv.slice(2);
if (!uid || process.env.GOOGLE_CLOUD_PROJECT !== "modsfor1989")
  throw Error(
    "Set GOOGLE_CLOUD_PROJECT=modsfor1989 and pass the trusted Buffer identity UID.",
  );
initializeApp({
  credential: applicationDefault(),
  projectId: process.env.GOOGLE_CLOUD_PROJECT,
});
const a = getAuth(),
  u = await a.getUser(uid);
if (u.email !== "buffer@users.1989.invalid" || u.disabled)
  throw Error("Expected the enabled, operator-provisioned buffer account.");
await a.setCustomUserClaims(uid, { ...u.customClaims, bufferAdmin: true });
console.log("Buffer role set. Sign out and sign in again.");
