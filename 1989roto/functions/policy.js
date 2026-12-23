// Pure policy shared by callable handlers and tests. Never trust client owner, status or avatar.
export const CATEGORIES = ["Gameplay", "Visuals", "Utilities", "Other"];
export const SLOT = /^[-_a-zA-Z0-9]{20}$/;
export const PROVIDER = 'github.com';
export const BUFFER_GITHUB_ID = '266074872'; // public owner of bufferclick/1989roto
export const validGithubId = id => typeof id === 'string' && /^\d{1,40}$/.test(id);
export const validLogin = s => typeof s === 'string' && /^[a-z\d](?:[a-z\d_-]{0,37}[a-z\d])?$/i.test(s);

// Require both the provider used for this session and the still-linked immutable ID.
export function githubPrincipal(token, user) {
  const id = user?.providerData?.find(p => p.providerId === PROVIDER)?.uid;
  if (!validGithubId(id) || user.disabled || token?.firebase?.sign_in_provider !== PROVIDER ||
      token.firebase.identities?.[PROVIDER]?.[0] !== id) return null;
  return {githubId:id, admin:id === BUFFER_GITHUB_ID && user.customClaims?.bufferAdmin === true && token.bufferAdmin === true,
    login:token.rotoGithubId === id && validLogin(token.rotoGithubLogin) ? token.rotoGithubLogin : null};
}
export function eventIdentity(e) {
  if (e.additionalUserInfo?.providerId !== PROVIDER || !e.data || e.data.disabled) return null;
  const raw = e.additionalUserInfo.profile;
  const linked = e.data.providerData?.find(p => p.providerId === PROVIDER)?.uid;
  const rawId = raw?.id == null ? null : String(raw.id);
  const id = linked ?? rawId;
  if (!validGithubId(id) || (rawId !== null && rawId !== id)) return null;
  const login = e.additionalUserInfo.username ?? raw?.login;
  return {githubId:id, login:validLogin(login) ? login : null};
}
export const matchesProfile = (p, githubId) => p?.githubId === githubId && validGithubId(githubId) &&
  Number.isSafeInteger(p.joinedAt) && p.joinedAt > 0 && p.joinedAt <= 8.64e15;
export function profileValue(old, githubId, login, now) {
  // In particular, do not claim or replace an old password user's profile.
  if (!validGithubId(githubId) || (old != null && !matchesProfile(old, githubId))) return undefined;
  const username = validLogin(login) ? login : old?.username;
  return {githubId, joinedAt:old?.joinedAt ?? now, ...(validLogin(username) ? {username} : {})};
}
// No OAuth credentials required, forwarded or retained. Only a server-verified numeric ID is resolved.
export async function resolveLogin(a, request = fetch) {
  if (!validGithubId(a.githubId)) throw Error('Invalid GitHub identity.');
  if (validLogin(a.login)) return a.login;
  const r = await request(`https://api.github.com/user/${a.githubId}`, {redirect:'error',signal:AbortSignal.timeout(4000),
    headers:{Accept:'application/vnd.github+json','User-Agent':'1989-creator-profiles'}});
  if (r.ok) { const user = await r.json(); if (String(user.id) === a.githubId && validLogin(user.login)) return user.login; }
  throw Error('GitHub profile temporarily unavailable.');
}
export function text(v, max, min = 1) {
  if (
    typeof v !== "string" ||
    v.trim().length < min ||
    v.trim().length > max ||
    /[\u0000-\u0008\u000b-\u001f\u007f]/.test(v)
  )
    throw Error(`Use ${min}–${max} characters.`);
  return v.trim();
}
export function download(v) {
  const s = text(v, 2048);
  let u;
  try {
    u = new URL(s);
  } catch {}
  if (
    !s.startsWith("https://karnlinks.pages.dev/") ||
    !u ||
    u.origin !== "https://karnlinks.pages.dev" ||
    u.username ||
    u.password ||
    /[\s\\]/.test(s)
  )
    throw Error("Download links must start with https://karnlinks.pages.dev/");
  return u.href;
}
export function modIcon(v) {
  const u = new URL(text(v, 2048));
  if (
    u.protocol !== "https:" ||
    u.username ||
    u.password ||
    u.port ||
    !u.hostname.includes(".") ||
    u.hostname.endsWith(".local") ||
    /^[\d.]+$/.test(u.hostname)
  )
    throw Error("Use a public HTTPS mod icon URL.");
  return u.href;
}
export function fields(d, verifiedLogin) {
  if (!validLogin(verifiedLogin)) throw Error('Missing verified GitHub login.');
  if (!CATEGORIES.includes(d.category)) throw Error("Choose a category.");
  if (typeof d.usesAI !== 'boolean') throw Error('Answer the generative AI question.');
  const icon = modIcon(d.icon ?? d.thumbnail);
  return {
    title: text(d.title, 72, 2),
    description: text(d.description,900,4), usesAI:d.usesAI, icon,
    category: d.category,
    download: download(d.download),
    thumbnail: icon,
    github: verifiedLogin,
  };
}
export function draft(old, editing, revision, actor, data, now) {
  if (
    editing &&
    (!old || old.ownerUid !== actor.uid || old.revision !== revision)
  )
    return undefined;
  if (!editing && old) return undefined;
  return {
    ownerUid: actor.uid,
    creator: actor.name,
    revision: (old?.revision || 0) + 1,
    status: "pending",
    draft: data,
    updatedAt: now,
    ...(old?.live ? { live: old.live } : {}),
  };
}
export function review(old, revision, accept, reason, now) {
  if (!old || old.status !== "pending" || old.revision !== revision)
    return undefined;
  const result = {
    ...old,
    status: accept ? "approved" : "rejected",
    reason: accept ? "" : reason,
    reviewedAt: now,
  };
  if (accept)
    result.live = {
      ...old.draft,
      ownerUid: old.ownerUid,
      creator: old.creator,
      publishedAt: now,
      revision: old.revision,
    };
  return result;
}
