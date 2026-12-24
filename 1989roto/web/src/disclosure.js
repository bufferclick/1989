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
    case 'functions/unauthenticated': return 'Your session expired. Open Account and sign in again.';
    case 'functions/permission-denied': return 'This account doesn’t have access to submit mods.';
    case 'functions/failed-precondition': return 'Open Account to check your creator profile.';
    case 'functions/deadline-exceeded': case 'functions/unavailable': return 'Couldn’t reach submissions. Check your connection and try again.';
    default: return 'Mod submissions are temporarily unavailable.';
  }
}
