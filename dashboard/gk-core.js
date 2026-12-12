window.gkUI = window.gkUI || {match: null, gk: 'ALL', factor: 'zone', lang: 'ja'};
try { const l = localStorage.getItem('gk-lang'); if (l === 'en' || l === 'ja') gkUI.lang = l; } catch (e) {}
window.gkI18n = {
  ja: {
    ALL: '全GK', all: '全シュート', save: 'セーブ', goal: '失点', inferred: '推定', recorded: '記録',
    home: 'ホーム', away: 'アウェイ', vs: 'vs', at: '@', cum: '累積セーブ率', noshots: 'この試合の枠内シュート記録がありません',
    loadfail: 'データを読み込めませんでした。', none: '該当するシュートがありません', before: 'シュート前', atTime: '時点', ci: '95%区間',
    oddsratio: 'オッズ比', legendSG: '● セーブ　○ 失点', zoneUnknown: '位置不明',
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
    ALL: 'All goalkeepers', all: 'all shots', save: 'save', goal: 'goal', inferred: 'inferred', recorded: 'recorded',
    home: 'home', away: 'away', vs: 'vs', at: '@', cum: 'Running save %', noshots: 'No shots on target recorded for this match',
    loadfail: 'Could not load the data.', none: 'No shots in this group', before: 'Score before shot', atTime: '', ci: '95% CI',
    oddsratio: 'Odds ratio', legendSG: '● save　○ goal', zoneUnknown: 'zone unknown',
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
  }
};
window.gkL = () => gkI18n[gkUI.lang];
window.gkLv = (v) => gkL().levels[v] ?? v;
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
window.gkDraws = ['v', 'legend-tl', 'legend-trend', 'match-select', 'match-detail', 'timeline', 'trend', 'cond-gk-select', 'cond-f-select', 'cond', 'model', 'match-table'];
window.gkApplyLang = function () {
  document.querySelectorAll('.gk-t[lang]').forEach((el) => { el.hidden = el.getAttribute('lang') !== gkUI.lang; });
  document.querySelectorAll('[data-setlang]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.setlang === gkUI.lang)));
  document.querySelectorAll('#takeaway').forEach((p) => p.setAttribute('lang', gkUI.lang));
};
