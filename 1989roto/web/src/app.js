import {navigation} from './navigation.js';
import {installAppearance} from './appearance.js';
import {mountGuide} from './guide-reader.js';
import {likeCache} from './like-cache.js';
import {followStable} from './stable-player.js';
import {playerEdition} from './downloads.js';
import {publications,notices} from './publication.js';
import {loginFor} from './community.js';
import {heartMount,hearts,personCredit} from './hearts.js';
import {moderation} from './moderation.js';
import {pathForMod,creatorPath,dynamicRoute,slotId} from './routes.js';
import {unpack,submission} from './disclosure.js';
import {trustedRows} from './first-party.js';
import {
  categories,
  allowedDownload,
  imageURL,
  validGitHub,
  catalogRows,
  filterRows,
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
} from "./dom.js";

installAppearance();
let detachGuide = mountGuide();
const base='/';let entry=document.documentElement.dataset.route;
// Migrate previously shared hashes; the field guide uses its own document anchors.
const old={catalog:'/mods/',manual:'/guide/',bulletin:'/announcements/',desk:'/account/submissions/'};
if((entry==='home'||entry==='mods')&&Object.hasOwn(old,location.hash.slice(1)))location.replace(old[location.hash.slice(1)]);
if(entry==='notfound'&&dynamicRoute(location.pathname))location.replace('/read/?page='+encodeURIComponent(location.pathname));
if(entry==='reader'){
  const path=new URLSearchParams(location.search).get('page');
  if(path?.startsWith('/')&&!path.startsWith('//')&&!/[?#%\\]/.test(path)&&dynamicRoute(path))history.replaceState(null,'',path);
}
let item=dynamicRoute(location.pathname), adminPage=['moderation','admin','post'].includes(entry)||item?.kind==='review';
const config = window.ROTO_CONFIG || {},
  ready = Boolean(window.isSecureContext && config.apiKey && config.appId);
let tabStorage;try{tabStorage=sessionStorage;}catch{/* storage is optional */}
const published=publications({storage:tabStorage}), publicReady=published.warm();
let viewReady;const initialView=new Promise(resolve=>{viewReady=resolve});
let sessionReady;const initialSession=new Promise(resolve=>{sessionReady=resolve;});
const updateEdition=followStable(playerEdition);
void Promise.all([publicReady,initialView,initialSession,updateEdition()]).then(()=>warmLikes(location.pathname)).finally(()=>{
  delete document.documentElement.dataset.preparing;
  try{tabStorage?.setItem('1989.ready',document.documentElement.dataset.edition);}catch{}
});
let host = $("#view"), incoming=null;
const sheet = $("#sheet");
let api,
  user = null,
  loadingAuth = ready,
  authError = false,
  epoch = 0,
  toastTimer;
const destinations={home:'downloads/',catalog:'mods/',manual:'guide/',bulletin:'announcements/',desk:'account/submissions/',account:'account/',admin:'admin/',submit:'submit/'};
const goto=name=>{const path=base+destinations[name];if(path===location.pathname)render();else void navigate(path);};
function toast(s) {
  const e = $("#toast");
  e.textContent = s;
  e.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => e.classList.remove("show"), 3400);
}
function modal(title, ...children) {
  $("#dialog-body").replaceChildren(el("h2", {id:"dialog-title"}, title), ...children);
  if (!sheet.open) sheet.showModal();
}
sheet.addEventListener("close", () => {
  if (!sheet.open) $("#dialog-body").replaceChildren();
});
// A native modal keeps focus and Escape handling. Dismiss only if the gesture both
// starts and ends on the backdrop, not when someone selects text or clicks inside.
const outside=e=>{const b=sheet.getBoundingClientRect();return e.target===sheet && (e.clientX<b.left || e.clientX>b.right || e.clientY<b.top || e.clientY>b.bottom);};
let fromBackdrop=false;
sheet.addEventListener('pointerdown',e=>{fromBackdrop=outside(e)});
sheet.addEventListener('click',e=>{if(fromBackdrop&&outside(e))sheet.close();fromBackdrop=false;});
const likes=likeCache(()=>api);
const syncHearts=hearts({cache:likes,session:()=>user,pending:()=>loadingAuth || user?.profileStatus==='checking',service:()=>api,modal,toast});
const moderator=moderation({api:()=>api,session:()=>user,modal,close:()=>sheet.close(),render,toast});
let signingIn = false;
function githubButton(next = 'account') {
  const b = btn('Continue with GitHub', async () => {
    if (signingIn || !api || loadingAuth) return;
    signingIn = true; b.disabled = true; b.textContent = 'Waiting for GitHub…';
    try {
      const signed = await api.enter();
      if (!signed) return; // The user signed out or switched sessions during the profile check.
      if (sheet.open) sheet.close();
      if (next === 'submit' && signed?.ready) goto('submit');
      else if (!adminPage && entry !== 'account') goto('account');
    } catch (e) {
      modal('GitHub sign-in', el('p',{role:'alert'},issue(e)), btn('Close',()=>sheet.close(),'button ghost'));
    } finally { signingIn = false; b.disabled = false; b.textContent = 'Continue with GitHub'; }
  }, 'button primary');
  return b;
}
function connectMessage() {
  return !ready ? 'Accounts aren’t configured on this site yet.' : loadingAuth ? 'Checking your session…' : 'The account service is unavailable. Reload to reconnect.';
}
function canSignIn() { return ready && api && !authError && !loadingAuth; }

const profileMessages = {
  checking: 'Checking your saved creator profile…',
  slow: 'Still waiting for the profile database. You can leave this page open; your tools will appear when your profile is confirmed.',
  'read-denied': 'The database denied access to your private profile. Check your account access and retry.',
  'create-denied': 'The database has no profile for this account, and profile creation was not confirmed. Retry after the site rules are published.',
  conflict: 'The saved account needs review. Contact the site owner; existing profiles and submissions will not be reassigned.',
  offline: 'The profile database could not be reached. Check your connection, then retry. You don’t need to sign in again.',
  unconfirmed: 'The database did not confirm a saved creator profile. Please retry or contact the site owner.'
};
function profile(view) {
  if (!user) {
    const pane = el('section',{class:'profile'},el('h2',{},'Creator account'),
      el('p',{},'Use your GitHub account to submit mods and track reviews. Your first sign-in creates your 1989 account.'));
    pane.append(canSignIn() ? githubButton() : el('p',{role:'status'},connectMessage()));
    view.append(pane); return;
  }
  const controls = el('div',{class:'actions'}, user.admin ? el('a',{href:'/moderation/',class:'button ghost'},'Moderation') : null,
    user.admin ? el('a',{href:'/moderation/submissions/',class:'button ghost'},'All submitted mods') : null,
    btn('Sign out',async()=>{try { await api.leave(); toast('Signed out.'); } catch(e) { toast(issue(e)); }},'button ghost'));
  const pane = el('section',{class:'profile'},el('h2',{},user.label),el('p',{},'Signed in with GitHub.'));
  if (user.ready) pane.append(el('dl',{},el('dt',{},'Member since'),el('dd',{},date(user.joinedAt))));
  else {
    pane.append(el('p',{role:'status'},profileMessages[user.profileStatus] || profileMessages.unconfirmed));
    if (user.profileStatus !== 'checking') pane.append(btn('Retry profile', async e => {
      const b = e.currentTarget; b.disabled = true;
      try { await api.refresh(); } catch (err) { toast(issue(err)); } finally { b.disabled = false; }
    }));
    if (['read-denied','create-denied','conflict'].includes(user.profileStatus))
      pane.append(el('p',{},ext('Profile setup for the site owner','https://github.com/bufferclick/1989roto/blob/main/ops/FIREBASE.md')));
  }
  if (user.ready) controls.prepend(el('a',{class:'button primary',href:'/submit/'},'Submit a mod'),el('a',{class:'button ghost',href:'/account/submissions/'},'My submissions'));
  pane.append(controls); view.append(pane);
}
async function submissionForm(view,row) {
  if (!user || !user.ready) {
    view.append(el('p',{},user?'A confirmed creator profile is required.':canSignIn()?'Sign in with GitHub to submit a mod for review.':connectMessage()),user?el('a',{href:'/account/'},'Open account'):canSignIn()?githubButton('submit'):el('span',{}));return;
  }
  const d=unpack(row?.draft??{description:''}),editing=Boolean(row);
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
      "icon",
      "Mod icon URL (square image)",
      { type: "url", maxlength: 2048, placeholder: "https://…" },
      d.icon,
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
    field('disclosure','Does this mod use generative AI in any way?',{kind:'select',options:['','Yes','No']},d.usesAI===true?'Yes':d.usesAI===false?'No':''),
    el(
      "button",
      { class: "button primary", type: "submit" },
      editing ? "Send edit for review" : "Submit for review",
    ),
  );
  view.append(
    pageHead(editing ? "Edit submission" : "Submit a mod"),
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
      if (!imageURL(data.icon))
        throw Error("Use a public HTTPS mod icon URL.");
      const receipt=await api.submitDraft(submission(data),editing?{id:row.id,revision:row.revision}:null);
      if(typeof receipt?.id!=='string'||!slotId.test(receipt.id)||(editing&&receipt.id!==row.id))
        throw Error('The service did not confirm a submission ID. Check My submissions before sending again.');
      toast("Revision sent for review.");
      goto("desk");
    }),
  );
  // This hint is not the access control. The atomic write is always checked by RTDB.
  await timed(api.restriction(user.uid)).then(blocked=>{if(blocked && f.parentNode){
    f.replaceWith(empty('This account is restricted from submitting new mods or edits.'));
  }}).catch(()=>{});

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
          : canSignIn() ? "Sign in with GitHub to continue." : connectMessage(),
    ),
    !user && canSignIn() ? githubButton() : null,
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
let firstParty=$('#curated')?trustedRows(JSON.parse($('#curated').textContent),base):[];
const date = (millis) =>
  new Intl.DateTimeFormat(undefined, { dateStyle: "medium" }).format(
    new Date(millis),
  );
function icon(v){
  const src=v.curated?v.icon:imageURL(v.icon);const tile=el('span',{class:'mod-fallback','aria-hidden':'true'},v.badge||'M');
  if(src){const im=el('img',{class:'mod-icon',alt:'',src,loading:'lazy',referrerpolicy:'no-referrer',onerror:e=>e.target.replaceWith(tile)});return im;}return tile;
}
function card(v){return el('article',{class:'card'},el('a',{class:'card-link',href:pathForMod(v)},icon(v),el('div',{class:'cardbody'},
  el('small',{},v.category+(v.curated?' · v'+v.version:'')),el('h3',{},v.title),el('p',{},v.description),el('div',{class:'cardfoot'},credit(v.github,v.github)))),heartMount(v.curated?v.slug:v.id,v.title));}
function detail(view,v){view.append(el('article',{class:'manual'},el('div',{class:'detail-heading'},icon(v),el('a',{href:creatorPath(v.github)},credit(v.github,v.github))),el('p',{class:'mod-description'},v.description),ext('Download .roto',v.download,'button primary'),heartMount(v.id,v.title),el('p',{},el('a',{href:'/mods/'},'Back to mods'))));}
function setTitle(title){const page=incoming??document;page.querySelector('#location').textContent=title;page.title=title+' — 1989';}
const unavailable=(view,message='No published entry at this address.')=>view.append(empty(message,el('a',{href:'/mods/'},'Browse mods')));
async function publicDetail(view,key,kind,refresh){
  if(kind==='member'){
    const id=item.id;setTitle('GitHub #'+id);const links=el('p',{class:'pane'});view.append(links);
    const [name,publication]=await Promise.all([loginFor(id),published.get('catalog',refresh).then(value=>({value}),error=>({error}))]);if(key!==epoch)return;
    if(name){setTitle('@'+name);links.replaceChildren(ext('GitHub profile','https://github.com/'+name));}
    else links.replaceChildren('GitHub could not confirm the current username. ',btn('Retry',()=>render(true)));
    try{if(publication.error)throw publication.error;const all=catalogRows(publication.value);if(key!==epoch)return;
      const mods=[...(id==='266074872'?firstParty:[]),...all.filter(v=>v.githubId===id || (!v.githubId && name && v.github.toLowerCase()===name.toLowerCase()))];
      view.append(pageHead('Published mods'),...(mods.length?mods.map(card):[empty('No published mods.')]));syncHearts();
    }catch{if(key===epoch)view.append(empty('Published mods couldn’t load.',btn('Retry',()=>render(true))));}return;
  }
  const login=item?.login||'bufferclick';
  if(kind==='creator'){setTitle('@'+login);view.append(el('p',{class:'pane'},ext('GitHub profile','https://github.com/'+login)));for(const v of firstParty.filter(v=>v.github.toLowerCase()===login.toLowerCase()))view.append(card(v));}
  try{const data=await published.get(kind==='notice'?'announcements':'catalog',refresh);if(key!==epoch)return;
    if(kind==='creator'){const list=catalogRows(data).filter(v=>v.github.toLowerCase()===login.toLowerCase());for(const v of list)view.append(card(v));if(!list.length&&!firstParty.some(v=>v.github===login.toLowerCase()))unavailable(view,'No published mods from this creator.');return;}
    const rows=kind==='notice'?notices:catalogRows;let row=rows(data).find(v=>v.id===item.id);
    // A shared link may be newer than this tab’s warm list. Confirm a miss before a 404.
    if(!row&&!refresh){row=rows(await published.get(kind==='notice'?'announcements':'catalog',true)).find(v=>v.id===item.id);if(key!==epoch)return;}
    if(!row){unavailable(view);return;}setTitle(row.title);
    if(kind==='community')detail(view,row);else view.append(el('article',{class:'manual'},el('small',{},date(row.createdAt)),el('p',{},row.body),el('a',{href:creatorPath(row.github)},credit(row.github,row.github))));
  }catch{if(key===epoch)view.append(empty('Community service unavailable.',btn('Retry',()=>render(true))));}
  finally {syncHearts();}
}
let filters = { query: "", category: "All", sort: "recent" };
async function catalogue(view,key,refresh) {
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
    results = el("div", {});
  let community=[];
  const rows=()=>[...firstParty,...community];
  const network = el("div", {class:"network",role:"status"});
  function paint() {
    for (const b of chips.querySelectorAll("button"))
      b.setAttribute(
        "aria-pressed",
        String(filters.category === b.textContent),
      );
    const all=rows(); const matches = filterRows(all, filters);
    count.textContent = `${matches.length} of ${all.length} files`;
    results.replaceChildren(
      matches.length
        ? el("div", { class: "grid" }, ...matches.map(card))
        : empty(
            all.length
              ? "No mods match these filters."
              : "No approved mods have been published yet.",
            all.length
              ? btn("Clear filters", () => {
                  filters = { query: "", category: "All", sort: "recent" };
                  q.value = "";
                  sort.value = "recent";
                  paint();
                })
              : el("a",{class:"button primary",href:"/submit/"},"Submit a mod"),
          ),
    );
    syncHearts();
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
  const [curated,list]=await Promise.allSettled([published.get('curated',refresh),published.get('catalog',refresh)]);
  if(key!==epoch)return;
  if(curated.status==='fulfilled')firstParty=trustedRows(curated.value,base);
  if(list.status==='fulfilled')community=catalogRows(list.value);
  else network.append('Community listings couldn’t load. Buffer’s mods are still available.',btn('Retry',()=>render(true)));
  paint();

}
async function bulletin(view,key,refresh) {
  view.append(pageHead("Announcements"));
  const list = el("div", { class: "stack" });
  view.append(list);
  try {
    const obj = await published.get('announcements',refresh);
    if (key !== epoch) return;
    const rows=notices(obj);
    list.replaceChildren(...(rows.length?rows.map(v=>el('article',{class:'chapter'},el('a',{href:'/announcements/'+v.id+'/'},el('h3',{},v.title),el('small',{},date(v.createdAt)),credit(v.github,v.github))))
        : [empty("No announcements have been posted yet.")]),
    );
  } catch {
    if (key === epoch)
      list.replaceChildren(
        empty(
          "The bulletin could not be reached.",
          btn("Retry", () => render(true)),
        ),
      );
  }
}
function reviewDialog(row, accept) {
  const d = unpack(row.draft),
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
    el("p", {}, `${d.title} · revision ${row.revision}`),
    formFlow(f, async (data) => {
      await api.decide(row,accept,data.reason ?? '');
      if(accept)await published.afterWrite('catalog').catch(()=>{});
      if(f.isConnected)sheet.close();
      render();
    }),
  );
}
function postNotice(view) {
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
  view.append(
    pageHead("Post to the bulletin"),
    formFlow(f, async (data) => {
      await api.call("announce", data);
      await published.afterWrite('announcements').catch(()=>{});
      goto("bulletin");
    }),
  );
}
function authorCredit(row) {
  if (row.githubId) return personCredit(row.githubId,user?.githubId===row.githubId ? user.handle : null);
  return validGitHub(row.draft.github) ? credit(row.draft.github,row.draft.github) : el('span',{},'Legacy submission');
}
function submissionRow(row, admin) {
  const d = unpack(row.draft),
    controls = el("div", { class: "row-actions" });
  if (admin) {
    if (row.status === "pending")
      controls.append(
        btn("Accept", () => reviewDialog(row, true)),
        btn("Deny", () => reviewDialog(row, false)),
      );
    if (row.ownerUid !== user.uid)
      controls.append(moderator.actions(row.ownerUid));
  } else controls.append(el("a",{class:"button ghost",href:`/account/submissions/${row.id}/edit/`},"Edit submission"));
  const urls = admin
    ? el(
        "div",
        { class: "row-actions" },
        allowedDownload(d.download)
          ? ext("Review download", d.download)
          : "Invalid download",
        imageURL(d.icon)
          ? ext("View mod icon", imageURL(d.icon))
          : null,
      )
    : null;
  return el(
    "article",
    { class: "row" },
    el("div", { class: "micro" }, `${row.status} / revision ${row.revision}`),
    el("h3", {}, d.title),
    el("p", {}, d.description),
    authorCredit(row),
    row.status === "rejected" ? el("p", {}, "Review: " + row.reason) : null,
    urls,
    controls,
  );
}
async function desk(view, admin, key, one=false) {
  view.append(
    pageHead(admin ? "All submitted mods" : "My submissions"),
  );
  if (!user?.ready || (admin && !user.admin)) {
    view.append(locked(admin));
    return;
  }
  const tools = el(
    "div",
    { class: "tools" },
    admin
      ? (user.announcer ? el("a",{class:"button ghost",href:"/admin/announcements/new/"},"Post announcement") : null)
      : el("a",{class:"button primary",href:"/submit/"},"Submit a mod"),
    admin ? el("a",{class:"button ghost",href:"/moderation/"},"All accounts") : null,
    btn("Refresh", () => render(), "button ghost"),
  );
  const list = el(
    "div",
    { class: "stack desk-list" },

  );
  if(!one)view.append(tools);view.append(list);
  try {
    const raw = await timed(admin ? api.queue() : api.mine());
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
    if(one){const v=rows.find(v=>v.id===item.id&&(!admin||v.ownerUid===item.uid));if(!v){list.replaceChildren(empty('No submission available to this account.'));return;}
      setTitle(v.draft.title);if(item.kind==='edit'){view.replaceChildren();await submissionForm(view,v);}else list.replaceChildren(submissionRow(v,admin));return;}
    list.replaceChildren(...(rows.length?rows.map(v=>el('article',{class:'chapter'},el('a',{href:admin?`/moderation/submissions/${encodeURIComponent(v.ownerUid)}/${v.id}/`:`/account/submissions/${v.id}/`},el('small',{},`${v.status} · revision ${v.revision}`),el('h3',{},v.draft.title),v.githubId?el('span',{},'GitHub #'+v.githubId):validGitHub(v.draft.github)?credit(v.draft.github,v.draft.github):el('span',{},'Creator')))):[empty('No submissions yet.')]));
  } catch (e) {
    if (key === epoch)
      list.replaceChildren(
        empty(
          issue(e),
          btn("Retry", () => render(true)),
        ),
      );
  }
}
function route(){return item?.kind||(entry==='mods'?'catalog':entry);}
const privateRoutes=new Set(['moderation','admin','account','desk','submit','review','edit','submission','post']);
function timed(work,ms=11000){let id;return Promise.race([work,new Promise((_,reject)=>id=setTimeout(()=>reject(Error('The service did not respond. Please retry.')),ms))]).finally(()=>clearTimeout(id));}
async function render(refresh=false){
  const current=route(),key=++epoch;
  const nav=({mod:'catalog',community:'catalog',creator:'catalog',download:'home',guide:'manual',desk:'account',submission:'account',edit:'account',review:'admin',post:'admin'})[current]||current;
  for(const a of document.querySelectorAll('[data-nav]')){if(a.dataset.nav===nav)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current');}
  queueMicrotask(syncHearts);
  if(!loadingAuth)$('#account span').textContent=user?user.label:'Account';if(!host){commitView();viewReady();return;}
  // Construct away from the live document. Keep a usable public page during refresh;
  // private views are revoked immediately before awaiting an auth/read transition.
  host.setAttribute('aria-busy','true');
  if(privateRoutes.has(current)){
    host.replaceChildren();if(loadingAuth || user?.profileStatus==='checking')return;
  }
  const view=document.createDocumentFragment();
  try {
    if(current==='catalog')await catalogue(view,key,refresh===true);
    else if(current==='bulletin')await bulletin(view,key,refresh===true);
    else if(current==='account')profile(view);
    else if(current==='moderation'){if(user?.admin)await timed(moderator.directory(view,()=>key===epoch),20000);else view.append(locked(true));}
    else if(current==='admin'||current==='desk')await desk(view,current==='admin',key);
    else if(current==='submit')await submissionForm(view);
    else if(['community','creator','member','notice'].includes(current))await publicDetail(view,key,current,refresh===true);
    else if(['review','submission','edit'].includes(current))await desk(view,current==='review',key,true);
    else if(current==='post'){if(user?.announcer){postNotice(view);view.append(el('a',{href:'/moderation/'},'Back to moderation'));}else view.append(locked(true));}
    else unavailable(view);
  }catch(e){view.replaceChildren(empty(issue(e),btn('Retry',()=>render(true))));}
  if(key!==epoch)return;host.replaceChildren(view);host.removeAttribute('aria-busy');commitView();syncHearts();viewReady();
}
function refreshPublic(){if(['catalog','bulletin','community','creator','notice','member'].includes(route()))void render(true);}
window.addEventListener('pageshow',event=>{if(event.persisted)refreshPublic();});
// Do not discard a search field or focus just because the user switched tabs.
let hiddenAt=0;document.addEventListener('visibilitychange',()=>{if(document.hidden)hiddenAt=Date.now();else if(hiddenAt&&Date.now()-hiddenAt>45000)refreshPublic();});
let warmAt=0, warming;
function warmLikes(path){
  if(!api?.readLikes || Date.now()-warmAt<30000)return warming;
  warmAt=Date.now();return warming=prepareLikes(path).catch(()=>{});
}
async function prepareLikes(path){
  const [a,b]=await Promise.allSettled([published.get('curated'),published.get('catalog')]);
  const leaf=path.split('/').filter(Boolean).pop(), keys=[...[...(a.value?.mods??[]),...(a.value?.standalone??[])].map(v=>v.slug),...Object.keys(b.value??{})];
  // Prioritise the requested detail if there are more rows than the warm budget.
  if(keys.includes(leaf))keys.unshift(leaf);
  await timed(likes.warm(keys),4500).catch(()=>{});
  const first=new Set(keys.slice(0,32).map(k=>likes.peek(k)?.[0]).filter(id=>id&&id!==user?.githubId));
  await timed(Promise.allSettled([...first].map(loginFor)),1800).catch(()=>{});
}
function commitView(){
  if(!incoming)return;const doc=incoming;incoming=null;
  detachGuide();document.title=doc.title;document.documentElement.dataset.route=entry;
  document.querySelector('.hero').replaceWith(doc.querySelector('.hero'));$('#content').replaceWith(doc.querySelector('#content'));
  document.querySelector('link[rel=canonical]')?.remove();const canonical=doc.querySelector('link[rel=canonical]');if(canonical)document.head.append(canonical);
  detachGuide=mountGuide();updateEdition();
}
const navigate=navigation(JSON.parse($('#site-routes').textContent),async path=>{
  if(path.startsWith('/mods/')||path.startsWith('/creators/')||path.startsWith('/members/'))await warmLikes(path);
},async doc=>{
  ++epoch;if(sheet.open)sheet.close();
  // A prior private record must not remain visible while identity or permissions change.
  if(privateRoutes.has(route()))$('#view')?.replaceChildren();
  incoming=doc;entry=doc.documentElement.dataset.route;host=doc.querySelector('#view');
  item=dynamicRoute(location.pathname);adminPage=['moderation','admin','post'].includes(entry)||item?.kind==='review';
  const curated=doc.querySelector('#curated');if(curated)firstParty=trustedRows(JSON.parse(curated.textContent),base);
  await render();
});
$(".skip").addEventListener("click", (event) => {
  event.preventDefault(); $("#content").focus(); $("#content").scrollIntoView();
});
// Reading and downloading the field guide require no JavaScript.
updateEdition();render();
function settled(){delete document.documentElement.dataset.sessionPending;sessionReady();}
if(!ready)settled();
if (ready) {
  const authTimer=setTimeout(()=>{if(loadingAuth){loadingAuth=false;authError=true;render();settled();}},12000);
  import("./account.js")
    .then(async (module) => {
      api = module;
      await module.connect(
        config,
        (session) => {
          clearTimeout(authTimer);const old = user; authError = false;
          user = session;
          loadingAuth = false;
          if (old && (old.uid!==user?.uid || (old.ready && !user?.ready) || (old.admin && !user?.admin)) && sheet.open) sheet.close();
          if(old?.uid!==user?.uid){likes.reset();warmAt=0;}
          syncHearts();if(!user || user.handle || user.profileStatus!=='checking')settled();
          if (["edit","submit"].includes(route()) && old?.ready && user?.ready && old.uid===user.uid) { $("#account span").textContent=user.label;return; }
          if (["moderation","admin","account","desk","submit","review","edit","submission","post"].includes(route())) render();
          else
            $("#account span").textContent = user
              ? user.label
              : "Account";
        },
        (message) => {
          clearTimeout(authTimer);if(sheet.open)sheet.close();toast(message); authError = !api;
          user = null;
          loadingAuth = false;
          render();settled();
        },
      );
    })
    .catch(() => {
      authError = true;
      loadingAuth = false;
      render();settled();
    });
}
