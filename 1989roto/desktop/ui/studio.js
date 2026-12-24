'use strict';
const $=s=>document.querySelector(s), form=$('#editor'), note=$('#note');let locked=false,dirty=false;
function edits(){return Object.fromEntries(new FormData(form));}
function name(){ $('#previewName').textContent=form.elements.appName.value.trim()||'Granny: Legacy'; }
function paint(s){for(const [k,v] of Object.entries(s.fields))form.elements[k].value=v;$('#titleField').hidden=s.legacy;form.elements.modTitle.disabled=s.legacy;
  $('#bundleUUID').textContent=s.bundleUuid;$('#doc').textContent=s.projectFile||(s.legacy?'Legacy project':'Untitled');$('#folder').textContent=s.folder||'No folder selected';$('#folder').title=s.folder;
  $('#imageName').textContent=s.icon||'Original game icon';const image=$('#icon');if(s.thumbnail){image.src=s.thumbnail;}else{image.removeAttribute('src');}
  image.hidden=!s.thumbnail;$('#original').hidden=!!s.thumbnail;$('[data-do="clearIcon"]').hidden=!s.icon;name();if(s.note)note.textContent=s.note;}
async function perform(action){if(locked)return;
  if((action==='save'||action==='build')&&!form.reportValidity())return;
  if(dirty&&['new','open'].includes(action)&&!confirm('Discard unsaved project settings?'))return;
  locked=true;const buttons=[...document.querySelectorAll('button')];buttons.forEach(b=>b.disabled=true);note.classList.remove('alert');
  try{const reply=await window.studio.project(action,edits());if(reply.error)throw Error(reply.error);paint(reply);if(reply.note){if(['new','open','save'].includes(action))dirty=false;else if(['folder','icon','clearIcon'].includes(action))dirty=true;}}
  catch(e){note.textContent=e.message;note.classList.add('alert');}finally{buttons.forEach(b=>b.disabled=false);locked=false;}}
form.addEventListener('submit',e=>e.preventDefault());form.addEventListener('input',()=>{dirty=true;name();note.textContent='Unsaved project settings.';});document.addEventListener('click',e=>{const b=e.target.closest('button[data-do]');if(b)perform(b.dataset.do);});perform('read');
