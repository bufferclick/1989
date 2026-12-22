// Operator-only script. Use Application Default Credentials on a trusted machine. Never ship them to the web.
import { initializeApp, applicationDefault } from "firebase-admin/app";
import { getAuth } from "firebase-admin/auth";
import { BUFFER_GITHUB_ID, PROVIDER } from "./policy.js";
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
if (u.disabled || !u.providerData.some(p => p.providerId === PROVIDER && p.uid === BUFFER_GITHUB_ID))
  throw Error("Expected a Firebase user linked to the verified bufferclick GitHub ID.");
await a.setCustomUserClaims(uid, { ...u.customClaims, bufferAdmin: true });
console.log("Buffer role set. Sign out and sign in again.");
