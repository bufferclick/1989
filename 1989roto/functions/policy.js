// Pure policy shared by callable handlers and tests. Never trust client owner, status or avatar.
export const CATEGORIES = ["Gameplay", "Visuals", "Utilities", "Other"];
export const HANDLE = /^[a-z][a-z0-9_]{2,23}$/;
export const canRegister = (name) => typeof name === 'string' && /^[a-z][a-z0-9_]{3,14}$/.test(name) && name !== 'buffer';
export const SLOT = /^[-_a-zA-Z0-9]{20}$/;
export function handleFromEmail(s) {
  const [name, domain, ...rest] = String(s || "").split("@");
  return !rest.length && domain === "users.1989.invalid" && HANDLE.test(name)
    ? name
    : null;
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
export function thumbnail(v) {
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
    throw Error("Use a public HTTPS thumbnail URL.");
  return u.href;
}
export function github(v) {
  const m =
    /^https:\/\/github\.com\/([a-z\d](?:[a-z\d-]{0,37}[a-z\d])?)\/?$/i.exec(
      text(v, 140),
    );
  if (!m)
    throw Error(
      "Use a GitHub profile URL, such as https://github.com/bufferclick",
    );
  return m[1];
}
export function fields(d) {
  if (!CATEGORIES.includes(d.category)) throw Error("Choose a category.");
  return {
    title: text(d.title, 72, 2),
    description: text(d.description, 900, 4),
    category: d.category,
    download: download(d.download),
    thumbnail: thumbnail(d.thumbnail),
    github: github(d.github),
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
