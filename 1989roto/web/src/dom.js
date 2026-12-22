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
export const avatar = (h) =>
  el("img", {
    class: "avatar",
    alt: "",
    loading: "lazy",
    referrerpolicy: "no-referrer",
    src: `https://github.com/${h}.png?size=48`,
    onerror: (e) => {
      e.target.hidden = true;
    },
  });
export const credit = (h, github) =>
  el("span", { class: "credit" }, avatar(github), "@" + h);
export function field(name, label, props = {}, value = "") {
  const { kind = "input", options, ...attrs } = props;
  const input = el(kind, { name, required: "", ...attrs });
  if (options)
    input.append(...options.map((x) => el("option", { value: x }, x)));
  input.value = value;
  return el("label", { class: "field" }, el("span", {}, label), input);
}
// Changing type preserves the password and native password-manager semantics.
export function passwordField(create) {
  const label = field('password', 'Password', {id:'account-password', type:'password', minlength:create?10:1,
    maxlength:256, autocomplete:create?'new-password':'current-password', spellcheck:'false', autocapitalize:'none'});
  const input = label.querySelector('input');
  const toggle = btn('Show password', () => {
    const visible = input.type === 'password'; input.type = visible ? 'text' : 'password';
    toggle.textContent = visible ? 'Hide password' : 'Show password';
    toggle.setAttribute('aria-pressed', String(visible));
  }, 'text-action reveal');
  toggle.setAttribute('aria-controls', input.id); toggle.setAttribute('aria-pressed','false');
  return el('div', {class:'secret-field'}, label, toggle);
}
export function pageHead(title) {
  return el("header", { class: "bar" }, el("h2", {}, title));
}
export const dataOf = (form) => Object.fromEntries(new FormData(form));
export function issue(e) {
  const messages = {
    "auth/wrong-password": "Incorrect username or password.",
    "auth/user-not-found": "Incorrect username or password.",
    "auth/invalid-login-credentials": "Incorrect username or password.",
    "auth/operation-not-allowed": "Password sign-in is not enabled on this site yet.",
    "auth/invalid-credential": "Incorrect username or password.",
    "auth/user-disabled": "Account access is unavailable.",
    "auth/email-already-in-use": "That username is unavailable.",
    "auth/weak-password": "Choose a stronger password.",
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
