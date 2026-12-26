import { spawn } from 'node:child_process';
const CHROME='C:/Program Files/Google/Chrome/Application/chrome.exe';
const PORT=9334;
const url='file:///D:/HA%20Control%20Panel/hcp_firmware/preview/index.html';
const expr=process.argv[2]||'1';
const chrome=spawn(CHROME,['--headless=new','--disable-gpu',`--remote-debugging-port=${PORT}`,'--window-size=1100,1000','about:blank'],{stdio:'ignore'});
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
let id=0; const pend=new Map();
function send(ws,method,params={}){const i=++id;ws.send(JSON.stringify({id:i,method,params}));return new Promise((res,rej)=>pend.set(i,{res,rej}));}
try{
 let wsUrl;
 for(let i=0;i<50;i++){try{const r=await fetch(`http://127.0.0.1:${PORT}/json`);const a=await r.json();const t=a.find(x=>x.type==='page');if(t){wsUrl=t.webSocketDebuggerUrl;break;}}catch(e){} await sleep(200);}
 const ws=new WebSocket(wsUrl); await new Promise(r=>ws.onopen=r);
 ws.onmessage=ev=>{const m=JSON.parse(ev.data); if(m.id&&pend.has(m.id)){pend.get(m.id).res(m.result||m);pend.delete(m.id);}};
 await send(ws,'Page.enable'); await send(ws,'Runtime.enable');
 await send(ws,'Page.navigate',{url}); await sleep(1500);
 const r=await send(ws,'Runtime.evaluate',{expression:expr,awaitPromise:true,returnByValue:true});
 console.log(JSON.stringify(r.result?.value ?? r,null,1).slice(0,4000));
 if(r.exceptionDetails) console.log('EXC', JSON.stringify(r.exceptionDetails).slice(0,600));
 ws.close();
}catch(e){console.error('FAIL',e.message);}finally{chrome.kill();}
