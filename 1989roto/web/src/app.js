import {
  categories,
  allowedDownload,
  imageURL,
  validGitHub,
  catalogRows,
  signupHandle,
  filterRows,
  readPublic,
} from "./catalog.js";
import {
  $,
  el,
  btn,
  ext,
  credit,
  field,
  pageHead,
  issue,
  formFlow,
  passwordField,
} from "./dom.js";

const base = document.documentElement.dataset.base,
  entry = document.documentElement.dataset.route, adminPage = entry === "admin";
const config = window.ROTO_CONFIG || {},
  ready = Boolean(window.isSecureContext && config.apiKey && config.appId);
const view = $("#view"),
  sheet = $("#sheet");
let api,
  user = null,
  loadingAuth = ready,
  authError = false,
  epoch = 0,
  toastTimer;
const destinations = {home:"", catalog:"mods/", manual:"mods/#manual", bulletin:"mods/#bulletin", desk:"account/", account:"account/", admin:"admin/"};
const goto = name => { const url = new URL(base + destinations[name], location.href); if (url.href === location.href) render(true); else location.assign(url); };
function toast(s) {
  const e = $("#toast");
  e.textContent = s;
  e.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => e.classList.remove("show"), 3400);
}
function modal(title, ...children) {
  $("#dialog-body").replaceChildren(el("h2", {}, title), ...children);
  if (!sheet.open) sheet.showModal();
}
sheet.addEventListener("close", () => {
  if (!sheet.open) $("#dialog-body").replaceChildren();
});
function authDialog(create = false, next = "desk") {
  if (!ready || authError || loadingAuth || !api) {
    modal(
      "Account",
      el(
        "p",
        {},
        !ready
          ? "Accounts are not configured on this installation. You can still browse without signing in."
          : loadingAuth
            ? "Connecting to the account service. Try again in a moment."
            : "The account service is unavailable. You can still browse.",
      ),
      btn("Continue browsing", () => sheet.close(), "button ghost"),
    );
    return;
  }
  const handleField = (signup, value = '') => field('handle', 'Username', {
    minlength: signup ? 4 : 3, maxlength: signup ? 15 : 25,
    ...(signup ? {pattern:'[A-Za-z][A-Za-z0-9_]{3,14}'} : {}),
    autocomplete:'username', autocapitalize:'none', spellcheck:'false', placeholder:'your_name',
  }, value);
  const submit = text => el('button', {class:'button primary', type:'submit'}, text);
  const focusFirst = () => sheet.querySelector('#dialog-body input')?.focus();
  function complete(form, handle, signup) {
    return formFlow(form, async values => {
      await api.enter(handle ?? values.handle, values.password, signup);
      // Clear even when routing retains the document in the browser's back/forward cache.
      form.reset(); sheet.close();
      if (next === 'submit') submitDialog(); else if (adminPage) render(); else goto('account');
    });
  }
  function chooseName(previous = '') {
    const f = el('form', {}, handleField(true, previous), el('div', {class:'actions'}, submit('Next'),
      btn('Already registered?', () => authDialog(false, next), 'text-action')));
    modal('Create an account', el('p', {}, '1 of 2 · Choose a username. Use 4–15 letters, digits or underscores, starting with a letter. Names are not case-sensitive.'),
      formFlow(f, ({handle}) => {
        const name=handle.toLowerCase();
        if (!signupHandle(name)) throw Error('Choose a username between 4 and 15 characters.');
        if (name === 'buffer') throw Error('That username is reserved.');
        choosePassword(name);
      }));
    focusFirst();
  }
  function choosePassword(name) {
    const f = el('form', {}, el('input',{type:'hidden',name:'handle',autocomplete:'username',value:name}), passwordField(true),
      el('div',{class:'actions'},submit('Create account'),btn('Change username',()=>chooseName(name),'text-action')));
    modal('Choose a password', el('p',{},`2 of 2 · @${name}. Use at least 10 characters. Only Firebase Authentication receives your password.`),complete(f,name,true));
    f.querySelector('[name=password]').focus();
  }
  if (create) { chooseName(); return; }
  const f=el('form', {}, handleField(false), passwordField(false), el('div',{class:'actions'},submit('Sign in'),
    btn('Create an account', () => authDialog(true,next),'text-action')));
  modal('Sign in', el('p',{},'Use your username and password.'),complete(f,null,false)); focusFirst();
}
$("#submit")?.addEventListener("click", () => submitDialog());
function profile(key) {
  if (!user) {
    const pane = el("section", {class:"profile"}, el("h2",{},"Creator account"),
      el("p",{},loadingAuth ? "Checking your session…" : "Sign in to submit mods and see their review status. You don’t need an account to download files."));
    if (!ready || authError) pane.append(el("p",{role:"status"}, !ready ? "Accounts aren’t configured on this site yet." : "The account service is unavailable. Reload to reconnect."));
    else if (!loadingAuth) pane.append(el("div",{class:"actions"}, btn("Sign in",()=>authDialog(),"button primary"),btn("Create an account",()=>authDialog(true),"button ghost")));
    view.append(pane); return;
  }
  const controls = el("div",{class:"actions"}, user.admin ? el("a",{href:base+"admin/",class:"button ghost"},"Moderation desk"):null,
    btn("Sign out", async()=>{try { await api.leave(); toast("Signed out."); } catch(e) { toast(issue(e)); }},"button ghost"));
  view.append(el("section",{class:"profile"},el("h2",{},"@"+user.handle),el("dl",{},el("dt",{},"Member since"),el("dd",{},date(user.joinedAt))),controls));
  desk(false,key);
}
function submitDialog(row) {
  if (!user) {
    authDialog(false, "submit");
    return;
  }
  const d = row?.draft ?? {},
    editing = Boolean(row);
  const f = el(
    "form",
    {},
    field(
      "download",
      "Download URL — must start with https://karnlinks.pages.dev/",
      {
        type: "url",
        maxlength: 2048,
        placeholder: "https://karnlinks.pages.dev/…",
      },
      d.download,
    ),
    field(
      "thumbnail",
      "Thumbnail URL",
      { type: "url", maxlength: 2048, placeholder: "https://…" },
      d.thumbnail,
    ),
    field("title", "Mod title", { minlength: 2, maxlength: 72 }, d.title),
    field(
      "description",
      "Description",
      { kind: "textarea", minlength: 4, maxlength: 900 },
      d.description,
    ),
    field(
      "category",
      "Category",
      { kind: "select", options: categories },
      d.category ?? "Other",
    ),
    field(
      "github",
      "GitHub profile — for the avatar only",
      {
        type: "url",
        maxlength: 140,
        placeholder: "https://github.com/username",
      },
      d.github ? "https://github.com/" + d.github : "",
    ),
    el(
      "button",
      { class: "button primary", type: "submit" },
      editing ? "Send edit for review" : "Submit for review",
    ),
  );
  modal(
    editing ? "Edit submission" : "Submit a mod",
    el(
      "p",
      {},
      "Buffer reviews each revision. Approved listings stay unchanged until an edit is accepted.",
    ),
    formFlow(f, async (data) => {
      if (!allowedDownload(data.download))
        throw Error(
          "Download links must start with https://karnlinks.pages.dev/",
        );
      if (!imageURL(data.thumbnail))
        throw Error("Use a public HTTPS thumbnail URL.");
      await api.call("submitOverlay", {
        ...data,
        ...(editing ? { id: row.id, revision: row.revision } : {}),
      });
      sheet.close();
      toast("Revision sent for review.");
      goto("desk");
    }),
  );
}
function locked(admin) {
  return el(
    "div",
    { class: "empty" },
    el(
      "span",
      {},
      el("b", {}, admin ? "Restricted staff area. " : "Creator desk. "),
      loadingAuth
        ? "Checking your session…"
        : user
          ? "This account does not have access."
          : "Sign in to continue.",
    ),
    !loadingAuth && !user ? btn("Sign in", () => authDialog()) : null,
  );
}
function empty(s, action) {
  return el(
    "div",
    { class: "empty", role: "status" },
    el("span", {}, s),
    action,
  );
}
const featured = Object.freeze({id:"buffer.legacy-granny", title:"Legacy: Granny", creator:"buffer", github:"bufferclick", category:"Visuals", version:"1.0",
  description:"Supplies “Legacy: Granny” below the main menu title in a compatible host. Tested with 1989 v26.5: the subtitle did not appear in Granny: Legacy Mobile 1.3.3.", download:base+"downloads/Legacy-Granny.roto",publishedAt:0});
const date = (millis) =>
  new Intl.DateTimeFormat(undefined, { dateStyle: "medium" }).format(
    new Date(millis),
  );
function card(v) {
  const thumb = el("div", { class: "thumb" }),
    url = imageURL(v.thumbnail);
  const noThumb = el("span", { class: "no-thumb" }, v === featured ? "Aa" : "ROTO");
  thumb.append(noThumb);
  if (url) {
    const img = el("img", {
      src: url,
      alt: "",
      loading: "lazy",
      referrerpolicy: "no-referrer",
      onerror: (e) => e.target.remove(),
    });
    thumb.append(img);
  }

  return el(
    "article",
    { class: "card" },
    thumb,
    el(
      "div",
      { class: "cardbody" },
      el("h3", {}, v.title),
      el("p", {}, v.description),
      el(
        "div",
        { class: "cardfoot" },
        v === featured ? el("span",{class:"credit"},"Buffer") : credit(v.creator, v.github),
        el("span", { class: "meta" }, `${v.category} · ${v === featured ? "v1.0" : date(v.publishedAt)}`),
        v === featured ? el("a", {href:v.download,download:"Legacy-Granny.roto",class:"text-action"},"Download .roto") : ext("Download .roto", v.download, "text-action"),
      ),
    ),
  );
}
let filters = { query: "", category: "All", sort: "recent" };
async function catalogue(key) {
  const q = el("input", {
    type: "search",
    "aria-label": "Search approved mods",
    placeholder: "Search title, creator or description",
  });
  q.value = filters.query;
  const sort = el(
    "select",
    { class: "select", "aria-label": "Sort mods" },
    el("option", { value: "recent" }, "Newest first"),
    el("option", { value: "title" }, "Title A–Z"),
  );
  sort.value = filters.sort;
  const count = el("span", { class: "count", "aria-live": "polite" }),
    chips = el("div", {
      class: "filter-row",
      "aria-label": "Filter by category",
    }),
    results = el("div", {}, empty("Reading the public catalogue…"));
  let rows = [featured];
  const network = el("div", {class:"network",role:"status"});
  function paint() {
    for (const b of chips.querySelectorAll("button"))
      b.setAttribute(
        "aria-pressed",
        String(filters.category === b.textContent),
      );
    if (!rows) return;
    const matches = filterRows(rows, filters);
    count.textContent = `${matches.length} of ${rows.length} files`;
    results.replaceChildren(
      matches.length
        ? el("div", { class: "grid" }, ...matches.map(card))
        : empty(
            rows.length
              ? "No mods match these filters."
              : "No approved mods have been published yet.",
            rows.length
              ? btn("Clear filters", () => {
                  filters = { query: "", category: "All", sort: "recent" };
                  q.value = "";
                  sort.value = "recent";
                  paint();
                })
              : btn("Submit a mod", () => submitDialog()),
          ),
    );
  }
  for (const c of ["All", ...categories])
    chips.append(
      btn(
        c,
        () => {
          filters.category = c;
          paint();
        },
        "chip",
      ),
    );
  chips.append(count);
  q.oninput = () => {
    filters.query = q.value;
    paint();
  };
  sort.onchange = () => {
    filters.sort = sort.value;
    paint();
  };
  view.append(
    pageHead("Mod catalogue"),
    el("div", { class: "tools" }, el("label", { class: "searchbox" }, "Search:", q), sort),
    chips,
    network, results,
  );
  paint();
  try {
    const data = await readPublic("catalog");
    if (key !== epoch) return;
    rows = [featured, ...catalogRows(data)];
    paint();
  } catch {
    if (key !== epoch) return;
    network.replaceChildren("Community listings couldn’t load. Buffer’s mod is still available.",btn("Retry",()=>render()));
  }

}
async function bulletin(key) {
  view.append(pageHead("Announcements"));
  const list = el("div", { class: "stack" }, empty("Reading announcements…"));
  view.append(list);
  try {
    const obj = await readPublic("announcements");
    if (key !== epoch) return;
    const rows = Object.values(obj ?? {})
      .filter(
        (v) =>
          v?.creator === "buffer" &&
          v.github === "bufferclick" &&
          typeof v.title === "string" &&
          typeof v.body === "string" &&
          Number.isFinite(v.createdAt),
      )
      .sort((a, b) => b.createdAt - a.createdAt);
    list.replaceChildren(
      ...(rows.length
        ? rows.map((v) =>
            el(
              "article",
              { class: "row" },
              el("div", { class: "micro" }, date(v.createdAt)),
              el("h3", {}, v.title),
              el("p", {}, v.body),
              credit("buffer", "bufferclick"),
            ),
          )
        : [empty("No announcements have been posted yet.")]),
    );
  } catch {
    if (key === epoch)
      list.replaceChildren(
        empty(
          "The bulletin could not be reached.",
          btn("Retry", () => render()),
        ),
      );
  }
}
function manual() {
  view.append(
    pageHead("User guide"),
    el(
      "article",
      { class: "manual" },
      el("h3", {}, "01. What a ROTO file contains"),
      el(
        "p",
        {},
        "ROTO stands for Recompiled Object & Tweak Overlay. A schema 1 package contains a manifest plus PNG, JSON or text files. It does not contain executable plugins.",
      ),
      el("h3", {}, "02. Build a package"),
      el(
        "p",
        {},
        "Put roto.json beside your overlay/ folder. Include only the PNG, JSON or text files that a cooperating host expects. Choose the source folder in the Windows compiler and save the .roto outside that folder.",
      ),
      el("a",{href:base+"downloads/roto-mod-compiler.exe", download:"",class:"button ghost"},"Windows compiler"),
      el("h3", {}, "03. Arrange the stack"),
      el(
        "p",
        {},
        "Install 1989 on Android, pair the game in Setup, then choose “import .roto(s)”. Use the Edit button beside a file to enable, reorder or remove a package. At each path, the first enabled overlay in the list wins.",
      ),
      el(
        "p",
        {},
        "“Enabled” means a file is in your load order, not that it changed the game. If the game supports ROTO, use “Launch with mods” and check its receipt. Otherwise 1989 offers “Open game” only. Neither import mode edits or re-signs the game APK.",
      ),
      el("h3", {}, "04. Submit to the catalogue"),
      el(
        "p",
        {},
        "Use a download URL beginning with https://karnlinks.pages.dev/. Provide your own thumbnail and a GitHub profile for display only. A submission or edit appears in the catalogue after review.",
      ),
      btn("Submit a mod", () => submitDialog(), "button ghost"),
    ),
  );
}
function reviewDialog(row, accept) {
  const d = row.draft,
    f = el(
      "form",
      {},
      !accept
        ? field("reason", "Reason for the creator", {
            kind: "textarea",
            maxlength: 240,
          })
        : null,
      el(
        "button",
        { class: "button primary", type: "submit" },
        accept ? "Approve this revision" : "Reject this revision",
      ),
    );
  modal(
    accept ? "Approve submission?" : "Reject submission?",
    el("p", {}, `${d.title} · @${row.creator} · revision ${row.revision}`),
    formFlow(f, async (data) => {
      await api.call("reviewOverlay", {
        ownerUid: row.ownerUid,
        id: row.id,
        revision: row.revision,
        decision: accept ? "accept" : "reject",
        reason: data.reason ?? "",
      });
      sheet.close();
      render();
    }),
  );
}
function banDialog(row) {
  const f = el(
    "form",
    {},
    el(
      "label",
      { class: "check" },
      el("input", { type: "checkbox", name: "network" }),
      " Also block the most recent verified sign-in IP",
    ),
    el("button", { class: "button primary", type: "submit" }, "Confirm ban"),
  );
  modal(
    "Ban @" + row.creator + "?",
    el(
      "p",
      {},
      "This disables the account and revokes sessions. An IP ban also blocks new registrations and sign-ins at that address, including other people on a shared network. Guest browsing remains public.",
    ),
    formFlow(f, async (data) => {
      await api.call("banCreator", {
        id: row.id,
        ownerUid: row.ownerUid,
        network: data.network === "on",
      });
      sheet.close();
      toast("Ban recorded.");
      render();
    }),
  );
}
function postNotice() {
  const f = el(
    "form",
    {},
    field("title", "Headline", { maxlength: 72 }),
    field("body", "Announcement", { kind: "textarea", maxlength: 1600 }),
    el(
      "button",
      { type: "submit", class: "button primary" },
      "Post announcement",
    ),
  );
  modal(
    "Post to the bulletin",
    formFlow(f, async (data) => {
      await api.call("announce", data);
      sheet.close();
      toast("Announcement posted.");
    }),
  );
}
function submissionRow(row, admin) {
  const d = row.draft,
    controls = el("div", { class: "row-actions" });
  if (admin) {
    if (row.status === "pending")
      controls.append(
        btn("Accept", () => reviewDialog(row, true)),
        btn("Reject", () => reviewDialog(row, false)),
      );
    if (row.ownerUid !== user.uid)
      controls.append(btn("Ban creator…", () => banDialog(row)));
  } else controls.append(btn("Edit submission", () => submitDialog(row)));
  const urls = admin
    ? el(
        "div",
        { class: "row-actions" },
        allowedDownload(d.download)
          ? ext("Review download", d.download)
          : "Invalid download",
        imageURL(d.thumbnail)
          ? ext("View thumbnail", imageURL(d.thumbnail))
          : null,
      )
    : null;
  return el(
    "article",
    { class: "row" },
    el("div", { class: "micro" }, `${row.status} / revision ${row.revision}`),
    el("h3", {}, d.title),
    el("p", {}, d.description),
    validGitHub(d.github) ? credit(row.creator, d.github) : null,
    row.status === "rejected" ? el("p", {}, "Review: " + row.reason) : null,
    urls,
    controls,
  );
}
async function desk(admin, key) {
  view.append(
    pageHead(admin ? "Moderation desk" : "My submissions"),
  );
  if (!user || (admin && !user.admin)) {
    view.append(locked(admin));
    return;
  }
  const tools = el(
    "div",
    { class: "tools" },
    admin
      ? btn("Post announcement", postNotice, "button primary")
      : btn("Submit a mod", () => submitDialog(), "button primary"),
    btn("Refresh", () => render(), "button ghost"),
  );
  const list = el(
    "div",
    { class: "stack desk-list" },
    empty("Reading submissions…"),
  );
  view.append(tools, list);
  try {
    const raw = await (admin ? api.queue() : api.mine());
    if (key !== epoch) return;
    const groups = admin ? Object.entries(raw) : [[user.uid, raw]];
    const rows = groups
      .flatMap(([ownerUid, g]) =>
        Object.entries(g ?? {})
          .filter(([_, v]) => v?.draft && v.ownerUid === ownerUid)
          .map(([id, v]) => ({ ...v, id })),
      )
      .sort(
        (a, b) =>
          Number(b.status === "pending") - Number(a.status === "pending") ||
          b.updatedAt - a.updatedAt,
      );
    list.replaceChildren(
      ...(rows.length
        ? rows.map((v) => submissionRow(v, admin))
        : [empty("No submissions yet.")]),
    );
  } catch (e) {
    if (key === epoch)
      list.replaceChildren(
        empty(
          issue(e),
          btn("Retry", () => render()),
        ),
      );
  }
}
function route() {
  if (entry !== "mods") return entry;
  const h = location.hash.slice(1); return ["bulletin", "manual"].includes(h) ? h : "catalog";
}
function render(scroll = false) {
  const current = route(), key = ++epoch;
  // Existing #catalog/#desk bookmarks arrive at real, refreshable Pages directories.
  if (entry === "home" && ["catalog","manual","bulletin","desk"].includes(location.hash.slice(1))) {
    location.replace(base + destinations[location.hash.slice(1)]); return;
  }
  for (const a of document.querySelectorAll("[data-nav]")) {
    if (a.dataset.nav === current) a.setAttribute("aria-current","page"); else a.removeAttribute("aria-current");
  }
  $("#account span").textContent = user ? "@" + user.handle : "Account";
  if (!view) return;
  view.replaceChildren(); view.className = "board view-enter";
  const title = {catalog:"Mods",manual:"Guide",bulletin:"Announcements",account:"Account",admin:"Staff access"}[current];
  if (entry === "mods") $("#page-intro").textContent = {catalog:"Browse, filter and download .roto files.",manual:"Build a package, arrange your library and check compatibility.",bulletin:"Release notes and posts from Buffer."}[current];
  $("#location").textContent = title; document.title = title + " — 1989";
  if (current === "catalog") catalogue(key);
  else if (current === "bulletin") bulletin(key);
  else if (current === "manual") manual();
  else if (current === "account") profile(key);
  else desk(true,key);
  if (scroll) $("#content").scrollIntoView({block:"start"});
}
window.addEventListener("hashchange", () => render(true));
$(".skip").addEventListener("click", (event) => {
  event.preventDefault(); $("#content").focus(); $("#content").scrollIntoView();
});
render();
if (ready) {
  import("./account.js")
    .then(async (module) => {
      api = module;
      await module.connect(
        config,
        (session) => {
          const old = user; authError = false;
          user = session;
          loadingAuth = false;
          if (old && !user && sheet.open) sheet.close();
          if (["admin", "account"].includes(route())) render();
          else
            $("#account span").textContent = user
              ? "@" + user.handle
              : "Account";
        },
        (message) => {
          toast(message); authError = !api;
          user = null;
          loadingAuth = false;
          render();
        },
      );
    })
    .catch(() => {
      authError = true;
      loadingAuth = false;
      render();
    });
}
