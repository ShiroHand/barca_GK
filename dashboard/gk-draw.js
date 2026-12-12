gkApplyLang();
document.querySelectorAll('.gk-swatch[data-gkc]').forEach((s) => { s.style.background = gkColor(s.dataset.gkc); });
document.querySelectorAll('[data-setlang]').forEach((b) => b.addEventListener('click', () => {
  gkUI.lang = b.dataset.setlang;
  try { localStorage.setItem('gk-lang', gkUI.lang); } catch (e) {}
  gkApplyLang();
  gkDraws.forEach((n) => dash.draw(n));
}));

dash.calc('coverage', {
  inputs: ['gk_match'],
  title: 'Matches covered',
  description: 'Number of matches per competition and the latest match date in the per-match table.',
  fn: (gk_match) => {
    const ids = (c) => new Set(gk_match.filter((r) => r.comp === c).map((r) => r.match_id)).size;
    return [{id: 1, asobal_matches: ids('ASOBAL'), cl_matches: ids('CL'), last_date: d3.max(gk_match, (r) => r.date) || ''}];
  }
});

dash.draw('v', (el) => {
  const src = el.dataset.source, f = el.dataset.field;
  const d = dash.data(src);
  if (d.status !== 'ok' || !Array.isArray(d.data)) { el.textContent = '—'; return; }
  let row;
  if (el.dataset.row != null) row = d.data[+el.dataset.row];
  else { const w = (el.dataset.where || '').split('='); row = d.data.find((r) => String(r[w[0]]) === decodeURIComponent(w[1])); }
  el.textContent = row && row[f] != null && row[f] !== '' ? String(row[f]) : '—';
});

dash.draw('legend-tl', (el) => {
  el.replaceChildren(...['Hernández', 'Hallgrímsson', 'Novaković'].map((g) => {
    const s = document.createElement('span'); const sw = document.createElement('i');
    sw.className = 'gk-swatch'; sw.style.background = gkColor(g); s.append(sw, g); return s;
  }), (() => { const s = document.createElement('span'); s.textContent = gkL().legendSG; return s; })());
});

dash.draw('legend-trend', (el) => {
  el.replaceChildren(...['Hernández', 'Hallgrímsson', 'Novaković'].map((g) => {
    const s = document.createElement('span');
    const svg = d3.create('svg').attr('width', 12).attr('height', 12);
    svg.append('path').attr('transform', 'translate(6,6)').attr('d', d3.symbol(gkSymbol(g), 60)()).style('fill', gkColor(g));
    s.append(svg.node(), g); return s;
  }));
});

window.gkMatchLabel = (r) => `${r.date} ${r.comp} ${r.round} ${r.venue === 'home' ? 'vs' : '@'} ${r.opponent} (${r.final_bar_opp})`;

dash.draw('match-select', (sel) => {
  const d = dash.data('gk_match');
  if (d.status !== 'ok') { sel.replaceChildren(); return; }
  const seen = new Map();
  d.data.forEach((r) => { if (!seen.has(r.match_id)) seen.set(r.match_id, r); });
  const list = [...seen.values()].sort((a, b) => d3.descending(a.date, b.date));
  if (!list.length) { sel.replaceChildren(); return; }
  if (!gkUI.match || !seen.has(gkUI.match)) gkUI.match = list[0].match_id;
  sel.replaceChildren(...list.map((r) => new Option(gkMatchLabel(r), r.match_id)));
  sel.value = gkUI.match;
  sel.onchange = () => { gkUI.match = sel.value; dash.draw('timeline'); dash.draw('match-detail'); };
});

dash.draw('match-detail', (tb) => {
  const d = dash.data('gk_match');
  if (d.status !== 'ok') { tb.replaceChildren(); return; }
  const rows = d.data.filter((r) => r.match_id === gkUI.match);
  tb.replaceChildren(...rows.map((r) => {
    const tr = document.createElement('tr'); tr.dataset.key = r.key;
    [['gk', ''], ['shots', 'n'], ['saves', 'n'], ['sv_pct', 'n'], ['pen_saves', 'n'], ['pen_shots', 'n'], ['final_bar_opp', '']].forEach(([f, c]) => {
      const td = document.createElement('td'); td.textContent = r[f]; if (c) td.className = c; tr.appendChild(td);
    });
    return tr;
  }));
});

dash.draw('timeline', (el) => {
  const L = gkL();
  const d = dash.data('shots');
  el.replaceChildren();
  if (d.status === 'error') { el.textContent = L.loadfail; return; }
  if (d.status !== 'ok' || !gkUI.match) { el.textContent = '—'; return; }
  const shots = d.data.filter((r) => r.match_id === gkUI.match && r.on_target === '1' && r.gk).map((r) => ({...r, minute: +r.minute, saved: +r.saved}));
  const gks = [...new Set(shots.map((r) => r.gk))];
  const W = el.clientWidth || 600, laneH = 30, lineH = 170;
  const m = {l: 100, r: 16, t: 8, b: 30};
  const H = m.t + gks.length * laneH + 24 + lineH + m.b;
  const svg = d3.select(el).append('svg').attr('viewBox', `0 0 ${W} ${H}`).attr('height', H).attr('role', 'img')
    .attr('aria-label', gkUI.lang === 'ja' ? 'GK別の枠内シュートの結果と累積セーブ率' : 'Shots on target by goalkeeper and running save percentage');
  const x = d3.scaleLinear().domain([0, 60]).range([m.l, W - m.r]);
  const tip = gkTip(el);
  const yLine0 = m.t + gks.length * laneH + 24;
  svg.append('line').attr('x1', x(30)).attr('x2', x(30)).attr('y1', m.t).attr('y2', yLine0 + lineH).style('stroke', 'var(--cds-chart-reference)').style('stroke-dasharray', '3 3');
  gks.forEach((g, i) => {
    const yy = m.t + i * laneH + laneH / 2;
    svg.append('line').attr('x1', x(0)).attr('x2', x(60)).attr('y1', yy).attr('y2', yy).style('stroke', 'var(--cds-chart-grid)');
    svg.append('text').attr('x', m.l - 8).attr('y', yy).attr('dy', '0.35em').attr('text-anchor', 'end').style('fill', 'var(--color-fg)').style('font-size', '12px').text(g);
    svg.append('g').selectAll('circle').data(shots.filter((s) => s.gk === g)).join('circle')
      .attr('cx', (s) => x(s.minute)).attr('cy', yy).attr('r', 5.5)
      .style('fill', (s) => s.saved ? gkColor(g) : 'var(--color-bg)').style('stroke', gkColor(g)).style('stroke-width', 1.6)
      .on('pointerenter pointermove', (ev, s) => tip.show(ev, [
        `${gkMMSS(s.minute)}  ${s.saved ? L.save : L.goal} (${s.gk}${s.gk_src === 'inferred' ? ' · ' + L.inferred : ''})`,
        `${s.shooter || '?'}${s.shooter_pos ? ' (' + gkLv(s.shooter_pos) + ')' : ''}  ${s.zone ? gkLv(s.zone) : L.zoneUnknown}`,
        `${L.before}: Barça ${s.bar_score} - ${s.opp_before}  ${gkLv(s.numbers)}`]))
      .on('pointerleave', () => tip.hide());
  });
  const y = d3.scaleLinear().domain([0, 100]).range([yLine0 + lineH, yLine0 + 6]);
  svg.append('g').attr('class', 'grid').selectAll('line').data([0, 25, 50, 75, 100]).join('line')
    .attr('x1', x(0)).attr('x2', x(60)).attr('y1', (v) => y(v)).attr('y2', (v) => y(v));
  svg.append('g').attr('class', 'axis').attr('transform', `translate(${m.l},0)`).call(d3.axisLeft(y).tickValues([0, 25, 50, 75, 100]).tickFormat((v) => v + '%'));
  svg.append('text').attr('x', m.l - 8).attr('y', yLine0 - 4).attr('text-anchor', 'end').text(L.cum);
  gks.forEach((g) => {
    let sv = 0, n = 0;
    const pts = shots.filter((s) => s.gk === g).map((s) => { n++; sv += s.saved; return {minute: s.minute, p: 100 * sv / n, n, sv}; });
    svg.append('path').datum(pts).attr('d', d3.line().x((p) => x(p.minute)).y((p) => y(p.p)))
      .style('fill', 'none').style('stroke', gkColor(g)).style('stroke-width', 2);
    svg.append('g').selectAll('path').data(pts).join('path').attr('transform', (p) => `translate(${x(p.minute)},${y(p.p)})`)
      .attr('d', d3.symbol(gkSymbol(g), 30)()).style('fill', gkColor(g))
      .on('pointerenter pointermove', (ev, p) => tip.show(ev, [`${g}  ${gkMMSS(p.minute)} ${L.atTime}`, `${p.sv} / ${p.n} (${p.p.toFixed(1)}%)`]))
      .on('pointerleave', () => tip.hide());
  });
  svg.append('g').attr('class', 'axis').attr('transform', `translate(0,${yLine0 + lineH})`)
    .call(d3.axisBottom(x).tickValues([0, 10, 20, 30, 40, 50, 60]).tickFormat((v) => v + "'"));
  if (!shots.length) svg.append('text').attr('x', W / 2).attr('y', 40).attr('text-anchor', 'middle').text(L.noshots);
});

dash.draw('trend', (el) => {
  const L = gkL();
  const d = dash.data('gk_match');
  el.replaceChildren();
  if (d.status === 'error') { el.textContent = L.loadfail; return; }
  if (d.status !== 'ok') { el.textContent = '—'; return; }
  const rows = d.data.map((r) => ({...r, dt: new Date(r.date + 'T12:00:00Z'), sv: +r.sv_pct, n: +r.shots}));
  const W = el.clientWidth || 600, H = 260, m = {l: 44, r: 16, t: 10, b: 30};
  const svg = d3.select(el).append('svg').attr('viewBox', `0 0 ${W} ${H}`).attr('height', H).attr('role', 'img').attr('aria-label', gkUI.lang === 'ja' ? '試合別セーブ率の推移' : 'Save percentage by match');
  const x = d3.scaleUtc().domain(d3.extent(rows, (r) => r.dt)).nice().range([m.l, W - m.r]);
  const y = d3.scaleLinear().domain([0, 100]).range([H - m.b, m.t]);
  svg.append('g').attr('class', 'grid').selectAll('line').data([0, 20, 40, 60, 80, 100]).join('line').attr('x1', m.l).attr('x2', W - m.r).attr('y1', (v) => y(v)).attr('y2', (v) => y(v));
  svg.append('g').attr('class', 'axis').attr('transform', `translate(${m.l},0)`).call(d3.axisLeft(y).tickValues([0, 20, 40, 60, 80, 100]).tickFormat((v) => v + '%'));
  svg.append('g').attr('class', 'axis').attr('transform', `translate(0,${H - m.b})`).call(d3.axisBottom(x).ticks(Math.max(3, Math.floor(W / 110))).tickFormat(d3.utcFormat(gkUI.lang === 'ja' ? '%-m/%-d' : '%-d %b')));
  const tip = gkTip(el);
  d3.groups(rows, (r) => r.gk).forEach(([g, rs]) => {
    rs.sort((a, b) => a.dt - b.dt);
    const big = rs.filter((r) => r.n >= 10);
    svg.append('path').datum(big).attr('d', d3.line().x((r) => x(r.dt)).y((r) => y(r.sv))).style('fill', 'none').style('stroke', gkColor(g)).style('stroke-width', 1.5).style('opacity', 0.7);
    svg.append('g').selectAll('path').data(rs).join('path').attr('transform', (r) => `translate(${x(r.dt)},${y(r.sv)})`)
      .attr('d', d3.symbol(gkSymbol(g), 64)()).style('fill', gkColor(g)).style('opacity', (r) => r.n >= 10 ? 1 : 0.35)
      .on('pointerenter pointermove', (ev, r) => tip.show(ev, [gkMatchLabel(r), `${g}: ${r.saves} / ${r.shots} (${r.sv_pct}%)`]))
      .on('pointerleave', () => tip.hide());
  });
});

dash.draw('cond-gk-select', (sel) => {
  const L = gkL();
  sel.replaceChildren(...['ALL', 'Hernández', 'Hallgrímsson', 'Novaković'].map((g) => new Option(g === 'ALL' ? L.ALL : g, g)));
  sel.value = gkUI.gk;
  sel.onchange = () => { gkUI.gk = sel.value; dash.draw('cond'); };
});

dash.draw('cond-f-select', (sel) => {
  const L = gkL();
  const keys = ['zone', 'zone_group', 'shooter_pos', 'time_band', 'diff_band', 'numbers', 'stint_band', 'shot_in_stint_band', 'prev_band', 'gap_band', 'venue', 'comp'];
  sel.replaceChildren(...keys.map((k) => new Option(L.factors[k], k)));
  sel.value = gkUI.factor;
  sel.onchange = () => { gkUI.factor = sel.value; dash.draw('cond'); };
});

dash.draw('cond', (el) => {
  const L = gkL();
  const d = dash.data('conditions');
  el.replaceChildren();
  if (d.status === 'error') { el.textContent = L.loadfail; return; }
  if (d.status !== 'ok') { el.textContent = '—'; return; }
  const rows = d.data.filter((r) => r.gk === gkUI.gk && r.factor === gkUI.factor)
    .map((r) => ({...r, sv: +r.sv_pct, lo: +r.ci_lo, hi: +r.ci_hi, n: +r.shots, ord: +r.order}))
    .sort((a, b) => a.ord - b.ord);
  const W = el.clientWidth || 600, bh = 26, m = {l: 10, r: 80, t: 6, b: 28};
  const H = m.t + Math.max(rows.length, 1) * bh + m.b;
  const svg = d3.select(el).append('svg').attr('viewBox', `0 0 ${W} ${H}`).attr('height', H).attr('role', 'img').attr('aria-label', gkUI.lang === 'ja' ? '条件別のセーブ率と95%信頼区間' : 'Save percentage by condition with 95% intervals');
  const labels = svg.append('g');
  rows.forEach((r, i) => labels.append('text').attr('x', 0).attr('y', m.t + i * bh + bh / 2).attr('dy', '0.35em').style('fill', 'var(--color-fg)').style('font-size', '12px').text(gkLv(r.level)));
  let lw = 0; labels.selectAll('text').each(function () { lw = Math.max(lw, this.getComputedTextLength()); });
  m.l = Math.ceil(lw) + 12;
  const x = d3.scaleLinear().domain([0, 100]).range([m.l, W - m.r]);
  svg.insert('g', ':first-child').attr('class', 'grid').selectAll('line').data([0, 25, 50, 75, 100]).join('line').attr('x1', (v) => x(v)).attr('x2', (v) => x(v)).attr('y1', m.t).attr('y2', H - m.b);
  svg.append('g').attr('class', 'axis').attr('transform', `translate(0,${H - m.b})`).call(d3.axisBottom(x).tickValues([0, 25, 50, 75, 100]).tickFormat((v) => v + '%'));
  const col = gkUI.gk === 'ALL' ? dash.colors[0] : gkColor(gkUI.gk);
  const tip = gkTip(el);
  const g = svg.append('g').selectAll('g').data(rows).join('g').attr('transform', (r, i) => `translate(0,${m.t + i * bh})`);
  g.append('rect').attr('x', x(0)).attr('y', 5).attr('height', bh - 10).attr('width', (r) => Math.max(1, x(r.sv) - x(0))).style('fill', col).style('opacity', 0.85);
  g.append('line').attr('x1', (r) => x(r.lo)).attr('x2', (r) => x(r.hi)).attr('y1', bh / 2).attr('y2', bh / 2).style('stroke', 'var(--color-fg)').style('stroke-width', 1.2);
  g.append('text').attr('x', (r) => x(Math.max(r.hi, r.sv)) + 6).attr('y', bh / 2).attr('dy', '0.35em').text((r) => `${r.sv_pct}%  n=${r.n}`);
  g.append('rect').attr('x', 0).attr('width', W).attr('height', bh).style('fill', 'transparent')
    .on('pointerenter pointermove', (ev, r) => tip.show(ev, [`${L.factors[r.factor]}: ${gkLv(r.level)}`, `${r.saves} / ${r.shots} (${r.sv_pct}%)`, `${L.ci} ${r.ci_lo}–${r.ci_hi}%`]))
    .on('pointerleave', () => tip.hide());
  if (!rows.length) svg.append('text').attr('x', 10).attr('y', 20).text(L.none);
});

window.gkTerm = function (code) {
  const L = gkL();
  const [f, lev, ref] = code.split(':');
  if (!lev) return L.factors[f] ?? f;
  const lab = f === 'gk' || f === 'comp' ? lev : (f === 'time_band' ? lev + (gkUI.lang === 'ja' ? '分' : ' min') : gkLv(lev));
  const refl = f === 'gk' || f === 'comp' ? ref : (f === 'time_band' ? ref + (gkUI.lang === 'ja' ? '分' : ' min') : gkLv(ref));
  return `${L.factors[f] ?? f}: ${lab} (vs ${refl})`;
};

dash.draw('model', (el) => {
  const L = gkL();
  const d = dash.data('model');
  el.replaceChildren();
  if (d.status === 'error') { el.textContent = L.loadfail; return; }
  if (d.status !== 'ok') { el.textContent = '—'; return; }
  const rows = d.data.map((r) => ({...r, or: +r.OR, lo: +r.lo, hi: +r.hi, p: +r.p, label: gkTerm(r.term)}));
  const W = el.clientWidth || 600, bh = 22, m = {l: 10, r: 60, t: 6, b: 30};
  const H = m.t + rows.length * bh + m.b;
  const svg = d3.select(el).append('svg').attr('viewBox', `0 0 ${W} ${H}`).attr('height', H).attr('role', 'img').attr('aria-label', gkUI.lang === 'ja' ? 'セーブのオッズ比と95%信頼区間' : 'Odds ratios for a save with 95% intervals');
  const labels = svg.append('g');
  rows.forEach((r, i) => labels.append('text').attr('x', 0).attr('y', m.t + i * bh + bh / 2).attr('dy', '0.35em').style('fill', 'var(--color-fg)').style('font-size', '12px').text(r.label));
  let lw = 0; labels.selectAll('text').each(function () { lw = Math.max(lw, this.getComputedTextLength()); });
  m.l = Math.min(Math.ceil(lw) + 12, W * 0.6);
  const x = d3.scaleLog().domain([0.2, 5]).range([m.l, W - m.r]).clamp(true);
  svg.append('line').attr('x1', x(1)).attr('x2', x(1)).attr('y1', m.t).attr('y2', H - m.b).style('stroke', 'var(--cds-chart-reference)').style('stroke-dasharray', '4 3');
  svg.append('g').attr('class', 'axis').attr('transform', `translate(0,${H - m.b})`).call(d3.axisBottom(x).tickValues([0.25, 0.5, 1, 2, 4]).tickFormat((v) => String(v)));
  const tip = gkTip(el);
  const g = svg.append('g').selectAll('g').data(rows).join('g').attr('transform', (r, i) => `translate(0,${m.t + i * bh})`);
  g.append('line').attr('x1', (r) => x(r.lo)).attr('x2', (r) => x(r.hi)).attr('y1', bh / 2).attr('y2', bh / 2).style('stroke', dash.colors[0]).style('stroke-width', 1.5);
  g.append('circle').attr('cx', (r) => x(r.or)).attr('cy', bh / 2).attr('r', 4.5).style('stroke', dash.colors[0]).style('stroke-width', 1.5).style('fill', (r) => r.p < 0.05 ? dash.colors[0] : 'var(--color-bg)');
  g.append('rect').attr('x', 0).attr('width', W).attr('height', bh).style('fill', 'transparent')
    .on('pointerenter pointermove', (ev, r) => tip.show(ev, [r.label, `${L.oddsratio} ${r.or.toFixed(2)} (${L.ci} ${r.lo.toFixed(2)}–${r.hi.toFixed(2)})`, `p = ${r.p.toFixed(3)}`]))
    .on('pointerleave', () => tip.hide());
});

dash.draw('match-table', (tb) => {
  const d = dash.data('gk_match');
  if (d.status !== 'ok') { tb.replaceChildren(); return; }
  const rows = [...d.data].sort((a, b) => d3.descending(a.date, b.date) || d3.ascending(a.gk, b.gk));
  const F = [['date', ''], ['comp', ''], ['round', ''], ['opponent', ''], ['venue', ''], ['final_bar_opp', ''], ['gk', ''], ['shots', 'n'], ['saves', 'n'], ['sv_pct', 'n'], ['pen_saves', 'n'], ['pen_shots', 'n']];
  tb.replaceChildren(...rows.map((r) => {
    const tr = document.createElement('tr'); tr.dataset.key = r.key;
    F.forEach(([f, c]) => { const td = document.createElement('td'); td.textContent = f === 'venue' ? gkLv(r[f]) : r[f]; if (c) td.className = c; tr.appendChild(td); });
    return tr;
  }));
});
