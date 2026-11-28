// Records EVERYTHING the maze pushes (room signs, hidden CO2, server temps, announcements, regions).
// Run at the very START of the game and keep it running:  node wslog.mjs  (env MAZE_TOKEN, MAZE_WORLD)
import fs from 'fs';
const tok = process.env.MAZE_TOKEN, world = process.env.MAZE_WORLD || 'practice-labs';
function connect() {
  const ws = new WebSocket(`wss://tds-network-games.sanand.workers.dev/maze/api/w/${world}/ws`, ['tds-maze', tok]);
  ws.onmessage = (e) => {
    const ist = new Date(Date.now() + 5.5 * 3600e3).toISOString().slice(11, 19);
    if (/"regions"/.test(e.data) && !fs.existsSync('regions_full.json')) fs.writeFileSync('regions_full.json', e.data);   // init message with room coordinates
    fs.appendFileSync('wslog.jsonl', JSON.stringify({ ist, data: e.data }) + '\n');
  };
  ws.onclose = () => setTimeout(connect, 1000);  // auto-reconnect
  ws.onerror = () => {};
}
connect();
