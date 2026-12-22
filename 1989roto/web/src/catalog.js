// The database is external input, even for the public, moderated collection.
export const categories = ["Gameplay", "Visuals", "Utilities", "Other"];
export const validHandle = (v) =>
  typeof v === "string" && /^[a-z][a-z0-9_]{2,23}$/.test(v);
// Older accounts/listings used 3–24. Only new registrations use the new policy.
export const signupHandle = (v) => typeof v === "string" && /^[a-z][a-z0-9_]{3,14}$/.test(v);
export const validGitHub = (v) =>
  typeof v === "string" && /^[a-z\d](?:[a-z\d-]{0,37}[a-z\d])?$/i.test(v);
export function allowedDownload(s) {
  try {
    const u = new URL(s);
    return (
      typeof s === "string" &&
      s.startsWith("https://karnlinks.pages.dev/") &&
      s.length <= 2048 &&
      !/[\s\\]/.test(s) &&
      u.origin === "https://karnlinks.pages.dev" &&
      !u.username &&
      !u.password
    );
  } catch {
    return false;
  }
}
export function imageURL(s) {
  try {
    const u = new URL(s);
    return u.protocol === "https:" &&
      !u.username &&
      !u.password &&
      !u.port &&
      u.hostname.includes(".") &&
      !u.hostname.endsWith(".local") &&
      !/^[\d.]+$/.test(u.hostname)
      ? u.href
      : "";
  } catch {
    return "";
  }
}
const okString = (v, max) =>
  typeof v === "string" && v.trim().length > 0 && v.length <= max;
export function catalogRows(collection) {
  return Object.entries(collection ?? {})
    .filter(
      ([id, v]) =>
        /^[-\w]{20}$/.test(id) &&
        v &&
        okString(v.title, 72) &&
        okString(v.description, 900) &&
        validHandle(v.creator) &&
        categories.includes(v.category) &&
        validGitHub(v.github) &&
        allowedDownload(v.download) &&
        Number.isFinite(v.publishedAt),
    )
    .map(([id, v]) => ({ ...v, id }));
}
export function filterRows(
  rows,
  { query = "", category = "All", sort = "recent" } = {},
) {
  const q = query.trim().toLowerCase();
  return rows
    .filter(
      (v) =>
        (category === "All" || v.category === category) &&
        [v.title, v.creator, v.description, v.category].some((s) =>
          s.toLowerCase().includes(q),
        ),
    )
    .sort(
      sort === "title"
        ? (a, b) => a.title.localeCompare(b.title)
        : (a, b) => b.publishedAt - a.publishedAt,
    );
}
export async function readPublic(area) {
  if (!["catalog", "announcements"].includes(area))
    throw Error("Unknown public collection.");
  const r = await fetch(
    `https://modsfor1989-default-rtdb.europe-west1.firebasedatabase.app/${area}.json`,
    {
      credentials: "omit",
      cache: "no-store",
      signal: AbortSignal.timeout(6500),
    },
  );
  if (!r.ok) throw Error("Could not read archive.");
  return r.json();
}
