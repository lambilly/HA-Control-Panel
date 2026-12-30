// 一键把模拟器全部页面按顺序截成 480x480 PNG（用于 README 画廊）
// 用法：node tools/capture_screens.mjs [输出目录]
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const PORT = 9334;
const HERE = path.dirname(fileURLToPath(import.meta.url));
const URL_ = 'file:///' + path.resolve(HERE, '..', 'preview', 'index.html').replace(/\\/g, '/').replace(/ /g, '%20');
const OUT = path.resolve(process.argv[2] || path.join(HERE, '..', '..', 'docs', 'screenshots'));

// 顺序 = 用户实际使用动线：首次接入 → 启动 → 首页 → 场景 → 灯光 → 窗帘 → 空调 → 音乐 → 设置 → 待机
const PAGES = [
  ['provision_page', '01_provision'], ['boot_page', '02_boot'], ['home_page', '03_home'],
  ['scene_page', '04_scene'],
  ['light_page', '05_light'], ['light_keting_page', '06_light_living'], ['light_canting_page', '07_light_dining'],
  ['light_zhuwu_page', '08_light_master'], ['light_ciwo_page', '09_light_second'], ['light_shufang_page', '10_light_study'],
  ['light_yangtai_page', '11_light_balcony'],
  ['curtain_page', '12_curtain'], ['cab_0_page', '13_curtain_dining'], ['cab_1_page', '14_curtain_study'],
  ['cab_2_page', '15_curtain_master'], ['cab_3_page', '16_curtain_second'], ['cab_4_page', '17_curtain_balcony_l'],
  ['cab_5_page', '18_curtain_balcony_r'],
  ['ac_0_page', '19_ac_living'], ['ac_1_page', '20_ac_master'], ['ac_2_page', '21_ac_second'], ['ac_3_page', '22_ac_study'],
  ['player_music_page', '23_music'],
  ['settings_page', '24_settings'], ['settings_display', '25_settings_display'], ['settings_standby', '26_settings_standby'],
  ['settings_personal', '27_settings_personal'], ['settings_sound', '28_settings_sound'],
  ['settings_system', '29_settings_system'], ['settings_hardware', '30_settings_hardware'],
  ['env_page', '31_standby'],
];

const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const chrome = spawn(CHROME, ['--headless=new', '--disable-gpu', '--hide-scrollbars',
  `--remote-debugging-port=${PORT}`, '--window-size=1100,1000', '--force-device-scale-factor=1', 'about:blank'], { stdio: 'ignore' });
async function getWs() {
  for (let i = 0; i < 60; i++) {
    try {
      const r = await fetch(`http://127.0.0.1:${PORT}/json`);
      const a = await r.json();
      const t = a.find(x => x.type === 'page');
      if (t) return t.webSocketDebuggerUrl;
    } catch (e) {}
    await sleep(200);
  }
  throw new Error('no chrome ws');
}
let id = 0; const pend = new Map(); const errs = [];
function send(ws, method, params = {}) {
  const i = ++id; ws.send(JSON.stringify({ id: i, method, params }));
  return new Promise((res, rej) => pend.set(i, { res, rej }));
}
try {
  fs.mkdirSync(OUT, { recursive: true });
  const ws = new WebSocket(await getWs());
  await new Promise(r => ws.onopen = r);
  ws.onmessage = (ev) => {
    const m = JSON.parse(ev.data);
    if (m.id && pend.has(m.id)) { pend.get(m.id).res(m.result || m); pend.delete(m.id); }
    else if (m.method === 'Runtime.exceptionThrown') errs.push('EXC ' + (m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text));
    else if (m.method === 'Runtime.consoleAPICalled' && ['error', 'warning'].includes(m.params.type)) errs.push(m.params.type.toUpperCase() + ' ' + m.params.args.map(a => a.value ?? a.description ?? '').join(' '));
  };
  await send(ws, 'Runtime.enable');
  await send(ws, 'Page.enable');
  await send(ws, 'Page.navigate', { url: URL_ });
  await sleep(2000);
  // 等字体就绪
  await send(ws, 'Runtime.evaluate', { expression: 'document.fonts.ready', awaitPromise: true });
  for (const [pid, name] of PAGES) {
    const r = await send(ws, 'Runtime.evaluate', {
      expression: `(()=>{ if(!MODEL.pages.some(p=>p.id==='${pid}')) return 'missing'; showPage('${pid}'); const b=document.getElementById('screen').getBoundingClientRect(); return JSON.stringify({x:b.x,y:b.y,w:b.width,h:b.height}); })()`,
      returnByValue: true,
    });
    const v = r.result?.value;
    if (v === 'missing') { console.error('MISSING page', pid); continue; }
    const b = JSON.parse(v);
    await sleep(350);
    const shot = await send(ws, 'Page.captureScreenshot', {
      format: 'png',
      clip: { x: Math.round(b.x), y: Math.round(b.y), width: Math.round(b.w), height: Math.round(b.h), scale: 1 },
    });
    fs.writeFileSync(path.join(OUT, name + '.png'), Buffer.from(shot.data, 'base64'));
    console.log('saved', name, `${Math.round(b.w)}x${Math.round(b.h)}`);
  }
  console.log('errors:', errs.length ? errs.slice(0, 8) : 'none');
  ws.close();
} catch (e) { console.error('FAIL', e.message); }
finally { chrome.kill(); }
