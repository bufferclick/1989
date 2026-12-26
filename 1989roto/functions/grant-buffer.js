// Operator CLI only. Excluded from the Functions deployment and the public site.
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { applicationDefault, deleteApp, initializeApp } from 'firebase-admin/app';
import { getAuth } from 'firebase-admin/auth';
import { BUFFER_GITHUB_ID, PROVIDER } from './policy.js';

const project = 'modsfor1989';
const usage = 'Use --check (read only) or --grant to grant @bufferclick the 1989 moderation role.';

class OperatorError extends Error {}
function requireOwner(user, expectedUid) {
  if (!user?.uid || (expectedUid && user.uid !== expectedUid) || user.disabled ||
      !user.providerData?.some(p => p.providerId === PROVIDER && p.uid === BUFFER_GITHUB_ID)) {
    throw new OperatorError('Expected an enabled Firebase user linked to the verified bufferclick GitHub ID.');
  }
}

// Resolve the Firebase UID from Auth's verified provider binding. No search by handle or email,
// no list of users and no user creation, account linking, RTDB writes or unbanning.
export async function bufferRole(auth, {grant = false, expectedUid} = {}) {
  const owner = await auth.getUserByProviderUid(PROVIDER, BUFFER_GITHUB_ID);
  requireOwner(owner, expectedUid);
  if (owner.customClaims?.bufferAdmin === true) return 'already granted';
  if (!grant) return 'not granted';

  await auth.setCustomUserClaims(owner.uid, {...owner.customClaims, bufferAdmin: true});
  const saved = await auth.getUser(owner.uid);
  requireOwner(saved, owner.uid);
  if (saved.customClaims?.bufferAdmin !== true) throw new OperatorError('Write not confirmed. Run --check before retrying.');
  return 'granted and verified';
}

async function main(args) {
  // Keep the previous explicit Firebase UID invocation working, but never use it to select a different user.
  const [arg = '--check'] = args;
  const legacyUid = !arg.startsWith('-') && /^[A-Za-z0-9_-]{1,128}$/.test(arg) ? arg : undefined;
  if (args.length > 1 || (!legacyUid && !['--grant', '--check'].includes(arg))) throw new OperatorError(usage);
  if (process.env.GOOGLE_CLOUD_PROJECT !== project || process.env.FIREBASE_AUTH_EMULATOR_HOST) {
    throw new OperatorError(`For the live grant set GOOGLE_CLOUD_PROJECT=${project} and do not use an Auth emulator.`);
  }
  const app = initializeApp({projectId: project, credential: applicationDefault()});
  try {
    const result = await bufferRole(getAuth(app), {grant: arg !== '--check', expectedUid: legacyUid});
    console.log(`@bufferclick · 1989 moderation role: ${result}.`);
    if (result !== 'not granted') console.log('Sign out of 1989, sign back in with GitHub and open https://1989.ro.to/admin/. A working creator profile and deployed moderation Functions are still required.');
  } finally { await deleteApp(app); }
}

if (process.argv[1] && pathToFileURL(resolve(process.argv[1])).href === import.meta.url) {
  main(process.argv.slice(2)).catch(err => {
    const help = {
      'auth/user-not-found': 'No Firebase user is linked to the verified bufferclick GitHub ID. Sign in to 1989 with that GitHub account first.',
      'auth/insufficient-permission': 'Authorize Cloud Shell with a Google account that can manage Firebase Authentication users in modsfor1989.',
      'app/invalid-credential': 'Application Default Credentials are unavailable. Authorize Cloud Shell as the Firebase project operator.'
    };
    // Do not echo raw credential/HTTP errors or the Firebase user record to the terminal.
    console.error(err instanceof OperatorError ? err.message : help[err?.code] ?? 'Could not confirm the role in Firebase Auth. Check project permissions and rerun --check.');
    process.exitCode = 1;
  });
}
