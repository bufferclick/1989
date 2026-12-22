// Isolated UI contract test. Bundle the real account adapter against test-only Firebase drivers.
// Every request is local/intercepted. This tests forms/session/profile flow, NOT a Firebase deployment.
import {checkFrame} from './monochrome.mjs';
import {build} from 'esbuild';import {chromium} from 'playwright-core';import assert from 'node:assert/strict';
const mock={
 'firebase/app':`export const initializeApp=cfg=>cfg;`,
 'firebase/auth':`
 const s=window.__accounts;const auth={currentUser:null};let listener;
 function user(h){return {uid:'fixture-'+h,email:h+'@users.1989.invalid',getIdTokenResult:async()=>({claims:{},signInProvider:'password'})};}
 export const getAuth=()=>auth, browserLocalPersistence={},setPersistence=async()=>{};
 export const onIdTokenChanged=(_,fn)=>{listener=fn;let h=localStorage.getItem('session');auth.currentUser=h?user(h):null;queueMicrotask(()=>fn(auth.currentUser));};
 async function enter(email,pw,create){let h=email.split('@')[0], names=s.names();if(create===names.includes(h))throw Object.assign(Error('Cannot enter.'),{code:create?'auth/email-already-in-use':'auth/invalid-credential'});
 if(create){names.push(h);s.setNames(names);}s.seen('auth',Object.keys({email,pw}));localStorage.setItem('session',h);auth.currentUser=user(h);listener(auth.currentUser);return {user:auth.currentUser};}
 export const createUserWithEmailAndPassword=(_,e,p)=>enter(e,p,true),signInWithEmailAndPassword=(_,e,p)=>enter(e,p,false);
 export const signOut=async()=>{auth.currentUser=null;localStorage.removeItem('session');listener(null);};`,
 'firebase/functions':`export const getFunctions=()=>({}),httpsCallable=(_,name)=>async data=>{
 const s=window.__accounts; s.seen(name,Object.keys(data)); if(name!=='syncProfile')throw Error('Unexpected function');
 const h=localStorage.getItem('session');if(!h)throw Error('No session');const profiles=s.profiles();profiles['fixture-'+h]??={username:h,joinedAt:1700000000000};s.save(profiles);return {data:{username:h}};};`,
 'firebase/database':`export const serverTimestamp=()=>1700000000000,set=async (path,data)=>{const s=window.__accounts;const [area,id]=path.split('/'); if(area!=='profiles'||id!=='fixture-'+localStorage.getItem('session'))throw Error('Not owner');const profiles=s.profiles(); if(id in profiles)throw Error('Immutable');profiles[id]=data;s.save(profiles);s.seen(path,Object.keys(data));},getDatabase=()=>({}),ref=(_,path)=>path,get=async path=>{const s=window.__accounts;s.seen(path,[]);const [area,uid]=path.split('/');if(uid!=='fixture-'+localStorage.getItem('session'))throw Error('Permission denied');return {val:()=>area==='profiles'?s.profiles()[uid]:null};};`};
const {outputFiles}=await build({entryPoints:[new URL('../src/account.js',import.meta.url).pathname],bundle:true,format:'esm',write:false,plugins:[{name:'isolated-account-drivers',setup(b){b.onResolve({filter:/^firebase\//},x=>({path:x.path,namespace:'fixture'}));b.onLoad({filter:/.*/,namespace:'fixture'},x=>({contents:mock[x.path],loader:'js'}));}}]});
const browser=await chromium.launch({headless:true,executablePath:process.env.CHROME_BIN});try{
 const page=await browser.newPage();const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.addInitScript(()=>{const json=(k,f)=>JSON.parse(localStorage.getItem(k)||f),put=(k,v)=>localStorage.setItem(k,JSON.stringify(v));window.__accounts={names:()=>json('names','[]'),setNames:v=>put('names',v),profiles:()=>json('records','{}'),save:v=>put('records',v),seen:(path,keys)=>put('events',[...json('events','[]'),{path,keys}])};});
 await page.route('https://**/*',r=>r.abort());await page.route('**/public-config.js',r=>r.fulfill({contentType:'text/javascript',body:"window.ROTO_CONFIG={apiKey:'test-web-key',appId:'test-web-app',region:'europe-west1'};"}));
 await page.route('**/assets/account-*.js',r=>r.fulfill({contentType:'text/javascript',body:outputFiles[0].text}));
 await page.goto('http://127.0.0.1:4173/account/');await page.getByRole('button',{name:'Create an account',exact:true}).click();const d=page.getByRole('dialog');
 await d.getByLabel('Username').fill('buffer');await d.getByRole('button',{name:'Next',exact:true}).click();await d.getByRole('alert').filter({hasText:'reserved'}).waitFor();await checkFrame(page,'Account error dialog');
 await d.getByLabel('Username').fill('Tester');await d.getByRole('button',{name:'Next',exact:true}).click();const password=d.getByLabel('Password',{exact:true});await password.fill('local-test-only-password');await d.getByRole('button',{name:'Show password'}).click();assert.equal(await password.getAttribute('type'),'text');await d.getByRole('button',{name:'Hide password'}).click();assert.equal(await password.getAttribute('type'),'password');await d.getByRole('button',{name:'Create account',exact:true}).click();await page.getByRole('heading',{name:'@tester'}).waitFor();await page.getByText('Member since').waitFor();
 await page.reload();await page.getByRole('heading',{name:'@tester'}).waitFor();await page.getByRole('button',{name:'Sign out'}).click();await page.getByRole('button',{name:'Sign in',exact:true}).click();await d.getByLabel('Username').fill('tester');await d.getByLabel('Password').fill('local-test-only-password');await d.getByRole('button',{name:'Sign in',exact:true}).click();await page.getByRole('heading',{name:'@tester'}).waitFor();
 await page.goto('http://127.0.0.1:4173/admin/');await page.getByText('This account does not have access.',{exact:false}).waitFor();assert(!await page.getByRole('button',{name:'Post announcement'}).count());
 const state=await page.evaluate(()=>({records:window.__accounts.profiles(),events:JSON.parse(localStorage.getItem('events'))}));assert.deepEqual(state.records,{'fixture-tester':{username:'tester',joinedAt:1700000000000}});assert(state.events.some(e=>e.path==='profiles/fixture-tester'));assert(state.events.filter(e=>e.path!=='auth').every(e=>e.keys.every(k=>k==='username'||k==='joinedAt')));assert.deepEqual(errors,[]);
 console.log('Isolated account UI: reserved handle, registration, saved profile read, reload persistence, sign-out/sign-in, denied staff access; no password sent to callable or database.');
}finally{await browser.close();}
