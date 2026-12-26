'use strict';
const {app, BrowserWindow, dialog, ipcMain, session, Menu} = require('electron');
const {execFile} = require('node:child_process');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const entry = path.join(__dirname, 'ui', 'index.html');
const allowedURL = pathToFileURL(entry).href;
let win, project, projectFile = '', thumbnail = '', busy = false;
const fields = new Set(['modTitle','modId','creator','version','apkName','appName','bundleId']);
function worker(request) {
  // One fixed executable, no shell, no arguments or disk paths supplied by the renderer.
  const executable = app.isPackaged ? path.join(process.resourcesPath,'engine','roto-engine.exe') : (process.platform==='win32'?'python':'python3');
  const args = app.isPackaged ? [] : [path.join(__dirname,'..','tools','editor_engine.py')];
  return new Promise((resolve,reject)=>{
    const child=execFile(executable,args,{windowsHide:true,encoding:'utf8',timeout:60000,maxBuffer:1024*1024},(err,stdout)=>{
      if(err)return reject(Error('The compiler engine could not finish. Check your project folder and try again.'));
      try {const reply=JSON.parse(stdout);if(reply.error)throw Error(reply.error);resolve(reply.value);}catch(e){reject(e);}
    });
    child.stdin.on('error',()=>{});child.stdin.end(JSON.stringify(request));
  });
}
const filter = (name,...extensions)=>[{name,extensions}];
async function choose(title,filters,folder=false) {
  const r=await dialog.showOpenDialog(win,{title,properties:[folder?'openDirectory':'openFile'],...(filters?{filters}:{})});
  return r.canceled?'':r.filePaths[0];
}
async function saveAs(title,defaultPath,filters) {
  const r=await dialog.showSaveDialog(win,{title,defaultPath,filters});return r.canceled?'':r.filePath;
}
function state(note='') {
  return {fields:Object.fromEntries([...fields].filter(k=>k in project).map(k=>[k,project[k]])),legacy:project.schema===1,
    bundleUuid:project.bundleUuid,folder:project.modFolder,icon:project.iconFile?path.basename(project.iconFile):'',thumbnail,
    projectFile:path.basename(projectFile),note};
}
async function handle(action,edits) {
  if(action==='read')return state();
  if(!edits || typeof edits!=='object'||Object.keys(edits).some(k=>!fields.has(k)||typeof edits[k]!=='string'||edits[k].length>512))throw Error('Invalid project settings.');
  const p={...project,...edits};if(project.schema===1)delete p.modTitle;
  let file, note='';
  switch(action) {
    case 'new': project=await worker({action:'new'});projectFile='';thumbnail='';return state('New project. Choose a source folder.');
    case 'open':
      file=await choose('Open project',filter('1989 project','1989project'));if(!file)return state();
      {const next=await worker({action:'open',path:file});const img=next.iconFile?await worker({action:'thumbnail',path:next.iconFile}).catch(()=> ''):'';
       projectFile=file;project=next;thumbnail=img;return state('Opened '+path.basename(file));}
    case 'folder': {
      file=await choose('Choose a mod source folder',null,true);if(!file)break;
      // Import authored metadata, but keep user-entered fields when the new folder is empty.
      const seed=await worker({action:'folder',path:file,project:p});
      if(project.schema===1){p.modFolder=seed.modFolder;}else{
        Object.assign(p,seed);
      }
      note='Source folder connected.';break;
    }
    case 'icon': file=await choose('Choose a game icon',filter('Still image','png','jpg','jpeg','webp'));if(file){thumbnail=await worker({action:'thumbnail',path:file});p.iconFile=file;note='Game icon selected.';}break;
    case 'clearIcon':p.iconFile='';thumbnail='';note='The original game icon will be used.';break;
    case 'save': file=await saveAs('Save project',projectFile||'Untitled.1989project',filter('1989 project','1989project'));if(file){await worker({action:'save',project:p,path:file});projectFile=file;note='Saved '+path.basename(file);}break;
    case 'build':
      if(!projectFile){const saved=await saveAs('Save this mod’s update identity first','Untitled.1989project',filter('1989 project','1989project'));if(!saved)break;await worker({action:'save',project:p,path:saved});projectFile=saved;}
      file=await saveAs('Build a new ROTO file',p.modId+'.roto',filter('ROTO mod','roto'));if(file){const n=await worker({action:'build',project:p,path:file});note='Built '+path.basename(file)+' · '+n+' overlay '+(n===1?'file.':'files.');}break;
    default:throw Error('Unknown action.');
  }
  project=p;return state(note);
}
app.whenReady().then(async()=>{
  const i=process.argv.indexOf('--project');
  if(i!==-1){try {if(!process.argv[i+1]||!process.argv[i+2])throw Error('Expected a project and a new .roto path.');
    const p=await worker({action:'open',path:path.resolve(process.argv[i+1])});await worker({action:'build',project:p,path:path.resolve(process.argv[i+2])});app.exit(0);
  }catch(e){console.error(e.message);app.exit(1);}return;}
  Menu.setApplicationMenu(null);
  session.defaultSession.setPermissionRequestHandler((_wc,_perm,cb)=>cb(false));
  session.defaultSession.webRequest.onBeforeRequest({urls:['http://*/*','https://*/*']},(_d,cb)=>cb({cancel:true}));
  win=new BrowserWindow({width:1080,height:820,minWidth:700,minHeight:560,show:false,backgroundColor:'#f5f5f5',icon:path.join(__dirname,'ui','icon.ico'),
    webPreferences:{preload:path.join(__dirname,'preload.cjs'),sandbox:true,contextIsolation:true,nodeIntegration:false,webviewTag:false}});
  win.webContents.setWindowOpenHandler(()=>({action:'deny'}));win.webContents.on('will-navigate',event=>event.preventDefault());
  project=await worker({action:'new'});
  ipcMain.handle('project',async(event,action,edits)=>{
    if(event.sender!==win.webContents||event.senderFrame!==win.webContents.mainFrame||event.senderFrame.url!==allowedURL||busy)return {error:'Project unavailable.'};
    busy=true;try{return await handle(action,edits);}catch(e){return {error:e.message};}finally{busy=false;}
  });
  win.once('ready-to-show',()=>win.show());await win.loadFile(entry);
}).catch(e=>{dialog.showErrorBox('1989 ROTO Compiler',e.message);app.exit(1);});
app.on('window-all-closed',()=>app.quit());
