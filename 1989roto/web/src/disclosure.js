export const aiLabel = 'Made with Generative Ai';

// Never infer No for a historical listing or an omitted field. Older listings called the
// icon 'thumbnail'; keep reading their approved artwork without changing its ownership.
export function unpack(row) {
  return { ...row, icon: row.icon ?? row.thumbnail,
    usesAI: typeof row.usesAI === 'boolean' ? row.usesAI : null };
}

export function submission({ disclosure, title, description, category, icon, download }) {
  if (!['Yes', 'No'].includes(disclosure)) throw Error('Choose Yes or No for generative AI.');
  return { title, description, category, icon, download, usesAI: disclosure === 'Yes' };
}

// The preflight sends no mod fields. In particular, an SDK 'internal' error may be a
// browser/network/CORS failure; it isn't proof of a missing server or a bad account.
export function serviceProblem(code) {
  switch (code) {
    case 'functions/not-found': return 'The review endpoint was not found. The site owner needs to deploy submitOverlayV2 in europe-west1.';
    case 'schema': return 'The review service answered but does not support this form’s icon and AI disclosure. The owner needs to update it.';
    case 'functions/unauthenticated': return 'The review service could not verify this session. Open Account and sign in with GitHub again.';
    case 'functions/permission-denied': return 'The service refused access. Check Account and ask the site owner to verify your access; nothing was submitted.';
    case 'functions/failed-precondition': return 'The service could not confirm your saved creator profile. Open Account to check it.';
    case 'functions/deadline-exceeded': case 'functions/unavailable': return 'The review service did not respond in time. Check your connection, then try again.';
    default: return 'The browser could not confirm the review service. The site owner can check whether the Firebase endpoint is deployed and reachable from this site.';
  }
}
