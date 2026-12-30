// node shot.cjs outdir t1 t2 ...   (prova de quadros)
const{chromium}=require('playwright'),http=require('http'),fs=require('fs'),path=require('path');
const root=__dirname+'/web',mt={'.html':'text/html','.js':'text/javascript','.json':'application/json','.css':'text/css','.jpg':'image/jpeg','.png':'image/png','.woff2':'font/woff2'};
(async()=>{const[,,out,...ts]=process.argv;fs.mkdirSync(out,{recursive:true});const sv=http.createServer((q,r)=>{const f=path.join(root,decodeURIComponent(q.url.split('?')[0]));fs.readFile(f,(e,d)=>{if(e){r.writeHead(404);r.end();}else{r.writeHead(200,{'content-type':mt[path.extname(f)]||'application/octet-stream'});r.end(d);}})}).listen(0);
const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-lcd-text']});const p=await b.newPage({viewport:{width:1080,height:1920}});p.on('console',m=>m.type()==='error'&&console.log('ERR',m.text()));p.on('pageerror',e=>console.log('PE',e.message));
await p.goto(`http://localhost:${sv.address().port}/film.html`);await p.waitForFunction('window.ready||window.err',null,{timeout:60000});const er=await p.evaluate('window.err');if(er){console.log(er);process.exit(1);}
for(const t of ts){const a=Date.now();await p.evaluate(t=>window.seek(t),+t);const m=Date.now();await p.screenshot({path:`${out}/${(+t).toFixed(2).padStart(6,'0')}.jpg`,type:'jpeg',quality:92});if(process.env.V)console.log(t,m-a,Date.now()-m);}
await b.close();sv.close();})().catch(e=>{console.log(e);process.exit(1)});
