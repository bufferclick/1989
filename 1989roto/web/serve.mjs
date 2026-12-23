import http from 'node:http';import path from 'node:path';import {readFile,realpath,stat} from 'node:fs/promises';import {fileURLToPath} from 'node:url';
const root=await realpath(fileURLToPath(new URL('dist/',import.meta.url)));
const mime={'.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8','.css':'text/css; charset=utf-8','.svg':'image/svg+xml','.json':'application/json','.apk':'application/vnd.android.package-archive'};
http.createServer(async(req,res)=>{try{
 if(!['GET','HEAD'].includes(req.method))return res.writeHead(405).end();const u=new URL(req.url,'http://preview.invalid'),name=decodeURIComponent(u.pathname.slice(1));if(name.split('/').some(v=>v.startsWith('.')))throw Error();
 let file=await realpath(path.join(root,name));if(file!==root&&!file.startsWith(root+path.sep))throw Error();if((await stat(file)).isDirectory()){if(!u.pathname.endsWith('/'))return res.writeHead(308,{Location:u.pathname+'/'+u.search}).end();file=await realpath(path.join(file,'index.html'));}
 if(!file.startsWith(root+path.sep))throw Error();const data=await readFile(file);res.writeHead(200,{'Content-Type':mime[path.extname(file)]||'application/octet-stream','Content-Length':data.length,'Referrer-Policy':'no-referrer','X-Content-Type-Options':'nosniff'}).end(req.method==='HEAD'?undefined:data);
}catch{res.writeHead(404,{'Content-Type':'text/html; charset=utf-8'}).end(req.method==='HEAD'?undefined:await readFile(path.join(root,'404.html')));}}).listen(Number(process.env.PORT||4173),'0.0.0.0',()=>console.log('Serving public mod pages and guides'));
