// Records EVERYTHING the maze pushes (room signs, hidden CO2, temps, announcements, regions) into wslog.jsonl.
// Run at the very START and keep it running:  setsid nohup node wslog.mjs > wslog.out 2>&1 &   (env MAZE_TOKEN, MAZE_WORLD)
// Node 22+ (built-in WebSocket). Reconnects with backoff. regions_full.json = first init message of THIS run.
import fs from 'fs';
const tok = process.env.MAZE_TOKEN, world = process.env.MAZE_WORLD || 'roe-2026-11';
if (!tok) { console.error('MAZE_TOKEN not set: . ./env.sh first'); process.exit(1); }
if (typeof WebSocket === 'undefined') { console.error('Need Node 22+ (built-in WebSocket). node --version =', process.version); process.exit(1); }
const base = (process.env.MAZE_BASE || 'https://tds-network-games.sanand.workers.dev').replace(/^http/, 'ws');
let gotRegions = false, delay = 1000, n = 0;
fs.writeFileSync('wslog.pid', String(process.pid));
const ist = () => new Date(Date.now() + 5.5 * 3600e3).toISOString().slice(11, 19);
function connect() {
  let ws;
  try { ws = new WebSocket(`${base}/maze/api/w/${world}/ws`, ['tds-maze', tok]); }
  catch (e) { console.error(ist(), 'connect failed', e.message); return setTimeout(connect, delay = Math.min(delay * 2, 15000)); }
  ws.onopen = () => { delay = 1000; console.log(ist(), 'connected', world); };
  ws.onmessage = (e) => {
    const data = typeof e.data === 'string' ? e.data : String(e.data);
    if (!gotRegions && data.includes('"regions"')) { fs.writeFileSync('regions_full.json', data); gotRegions = true; console.log(ist(), 'regions saved'); }
    fs.appendFileSync('wslog.jsonl', JSON.stringify({ ist: ist(), world, data }) + '\n');
    if (++n % 200 === 0) console.log(ist(), n, 'messages');
    if (/Announcement/.test(data)) console.log(ist(), 'ANNOUNCEMENT', data.slice(0, 300));
  };
  ws.onclose = (e) => { console.log(ist(), 'closed', e.code, e.reason, '- reconnect in', delay, 'ms'); setTimeout(connect, delay); delay = Math.min(delay * 2, 15000); };
  ws.onerror = () => {};
}
connect();
