// A small stand-in for the Claude viewer's `dash` object, so the dashboard's own files run on GitHub Pages.
// Datasets are the CSVs in data/, read as strings (as the viewer does); calcs are recomputed when read;
// filter values live in memory and in localStorage; every drawing is redrawn after a change.
(function () {
  const datasets = ['shots', 'gk_match', 'gk_season', 'conditions', 'model'];
  const store = {};            // name -> {status, data}
  const calcs = {};            // name -> {inputs, fn}
  const drawers = {};          // name -> fn(el)
  let params = {};
  try { params = JSON.parse(localStorage.getItem('gk-params') || '{}') || {}; } catch (e) { params = {}; }
  let ready = false;

  function data(name) {
    if (calcs[name]) {
      const ins = calcs[name].inputs.map(data);
      const bad = ins.find((d) => d.status !== 'ok');
      if (bad) return {status: bad.status};
      try { return {status: 'ok', data: calcs[name].fn(...ins.map((d) => d.data))}; }
      catch (e) { console.error(e); return {status: 'error'}; }
    }
    return store[name] || {status: 'loading'};
  }
  function runDraw(name) {
    const fn = drawers[name];
    if (!fn) return;
    document.querySelectorAll(`[data-draw="${name}"]`).forEach((el) => {
      try { fn(el); } catch (e) { console.error(name, e); }
    });
  }
  function drawAll() { Object.keys(drawers).forEach(runDraw); }

  window.dash = {
    colors: ['#2f6fd0', '#d9822b', '#2a9d6b', '#8a5cc9', '#c0504d', '#7a7a7a'],
    data,
    calc(name, spec) { calcs[name] = spec; },
    draw(name, fn) {
      if (typeof fn === 'function') { drawers[name] = fn; if (ready) runDraw(name); }
      else if (ready) runDraw(name);
    },
    params() { return params; },
    setParams(p) {
      params = Object.assign({}, params, p);
      try { localStorage.setItem('gk-params', JSON.stringify(params)); } catch (e) {}
      if (window.gkSyncCourt) gkSyncCourt();
      drawAll();
    }
  };

  async function load() {
    await Promise.all(datasets.map(async (n) => {
      try {
        const r = await fetch(`data/${n}.csv`, {cache: 'no-cache'});
        if (!r.ok) throw new Error(r.status);
        store[n] = {status: 'ok', data: d3.csvParse(await r.text())};
      } catch (e) { console.error(n, e); store[n] = {status: 'error'}; }
    }));
    try {
      const s = await (await fetch('data/summary.json', {cache: 'no-cache'})).json();
      const el = document.getElementById('site-updated');
      if (el && s && s.last_match) el.textContent = s.last_match;
    } catch (e) {}
    ready = true;
    if (window.gkApplyLang) gkApplyLang();
    drawAll();
    let t;
    window.addEventListener('resize', () => { clearTimeout(t); t = setTimeout(drawAll, 150); });
  }
  document.addEventListener('DOMContentLoaded', load);
})();
