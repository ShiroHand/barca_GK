window.gkUI = {match: null, gk: 'ALL', factor: 'zone', lang: 'ja', tlMode: 'gk'};
try { const l = localStorage.getItem('gk-lang'); if (['ja', 'en', 'es'].includes(l)) gkUI.lang = l; } catch (e) {}
window.gkI18n = {
  ja: {
    byGkZone: '選手別・シュート位置別',
    live: '試合中',
    aggGroup: '集計', matchGroup: '試合', aggAll: '全試合（集計）', aggASOBAL: 'ASOBAL（集計）', aggCL: 'CL（集計）', nMatchesShort: (n) => `${n}試合`,
    aggTop: '5分ごとのセーブ（GK別）', aggLine: '5分ごとのセーブ率', aggZone: '選手別・シュート位置別（10分ごと）', aggAria: '時間帯別のセーブ率の集計',
    miss: '枠外', gkInGoal: 'その時のGK', legendMiss: '× 枠外（ポスト含む）',
    compAll: 'すべて', allMatches: '全試合', nMatches: (n) => `${n}試合を選択`, selectAll: '全選択', clearAll: '最新試合のみ',
    ALL: '全GK', all: '全シュート', save: 'セーブ', goal: '失点', inferred: '推定', recorded: '記録',
    cum: '累積セーブ率', noshots: 'この試合の枠内シュート記録がありません',
    loadfail: 'データを読み込めませんでした。', none: '該当するシュートがありません', before: 'シュート前', atTime: '時点', ci: '95%区間',
    oddsratio: 'オッズ比', legendSG: '● セーブ　○ 失点', zoneUnknown: '位置不明', fewShots: '10本未満', goalLabel: 'ゴール', courtView: '攻撃側から見た向き',
    min: '分',
    factors: {zone: 'シュート位置', zone_group: '位置（6m/9m/ウイング/7m）', shooter_pos: 'シューターのポジション', time_band: '試合時間（分）',
      diff_band: '点差（シュート前・Barça視点）', numbers: '数的状況', stint_band: '出場してからの経過時間（分）', shot_in_stint_band: '出場後の何本目か',
      prev_band: '直前の枠内シュートの結果', gap_band: '前の枠内シュートからの間隔', venue: 'ホーム／アウェイ', comp: '大会',
      stint10: '出場経過時間（10分あたり）', prev_s: '直前のシュートをセーブ', gap_long: '前のシュートから3分超', gk: 'GK'},
    levels: {'6m_L': '6m左', '6m_C': '6m中央', '6m_R': '6m右', '9m_L': '9m左', '9m_C': '9m中央', '9m_R': '9m右', 'wing_L': '左ウイング', 'wing_R': '右ウイング',
      '7m': '7m', own_half: '自陣から', '6m': '6m', '9m': '9m', wing: 'ウイング', own: '自陣から', unknown: '不明',
      LW: '左ウイング', LB: '左バック', CB: 'センターバック', RB: '右バック', RW: '右ウイング', PV: 'ポスト', GK: 'GK',
      trailing: 'リードされている', '0_to_2': '0〜+2（接戦）', '3_to_5': '+3〜+5', '6_plus': '+6以上',
      even: '同数', shorthanded: 'Barça数的不利', powerplay: 'Barça数的優位', '30+': '30分以上', '21+': '21本目以降',
      prev_save: '直前セーブ', prev_goal: '直前失点', under_1min: '1分以内', '1_to_3min': '1〜3分', over_3min: '3分超',
      home: 'ホーム', away: 'アウェイ'}
  },
  en: {
    byGkZone: 'By goalkeeper and shot zone',
    live: 'LIVE',
    aggGroup: 'Totals', matchGroup: 'Matches', aggAll: 'All matches (totals)', aggASOBAL: 'ASOBAL (totals)', aggCL: 'CL (totals)', nMatchesShort: (n) => `${n} matches`,
    aggTop: 'Saves per 5 minutes by goalkeeper', aggLine: 'Save % per 5 minutes', aggZone: 'By goalkeeper and shot zone (per 10 minutes)', aggAria: 'Save percentage by time of match, totals',
    miss: 'off target', gkInGoal: 'in goal', legendMiss: '× off target (incl. post)',
    compAll: 'All', allMatches: 'All matches', nMatches: (n) => `${n} matches selected`, selectAll: 'Select all', clearAll: 'Latest only',
    ALL: 'All goalkeepers', all: 'all shots', save: 'save', goal: 'goal', inferred: 'inferred', recorded: 'recorded',
    cum: 'Running save %', noshots: 'No shots on target recorded for this match',
    loadfail: 'Could not load the data.', none: 'No shots in this group', before: 'Score before shot', atTime: '', ci: '95% CI',
    oddsratio: 'Odds ratio', legendSG: '● save　○ goal', zoneUnknown: 'zone unknown', fewShots: 'under 10 shots', goalLabel: 'goal', courtView: 'seen from the attack',
    min: ' min',
    factors: {zone: 'Shot zone', zone_group: 'Zone (6m / 9m / wing / 7m)', shooter_pos: "Shooter's position", time_band: 'Match time (min)',
      diff_band: "Score difference before the shot (Barça's view)", numbers: 'Numbers on court', stint_band: 'Minutes since entering', shot_in_stint_band: 'Shots faced since entering',
      prev_band: 'Previous shot on target', gap_band: 'Time since previous shot on target', venue: 'Home / away', comp: 'Competition',
      stint10: 'Time since entering (per 10 min)', prev_s: 'Previous shot saved', gap_long: 'Over 3 min since previous shot', gk: 'Goalkeeper'},
    levels: {'6m_L': '6m left', '6m_C': '6m centre', '6m_R': '6m right', '9m_L': '9m left', '9m_C': '9m centre', '9m_R': '9m right', 'wing_L': 'left wing', 'wing_R': 'right wing',
      '7m': '7m', own_half: 'own half', '6m': '6m', '9m': '9m', wing: 'wing', own: 'own half', unknown: 'unknown',
      LW: 'left wing', LB: 'left back', CB: 'centre back', RB: 'right back', RW: 'right wing', PV: 'line player', GK: 'goalkeeper',
      trailing: 'trailing', '0_to_2': '0 to +2 (close)', '3_to_5': '+3 to +5', '6_plus': '+6 or more',
      even: 'even', shorthanded: 'Barça short-handed', powerplay: 'Barça power play', '30+': '30+', '21+': '21st+',
      prev_save: 'previous saved', prev_goal: 'previous scored', under_1min: 'under 1 min', '1_to_3min': '1–3 min', over_3min: 'over 3 min',
      home: 'home', away: 'away'}
  },
  es: {
    byGkZone: 'Por portero y zona',
    live: 'EN DIRECTO',
    aggGroup: 'Totales', matchGroup: 'Partidos', aggAll: 'Todos los partidos (totales)', aggASOBAL: 'ASOBAL (totales)', aggCL: 'CL (totales)', nMatchesShort: (n) => `${n} partidos`,
    aggTop: 'Paradas cada 5 minutos por portero', aggLine: '% de paradas cada 5 minutos', aggZone: 'Por portero y zona (cada 10 minutos)', aggAria: 'Porcentaje de paradas por minuto del partido, totales',
    miss: 'fuera', gkInGoal: 'en portería', legendMiss: '× fuera (incl. poste)',
    compAll: 'Todas', allMatches: 'Todos los partidos', nMatches: (n) => `${n} partidos seleccionados`, selectAll: 'Marcar todos', clearAll: 'Solo el último',
    ALL: 'Todos los porteros', all: 'todos los lanzamientos', save: 'parada', goal: 'gol', inferred: 'inferido', recorded: 'registrado',
    cum: '% de paradas acumulado', noshots: 'No hay lanzamientos a puerta registrados en este partido',
    loadfail: 'No se pudieron cargar los datos.', none: 'No hay lanzamientos en este grupo', before: 'Marcador antes', atTime: '', ci: 'IC 95%',
    oddsratio: 'Odds ratio', legendSG: '● parada　○ gol', zoneUnknown: 'zona desconocida', fewShots: 'menos de 10', goalLabel: 'portería', courtView: 'vista desde el ataque',
    min: ' min',
    factors: {zone: 'Zona de lanzamiento', zone_group: 'Zona (6m / 9m / extremo / 7m)', shooter_pos: 'Posición del lanzador', time_band: 'Minuto de partido',
      diff_band: 'Diferencia en el marcador antes del lanzamiento (Barça)', numbers: 'Situación numérica', stint_band: 'Minutos desde que entró', shot_in_stint_band: 'Lanzamientos recibidos desde que entró',
      prev_band: 'Lanzamiento a puerta anterior', gap_band: 'Tiempo desde el lanzamiento anterior', venue: 'Local / visitante', comp: 'Competición',
      stint10: 'Tiempo desde que entró (por 10 min)', prev_s: 'Anterior lanzamiento parado', gap_long: 'Más de 3 min desde el anterior', gk: 'Portero'},
    levels: {'6m_L': '6m izquierda', '6m_C': '6m centro', '6m_R': '6m derecha', '9m_L': '9m izquierda', '9m_C': '9m centro', '9m_R': '9m derecha', 'wing_L': 'extremo izquierdo', 'wing_R': 'extremo derecho',
      '7m': '7m', own_half: 'campo propio', '6m': '6m', '9m': '9m', wing: 'extremo', own: 'campo propio', unknown: 'desconocida',
      LW: 'extremo izquierdo', LB: 'lateral izquierdo', CB: 'central', RB: 'lateral derecho', RW: 'extremo derecho', PV: 'pivote', GK: 'portero',
      trailing: 'perdiendo', '0_to_2': '0 a +2 (ajustado)', '3_to_5': '+3 a +5', '6_plus': '+6 o más',
      even: 'igualdad', shorthanded: 'Barça en inferioridad', powerplay: 'Barça en superioridad', '30+': '30+', '21+': '21.º en adelante',
      prev_save: 'anterior parado', prev_goal: 'anterior gol', under_1min: 'menos de 1 min', '1_to_3min': '1–3 min', over_3min: 'más de 3 min',
      home: 'local', away: 'visitante'}
  }
};
window.gkL = () => gkI18n[gkUI.lang] || gkI18n.ja;
window.gkLv = (v) => gkL().levels[v] ?? v;
window.gkZones = ['wing_L', '6m_L', '6m_C', '6m_R', 'wing_R', '9m_L', '9m_C', '9m_R', '7m'];
window.gkColor = function (gk) {
  const m = {'Hernández': 0, 'Hallgrímsson': 1, 'Novaković': 2};
  return dash.colors[m[gk] ?? 3];
};
window.gkSymbol = function (gk) {
  const m = {'Hernández': d3.symbolCircle, 'Hallgrímsson': d3.symbolSquare, 'Novaković': d3.symbolTriangle};
  return m[gk] || d3.symbolDiamond;
};
window.gkTip = function (el) {
  let tip = el.querySelector(':scope > .gk-tip');
  if (!tip) { tip = document.createElement('div'); tip.className = 'gk-tip'; tip.hidden = true; el.appendChild(tip); }
  return {
    show(ev, lines) {
      tip.replaceChildren(...lines.map((t) => { const d = document.createElement('div'); d.textContent = t; return d; }));
      tip.hidden = false;
      const r = el.getBoundingClientRect();
      let x = ev.clientX - r.left + 12, y = ev.clientY - r.top + 12;
      const w = tip.offsetWidth, h = tip.offsetHeight;
      if (x + w > el.clientWidth) x = Math.max(0, ev.clientX - r.left - w - 12);
      if (y + h > el.clientHeight) y = Math.max(0, ev.clientY - r.top - h - 12);
      tip.style.left = x + 'px'; tip.style.top = y + 'px';
    },
    hide() { tip.hidden = true; }
  };
};
window.gkMMSS = function (m) { const s = Math.round(m * 60); return Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0'); };
window.gkDraws = ['v', 'legend-tl', 'legend-trend', 'match-select', 'match-detail', 'timeline', 'trend', 'court', 'court-pick-label', 'court-matches', 'court-time-label', 'cond-gk-select', 'cond-f-select', 'cond', 'model', 'match-table'];
window.gkApplyLang = function () {
  document.querySelectorAll('.gk-t[lang]').forEach((el) => { el.hidden = el.getAttribute('lang') !== gkUI.lang; });
  document.querySelectorAll('[data-setlang]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.setlang === gkUI.lang)));
  document.querySelectorAll('[data-tlmode]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.tlmode === gkUI.tlMode)));
  gkSyncCourt();
};
// court filters: competition, matches and minute range live in dash params (no query uses them)
window.gkCourtP = function () {
  const p = dash.params() || {};
  return {comp: p.court_comp || 'ALL', matches: Array.isArray(p.court_matches) ? p.court_matches.map(String) : [],
    from: Number.isFinite(+p.court_from) ? +p.court_from : 0, to: Number.isFinite(+p.court_to) && p.court_to !== '' && p.court_to != null ? +p.court_to : 60};
};
window.gkSyncCourt = function () {
  const p = gkCourtP();
  document.querySelectorAll('[data-ccomp]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.ccomp === p.comp)));
  document.querySelectorAll('#gk-t0').forEach((el) => { if (document.activeElement !== el) el.value = p.from; });
  document.querySelectorAll('#gk-t1').forEach((el) => { if (document.activeElement !== el) el.value = p.to; });
  document.querySelectorAll('.gk-range-fill').forEach((f) => { f.style.left = (p.from / 60 * 100) + '%'; f.style.width = ((p.to - p.from) / 60 * 100) + '%'; });
  document.querySelectorAll('[data-cpreset]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.cpreset === `${p.from}-${p.to}`)));
};

// Handball half court in metres: goal centre at (0, 0), posts at x = ±1.5, the court runs to y = 14 and the sidelines are x = ±10.
// A line at distance d from the goal is two quarter circles round the posts joined by a straight piece (the 6 m and 9 m lines).
window.gkDLine = function (d, n = 40) {
  const pts = [];
  for (let i = 0; i <= n; i++) { const a = Math.PI - (Math.PI / 2) * (i / n); pts.push([-1.5 + d * Math.cos(a), d * Math.sin(a)]); }
  for (let i = 0; i <= n; i++) { const a = Math.PI / 2 - (Math.PI / 2) * (i / n); pts.push([1.5 + d * Math.cos(a), d * Math.sin(a)]); }
  return pts;
};
// Each zone is an angle band seen from the goal centre (0° = left goal line, 180° = right goal line) between two such lines.
// Left and right are as the shooter sees them, facing the goal drawn at the top.
window.gkZoneShape = {
  wing_L: {a: [0, 32], d: [6, 11]}, '6m_L': {a: [32, 72], d: [6, 9]}, '6m_C': {a: [72, 108], d: [6, 9]},
  '6m_R': {a: [108, 148], d: [6, 9]}, wing_R: {a: [148, 180], d: [6, 11]},
  '9m_L': {a: [32, 72], d: [9, 15]}, '9m_C': {a: [72, 108], d: [9, 15]}, '9m_R': {a: [108, 148], d: [9, 15]}
};
window.gkZonePoly = function (z) {
  const s = gkZoneShape[z];
  const band = (d) => gkDLine(d, 160).filter((p) => {
    const a = 180 - (Math.atan2(p[1], p[0]) * 180) / Math.PI;
    return a >= s.a[0] - 0.01 && a <= s.a[1] + 0.01;
  });
  return [...band(s.d[0]), ...band(s.d[1]).reverse()];
};
