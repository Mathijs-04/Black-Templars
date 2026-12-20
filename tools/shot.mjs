// Screenshots of the live page in headless Chrome: node tools/shot.mjs out.png [--size 1600x900] [--dpr 1] [--wait 9] [--js "code"] [--after 1] [--url ...]
import { spawn } from 'node:child_process'; import { mkdtempSync, rmSync, writeFileSync } from 'node:fs'; import { tmpdir } from 'node:os'; import { join } from 'node:path';
const a = process.argv.slice(2), o = (n, d) => { const i = a.indexOf('--' + n); return i < 0 ? d : a.splice(i, 2)[1]; };
const [w, h] = o('size', '1600x900').split('x').map(Number), dpr = +o('dpr', 1), wait = +o('wait', 9), js = o('js', ''), after = +o('after', 1), url = o('url', 'http://localhost:8790/');
const sleep = s => new Promise(r => setTimeout(r, s * 1000)), port = 9300 + Math.floor(Math.random() * 600), dir = mkdtempSync(join(tmpdir(), 'shrine-'));
const b = spawn('C:/Program Files/Google/Chrome/Application/chrome.exe', ['--headless=new', `--remote-debugging-port=${port}`, `--user-data-dir=${dir}`, '--mute-audio', '--hide-scrollbars', '--use-angle=d3d11', '--enable-gpu', `--window-size=${w},${h}`, 'about:blank'], { stdio: 'ignore' });
try {
  let t; for (let i = 0; i < 60 && !t; i++) { try { t = (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find(t => t.type === 'page'); } catch { await sleep(.2); } }
  const ws = new WebSocket(t.webSocketDebuggerUrl); await new Promise(r => ws.onopen = r); let id = 0; const p = new Map();
  ws.onmessage = m => { const d = JSON.parse(m.data); if (d.id) p.get(d.id)(d.result ?? d.error); else if (d.method === 'Runtime.exceptionThrown') console.log('EXCEPTION', d.params.exceptionDetails.exception?.description); else if (d.method === 'Runtime.consoleAPICalled') console.log(d.params.type, d.params.args.map(x => x.value ?? x.description).join(' ')); };
  const send = (method, params = {}) => new Promise(r => { p.set(++id, r); ws.send(JSON.stringify({ id, method, params })); });
  await send('Runtime.enable'); await send('Page.enable'); await send('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: dpr, mobile: w < 600 }); await send('Page.navigate', { url }); await sleep(wait);
  if (js) { const r = await send('Runtime.evaluate', { expression: js, awaitPromise: true, userGesture: true, returnByValue: true }); console.log('js:', r.exceptionDetails?.exception?.description ?? r.result?.value); await sleep(after); }
  writeFileSync(a[0], Buffer.from((await send('Page.captureScreenshot', { format: 'png' })).data, 'base64')); ws.close();
} finally { b.kill(); await sleep(.5); try { rmSync(dir, { recursive: true, force: true }); } catch {} }
