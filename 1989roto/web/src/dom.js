export const $ = (s) => document.querySelector(s);
export function el(tag, props = {}, ...children) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else if (k === "class") e.className = v;
    else if (v != null) e.setAttribute(k, String(v));
  }
  e.append(...children.filter((x) => x !== null && x !== undefined));
  return e;
}
export const btn = (label, fn, cls = "small-btn") =>
  el("button", { type: "button", class: cls, onclick: fn }, label);
export const ext = (label, href, cls = "under") =>
  el(
    "a",
    { href, class: cls, target: "_blank", rel: "noopener noreferrer" },
    label,
  );
export const avatar = github => {
  const badge=el('span',{class:'pfp','aria-hidden':'true'},github.slice(0,1).toUpperCase());
  badge.append(el('img',{class:'avatar',alt:'',loading:'lazy',referrerpolicy:'no-referrer',src:`https://github.com/${github}.png?size=48`,onerror:e=>e.target.remove()}));return badge;
};
export const credit = (label, github) => el('span',{class:'credit'},avatar(github),'@'+label);
export function field(name, label, props = {}, value = "") {
  const { kind = "input", options, ...attrs } = props;
  const input = el(kind, { name, required: "", ...attrs });
  if (options)
    input.append(...options.map((x) => el("option", { value: x }, x)));
  input.value = value;
  return el("label", { class: "field" }, el("span", {}, label), input);
}
export function pageHead(title) {
  return el("header", { class: "bar" }, el("h2", {}, title));
}
export const dataOf = (form) => Object.fromEntries(new FormData(form));
export function issue(e) {
  const messages = {
    "auth/popup-closed-by-user": "GitHub sign-in was cancelled. You can try again.",
    "auth/cancelled-popup-request": "A GitHub sign-in is already open. Please try again.",
    "auth/popup-blocked": "Allow pop-ups from this site, then choose Continue with GitHub again.",
    "auth/unauthorized-domain": "This domain is not authorized for GitHub sign-in. Contact the site owner.",
    "auth/operation-not-allowed": "GitHub sign-in is not enabled for this Firebase project.",
    "auth/account-exists-with-different-credential": "An account already uses a different sign-in method. Contact the site owner; the accounts have not been linked.",
    "auth/web-storage-unsupported": "Allow site storage to keep your GitHub session on this device.",
    "auth/invalid-credential": "GitHub sign-in could not be verified. Try again or contact the site owner.",
    "auth/user-disabled": "Account access is unavailable.",
    "auth/network-request-failed": "Network unavailable. Try again.",
    "auth/too-many-requests": "Too many requests. Try again later.",
    "auth/admin-restricted-operation": "Account access is unavailable.",
    "auth/internal-error": "Sign-in service unavailable or access denied.",
    PERMISSION_DENIED: "Access denied. Check your account or sign in again.",
  };
  return (
    messages[e?.code] ??
    (e?.code?.startsWith("auth/")
      ? "Account access failed. Check your details or contact the operator."
      : (e?.message ?? "Request failed."))
  );
}
export function formFlow(form, run) {
  const err = el("p", { class: "error", role: "alert" });
  // Never fall back to a GET navigation with credentials if script execution stops.
  form.method = 'post'; form.append(err);
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (form.dataset.busy) return;
    form.dataset.busy = "yes";
    const button = form.querySelector("button[type=submit]");
    button.disabled = true;
    err.textContent = "";
    try {
      await run(dataOf(form));
    } catch (e) {
      err.textContent = issue(e);
    } finally {
      button.disabled = false;
      delete form.dataset.busy;
    }
  });
  return form;
}
