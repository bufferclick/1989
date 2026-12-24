// Data shape shared by the Firebase Web SDK and the database-emulator checks.
import {allowedDownload, categories, imageURL, validGitHub} from './catalog.js';
import {slotId} from './routes.js';

export const githubId = value => typeof value === 'string' && /^\d{1,40}$/.test(value);
export const firebaseUid = value => typeof value === 'string' && /^[-_A-Za-z0-9]{1,128}$/.test(value);
const lookup = new Map(), names=new Map();
export const knownLogin=id=>names.get(id);
export async function loginFor(id) {
  if (!githubId(id)) return null;
  if (!lookup.has(id)) lookup.set(id, (async () => {
    try {
      const r = await fetch(`https://api.github.com/user/${id}`, {credentials:'omit',redirect:'error',
        referrerPolicy:'no-referrer',signal:AbortSignal.timeout(4500)});
      if (r.ok) { const person = await r.json(); if (String(person.id) === id && validGitHub(person.login)) return person.login; }
    } catch { /* Public display can be unavailable without losing the bound identity. */ }
    return null;
  })());
  const name = await lookup.get(id);
  if (!name) lookup.delete(id);else {names.set(id,name);if(names.size>256){const old=names.keys().next().value;names.delete(old);lookup.delete(old);}}
  return name;
}

function draftFields({title, description, category, icon, download, usesAI}) {
  title = title?.trim(); description = description?.trim();
  if (!title || title.length < 2 || title.length > 72 || !description || description.length < 4 || description.length > 900)
    throw Error('Use 2–72 characters for the title and 4–900 for the description.');
  if (!allowedDownload(download) || !imageURL(icon) || icon.length > 2048) throw Error('Check the download and icon URLs.');
  if (!categories.includes(category) || typeof usesAI !== 'boolean') throw Error('Choose a category and answer Yes or No.');
  return {title,description,category,icon:imageURL(icon),download,usesAI};
}
export function writeRevision(uid, authorId, id, previous, fields, budget, now, timestamp) {
  if (!firebaseUid(uid) || !githubId(authorId) || !slotId.test(id) || !Number.isSafeInteger(previous) || previous < 0) throw Error('Invalid revision.');
  const draft = draftFields(fields), revision = previous + 1;
  const slots = Array.from({length:previous ? 50 : 8}, (_,i)=>(previous ? 'e' : 'n') + i);
  const limitSlot = slots.find(k=>!budget[k] || budget[k].at <= now - 3600000);
  if (!limitSlot) throw Error('Hourly submission limit reached. Try again later.');
  const updates = {[`submissionBudget/${uid}/${limitSlot}`]:{id,revision,at:timestamp}};
  for (const [k,v] of Object.entries({ownerUid:uid,githubId:authorId,draft,status:'pending',revision,updatedAt:timestamp,limitSlot}))
    updates[`submissions/${uid}/${id}/${k}`] = v;
  return updates;
}
export function reviewRevision(row, accept, reason, id, login, timestamp) {
  const {ownerUid, revision} = row;
  if (!firebaseUid(ownerUid) || !slotId.test(row.id) || !Number.isSafeInteger(revision) || revision < 1) throw Error('Invalid review.');
  const updates = {}, status = accept ? 'approved' : 'rejected';
  reason = accept ? '' : reason.trim();
  if (!accept && (!reason || reason.length > 240)) throw Error('Give the creator a short reason.');
  for (const [k,v] of Object.entries({status,reviewRevision:revision,reviewedAt:timestamp,reason})) updates[`submissions/${ownerUid}/${row.id}/${k}`] = v;
  if (accept) {
    if (!githubId(id) || !validGitHub(login)) throw Error('Cannot confirm the creator’s GitHub profile. Retry before approving.');
    if (typeof row.draft.usesAI !== 'boolean' || !row.draft.icon) throw Error('Ask the creator for a revision with a mod icon and a Yes or No disclosure.');
    // Only these reviewed fields go public. Never spread private row data into catalog.
    const {title,description,category,icon,download,usesAI}=row.draft;
    updates[`catalog/${row.id}`]={title,description,category,icon,download,usesAI,ownerUid,githubId:id,github:login,creator:login,revision,publishedAt:timestamp};
  }
  return updates;
}
export function likeRows(value) {
  return Object.entries(value ?? {}).filter(([id,at])=>githubId(id) && Number.isSafeInteger(at) && at>0)
    .sort(([a,t],[b,u])=>t-u || a.localeCompare(b)).map(([id])=>id);
}
