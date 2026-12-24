import {el,btn,issue,formFlow} from './dom.js';
import {personCredit} from './hearts.js';
import {githubId, firebaseUid} from './community.js';
import {validGitHub} from './catalog.js';

export function moderation({api, session, modal, close, render, toast}) {
  function actions(uid, restricted) {
    const tools=el('div',{class:'row-actions'});
    if (session()?.uid===uid || !firebaseUid(uid)) return tools;
    tools.append(btn(restricted===true?'Restore mod access…':'Mod access…',e=>present(e,'Mod access',b=>modAccess(uid,b))),btn('Registration IP…',e=>present(e,'Registration IP',b=>registration(uid,b))));
    return tools;
  }
  async function present(event,title,prepare) {
    const button=event.currentTarget,operator=session()?.uid,box=el('div',{});if(!session()?.admin)return;
    button.disabled=true;button.setAttribute('aria-busy','true');let timeout;
    try {
      await Promise.race([prepare(box),new Promise((_,reject)=>timeout=setTimeout(()=>reject(Error('Account service unavailable. Please retry.')),13000))]);
      if(button.isConnected && session()?.admin && session().uid===operator)modal(title,box);
    }catch(e){if(button.isConnected)toast(issue(e));}
    finally{clearTimeout(timeout);button.removeAttribute('aria-busy');button.disabled=false;}
  }
  async function modAccess(uid,box) {
    try {
      const blocked=await api().restriction(uid);
      const f=el('form',{},el('button',{type:'submit',class:'button primary'},blocked?'Restore submissions':'Restrict submissions'));
      box.replaceChildren(el('p',{},blocked?'This account cannot submit new mods or edits.':'Stop this account from submitting new mods or editing its listings. It can still sign in and like mods.'),
        formFlow(f,async()=>{await api().setRestriction(uid,!blocked);if(box.isConnected)close();toast(blocked?'Mod access restored.':'Mod submissions restricted.');render();}));
    } catch(e) {box.textContent=issue(e);}
  }
  async function registration(uid,box) {
    try {
      const status=await api().call('registrationBlock',{uid,action:'status'},{timeout:12000});
      if(!status?.blocked && !status?.canBlock){box.textContent='No recent server-verified sign-in network, or the registration hook is not active. No IP block was added.';return;}
      const blocked=status.blocked===true;
      const f=el('form',{},el('button',{type:'submit',class:'button primary'},blocked?'Remove registration block':'Block new accounts from this IP'));
      box.replaceChildren(el('p',{},blocked?'A registration block is saved for this account’s verified network. Remove it to allow new registrations from that address.':
        'Block new account creation from the last server-verified sign-in IP. Existing accounts can still sign in or submit mods. This also affects people who share that IP.'),
        formFlow(f,async()=>{const result=await api().call('registrationBlock',{uid,action:blocked?'remove':'block',observedAt:status.observedAt});
          if(result?.blocked!==!blocked)throw Error('The service did not confirm the change.');
          if(box.isConnected)close();toast(blocked?'Registration block removed.':'Registration block saved.');}));
    } catch {box.textContent='The trusted registration service is unavailable. No IP block was changed.';}
  }
  async function directory(view,current) {
    const status=el('p',{role:'status'},'Reading site accounts…'),list=el('ul',{class:'people member-list'}),more=el('div',{class:'row-actions'});
    view.append(el('div',{class:'tools'},el('a',{class:'button primary',href:'/moderation/submissions/'},'All submitted mods'),btn('Refresh',render)),
      el('section',{class:'pane'},el('h2',{},'All accounts'),status,list,more));
    const people=new Map();let restricted={},next=null;
    function paint() {
      const rows=[...people.entries()].sort(([,a],[,b])=>(b.joinedAt||0)-(a.joinedAt||0));
      list.replaceChildren(...rows.map(([uid,p])=>el('li',{},
        personCredit(p.githubId,validGitHub(p.username)?p.username:null),
        el('small',{},!p.profile?'Authentication account · no saved site profile':p.joinedAt?'Joined '+new Date(p.joinedAt).toLocaleDateString():'Saved site profile'),
        el('small',{},'Account ID: '+uid),restricted[uid]?el('strong',{},'Mod submissions restricted'):null,actions(uid,restricted[uid]))));
    }
    async function loadAuth() {
      more.replaceChildren();status.textContent=`${people.size} accounts shown · Checking Authentication…`;
      try {
        const d=await api().call('listSiteAccounts',next?{pageToken:next}:{},{timeout:12000});if(!current())return;
        if(!Array.isArray(d?.users))throw Error('Invalid account page.');
        for(const a of d.users) if(firebaseUid(a.uid)&&!people.has(a.uid))people.set(a.uid,{githubId:githubId(a.githubId)?a.githubId:null,joinedAt:a.joinedAt});
        next=d.next || null;paint();status.textContent=`${people.size} ${people.size===1?'account':'accounts'}`+(next?' shown':' · Complete');
        if(next)more.append(btn('Load more accounts',loadAuth));
      } catch {if(current()){status.textContent=`${people.size} saved site profiles shown. Accounts without a profile could not be checked.`;more.append(btn('Retry Authentication list',loadAuth));}}
    }
    try {
      const saved=await api().members();if(!current())return;restricted=saved.restricted;
      for(const [uid,p] of Object.entries(saved.profiles))if(firebaseUid(uid))people.set(uid,{...p,profile:true});
      paint();await loadAuth();
    } catch(e){if(current()){status.textContent='Account directory unavailable. '+issue(e);more.append(btn('Retry',render));}}
  }
  return {directory,actions};
}
