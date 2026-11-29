// Air Guitar autoplayer (keyboard mode). Paste in the Air Guitar tab's console (F12) BEFORE you click Play.
// Choose "Keyboard" mode, then click Play. The script captures the round's seed, builds the same chart the page builds
// (chart.js guitarChart), and presses D/F/J/K on time. Strikes go through the page's own keydown handler.
// Tune OFFSET_MS if the result says "N ms early" (raise it) or "N ms late" (lower it), then play again (best round counts).
(async () => {
  const OFFSET_MS = 25;                       // audio output latency compensation
  const KEYS = ["d", "f", "j", "k"];
  const { guitarChart } = await import("/realtime/fun/chart.js");
  const realFetch = window.fetch;
  window.fetch = async (...args) => {
    const res = await realFetch(...args);
    const url = String(args[0] && args[0].url || args[0]);
    if (url.includes("air-guitar/start")) {
      const anchor = performance.now() + 3200; // page: t0 = audio.currentTime + 3.2 s right after this reply
      res.clone().json().then((start) => {
        const chart = guitarChart(start.seed);
        console.log(`[autoplay] seed ${start.seed}: ${chart.notes.length} notes, window ±${start.window_ms} ms`);
        for (const n of chart.notes) {
          setTimeout(() => {
            const key = KEYS[n.lane];
            window.dispatchEvent(new KeyboardEvent("keydown", { key, bubbles: true }));
          }, Math.max(0, anchor + n.t + OFFSET_MS - performance.now()));
        }
      });
    }
    return res;
  };
  console.log("[autoplay] ready: select Keyboard mode, then click Play. Keep this tab in front until the song ends.");
})();
