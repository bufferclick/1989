// Only serve the public build; no source, operator files or publisher API on the preview port.
import http from 'node:http';import path from 'node:path';import {readFile,realpath} from 'node:fs/promises';import {fileURLToPath} from 'node:url';
const root=await realpath(fileURLToPath(new URL('dist/',import.meta.url)));
const mime={'.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8','.css':'text/css; charset=utf-8','.svg':'image/svg+xml','.json':'application/json','.apk':'application/vnd.android.package-archive'};
http.createServer(async(req,res)=>{try{
 if(!['GET','HEAD'].includes(req.method))return res.writeHead(405).end();
 const url=new URL(req.url,'http://preview.invalid');if(/^\/(mods|admin|account)$/.test(url.pathname))return res.writeHead(308,{Location:url.pathname+'/'+url.search}).end();
 const name=decodeURIComponent(url.pathname.slice(1));if(name.split('/').some(p=>p.startsWith('.')))throw Error();
 const file=await realpath(path.join(root,name,url.pathname.endsWith('/')?'index.html':''));if(!file.startsWith(root+path.sep))throw Error();
 const data=await readFile(file);const headers={'Content-Type':mime[path.extname(file)]||'application/octet-stream','Content-Length':data.length,'Referrer-Policy':'no-referrer','X-Content-Type-Options':'nosniff'};
 if(/\.(apk|roto|exe)$/.test(file))headers['Content-Disposition']=`attachment; filename="${path.basename(file)}"`;
 res.writeHead(200,headers).end(req.method==='HEAD'?undefined:data);
}catch{res.writeHead(404).end('Not found');}}).listen(Number(process.env.PORT||4173),'0.0.0.0',()=>console.log('Serving 1989 public downloads and mod catalogue'));
