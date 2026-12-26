// Headless Chrome CDP 截图小工具：node _shot.mjs <out.png> <hashPage> [js] [theme]
import { spawn } from 'node:child_process';
import fs from 'node:fs';
const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const PORT = 9333;
const url = 'file:///D:/HA%20Control%20Panel/hcp_firmware/preview/index.html';
const out = process.argv[2];
const page = process.argv[3] || '';
const js = process.argv[4] || '';
const chrome = spawn(CHROME, ['--headless=new', '--disable-gpu', '--hide-scrollbars', `--remote-debugging-port=${PORT}`, '--window-size=1100,1000', '--force-device-scale-factor=1', 'about:blank'], { stdio: 'ignore' });
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
async function getWs() {
  for (let i = 0; i < 50; i++) {
    try { const r = await fetch(`http://127.0.0.1:${PORT}/json`); const a = await r.json(); const t = a.find(x => x.type === 'page'); if (t) return t.webSocketDebuggerUrl; } catch (e) {}
    await sleep(200);
  }
  throw new Error('no chrome ws');
}
let id = 0; const pend = new Map(); const errs = [];
function send(ws, method, params = {}) { const i = ++id; ws.send(JSON.stringify({ id: i, method, params })); return new Promise((res, rej) => pend.set(i, { res, rej })); }
try {
  const ws = new WebSocket(await getWs());
  await new Promise(r => ws.onopen = r);
  ws.onmessage = (ev) => {
    const m = JSON.parse(ev.data);
    if (m.id && pend.has(m.id)) { pend.get(m.id).res(m.result || m); pend.delete(m.id); }
    else if (m.method === 'Runtime.exceptionThrown') errs.push('EXC ' + (m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text));
    else if (m.method === 'Runtime.consoleAPICalled' && ['error', 'warning'].includes(m.params.type)) errs.push(m.params.type.toUpperCase() + ' ' + m.params.args.map(a => a.value ?? a.description ?? '').join(' '));
  };
  await send(ws, 'Runtime.enable'); await send(ws, 'Page.enable');
  await send(ws, 'Page.navigate', { url: url + (page ? '#' + page : '') });
  await sleep(1500);
  if (js) { const r = await send(ws, 'Runtime.evaluate', { expression: js, awaitPromise: true, returnByValue: true }); if (r.exceptionDetails) errs.push('EVAL ' + JSON.stringify(r.exceptionDetails).slice(0, 300)); else console.log('eval ->', JSON.stringify(r.result?.value)); await sleep(700); }
  const shot = await send(ws, 'Page.captureScreenshot', { format: 'png' });
  fs.writeFileSync(out, Buffer.from(shot.data, 'base64'));
  console.log('saved', out, 'errors:', errs.length ? errs.slice(0, 8) : 'none');
  ws.close();
} catch (e) { console.error('FAIL', e.message); }
finally { chrome.kill(); }
