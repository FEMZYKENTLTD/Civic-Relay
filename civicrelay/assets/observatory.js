'use strict';
const $ = (id) => document.getElementById(id);
const s = {
  cat: null,
  case: 'surge',
  tick: 12,
  code: 'C03',
  view: 'network',
  frame: null,
  timer: 0,
  serial: 0,
};
const color = {
  flowing: '#a8e08f',
  slow: '#f3c15f',
  congested: '#ff936e',
  unverified: '#a0ada2',
};
const routes = {
  C01: ['M24 91H104L155 47H270L313 85H356', 145, 56],
  C02: ['M34 156H171L209 131H340L385 101H472', 248, 131],
  C03: ['M205 18L231 68L284 115L334 166L400 217L438 281', 350, 179],
  C04: ['M346 247H438L481 205L546 169H614L670 116', 543, 171],
  C05: ['M22 251L103 217H181L219 185H289L335 166', 137, 217],
  C06: ['M423 33L453 68H534L574 107H665', 517, 68],
};
const esc = (x) =>
  String(x).replace(
    /[&<>"']/g,
    (k) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[k],
  );
const clock = (v) => new Date(v * 1000).toISOString().slice(11, 19);
const cap = (v) => v[0].toUpperCase() + v.slice(1);
const chip = (v) => `<span class="chip ${v}"><i class="status-dot"></i>${cap(v)}</span>`;
const metric = (label, val, suffix = '') =>
  `<div class="metric"><small>${label}</small><strong>${val} <span>${suffix}</span></strong></div>`;
const label = (x, y, t) =>
  `<text x="${x}" y="${y}" fill="#aec9af" font-family="system-ui,sans-serif" font-size="8.8" letter-spacing="2">${t}</text>`;
function baseMap() {
  let blocks = '';
  for (let y = -14; y < 310; y += 22)
    for (let x = -35; x < 740; x += 34) {
      const k = Math.abs(x * 11 + y * 17) % 9;
      blocks += `<rect x="${x + 2}" y="${y + 2}" width="${25 + (k % 3)}" height="${13 + (k % 4)}" rx="1.4" fill="${['#234539', '#284a3d', '#25473b'][k % 3]}"/>`;
    }
  return `<defs><pattern id="hatch" width="7" height="7" patternUnits="userSpaceOnUse"><path d="M0 7L7 0" stroke="#476953" stroke-width=".7"/></pattern></defs><rect width="690" height="300" fill="#1a3c32"/><g transform="rotate(-12 345 150)">${blocks}</g><path d="M-32 200Q65 151 143 173T276 206Q351 220 376 138Q398 65 493 26L565 -26" stroke="#122e2c" stroke-width="35" fill="none"/><path d="M-32 200Q65 151 143 173T276 206Q351 220 376 138Q398 65 493 26L565 -26" stroke="#31594e" stroke-width="25" fill="none"/><path d="M19 26L85 12L99 53L41 77Z M562 209L652 167L675 245L603 264Z" fill="url(#hatch)" stroke="#41644d"/>${label(41, 40, 'WEST WARD')}${label(280, 29, 'CENTRAL')}${label(566, 45, 'NORTH EXCHANGE')}${label(488, 267, 'EAST BASIN')}<g transform="translate(662 19)" fill="#d7e7d8"><path d="M0 0L-4 12L0 9L4 12Z"/><text x="0" y="22" text-anchor="middle" font-size="7">N</text></g>`;
}
const underlay = baseMap();
function drawMap(f) {
  $('map').innerHTML =
    underlay +
    f.corridors
      .map((b) => {
        const [path, x, y] = routes[b.corridor],
          selected = b.corridor === s.code,
          c = color[b.condition];
        return `<g class="route" data-route="${b.corridor}" tabindex="0" role="button" aria-label="${esc(b.name)}, ${b.condition}" aria-pressed="${selected}"><title>${esc(b.name)} · ${b.freshness}</title><path d="${path}" fill="none" stroke="${selected ? '#f1f5d7' : '#173a2e'}" stroke-opacity="${selected ? 0.52 : 0.95}" stroke-width="${selected ? 11 : 9}" stroke-linejoin="round"/><path class="road" d="${path}" fill="none" stroke="${c}" stroke-width="${selected ? 6 : 4}" stroke-linecap="round" stroke-linejoin="round" ${b.condition === 'unverified' ? 'stroke-dasharray="5 5"' : ''}/><path d="${path}" fill="none" stroke="transparent" stroke-width="18"/><rect class="idbox" x="${x - 16}" y="${y - 8}" width="32" height="16" rx="3" fill="#183b30" stroke="${c}"/><text text-anchor="middle" x="${x}" y="${y + 3.5}" font-size="10" font-weight="bold" font-family="monospace" fill="#f1f7e7">${b.corridor}</text></g>`;
      })
      .join('');
}
function detail(b) {
  $('name').textContent = b.name;
  $('code').textContent = b.corridor;
  $('condition').innerHTML = chip(b.condition);
  $('fresh').textContent =
    b.freshness === 'unknown'
      ? 'Unknown · no observation received'
      : `${cap(b.freshness)} · observed ${b.age_s}s ago${b.freshness === 'stale' ? ' · last known values only' : ''}`;
  $('speed').innerHTML =
    b.last_speed_kmh === null ? '—' : `${b.last_speed_kmh} <span>km/h</span>`;
  $('occupancy').innerHTML =
    b.last_occupancy_pct === null ? '—' : `${b.last_occupancy_pct}<span>%</span>`;
  let segments = '',
    active = false;
  const dots = [];
  b.trend.forEach((v, i) => {
    if (v === null) {
      active = false;
      return;
    }
    const x = 4 + i * (272 / Math.max(1, b.trend.length - 1)),
      y = 41 - Math.min(v, 80) * 0.45;
    segments += `${active ? 'L' : 'M'}${x.toFixed(2)} ${y.toFixed(2)} `;
    active = true;
    dots.push(`<circle cx="${x}" cy="${y}" r="1.8" fill="#477851"/>`);
  });
  $('trend').innerHTML =
    `<path d="M0 38H280 M0 19H280" stroke="#d7decd" stroke-dasharray="2 4"/><path d="${segments}" stroke="#477851" fill="none" stroke-width="2.8"/>${dots.join('')}`;
  $('observed').textContent =
    b.observed_at === null
      ? 'No sample. Missing data is not zero speed.'
      : `Last observation ${clock(b.observed_at)} UTC · simulation clock`;
}
function quality(f) {
  const q = f.quality;
  $('qualityStats').innerHTML =
    metric('Accepted readings', q.accepted) +
    metric('Duplicate retries', q.duplicates) +
    metric('Late arrivals analyzed', q.late) +
    metric('Max transit analyzed', q.max_transit_s ?? '—', 's');
  $('offsets').innerHTML = q.checkpoints
    .map(
      (p) =>
        `<div class="quality-row"><b>${esc(p.subscriber)}</b><span class="data">offset ${p.offset} · lag ${p.lag}</span></div>`,
    )
    .join('');
  $('arrivals').innerHTML = f.arrivals
    .map(
      (e) =>
        `<div class="quality-row"><b>${e.corridor} <span class="data">#${e.seq}</span></b><span class="data">${clock(e.received_at)} · transit ${e.received_at - e.observed_at}s</span></div>`,
    )
    .join('');
  $('insight').textContent =
    s.case === 'recovery'
      ? 'Frames 8–13 pause the quality reader. At frame 14 it catches up, including the late packet.'
      : s.case === 'outage'
        ? 'Harbor Arc stops after frame 3; North Exchange first reports at frame 16. Compare stale with unknown.'
        : 'Both subscribers follow the same demand wave. Their offsets are saved independently.';
}
function render() {
  const f = s.frame;
  if (!f) return;
  const focus = document.activeElement?.closest('[data-route]');
  const restore = focus ? [focus.parentElement.id, focus.dataset.route] : null;
  const curr = f.corridors.filter((x) => x.freshness === 'current').length,
    pressure = f.corridors.filter((x) => ['slow', 'congested'].includes(x.condition)).length,
    lag = Math.max(0, ...f.quality.checkpoints.map((x) => x.lag));
  $('clock').textContent = `${clock(f.clock)} UTC`;
  $('frameNo').textContent = `FRAME ${String(f.tick).padStart(2, '0')} / ${s.cat.max_tick}`;
  $('metrics').innerHTML =
    metric('Current corridors', curr, '/ 6') +
    metric('Slow or congested', pressure, 'corridors') +
    metric('Accepted readings', f.quality.accepted) +
    metric('Largest subscriber lag', lag, 'events');
  drawMap(f);
  detail(f.corridors.find((x) => x.corridor === s.code) || f.corridors[0]);
  $('rows').innerHTML = f.corridors
    .map(
      (b) =>
        `<button class="roster-row" data-route="${b.corridor}" aria-pressed="${b.corridor === s.code}"><span class="row-code">${b.corridor}</span><b>${esc(b.name)}</b>${chip(b.condition)}</button>`,
    )
    .join('');
  quality(f);
  if (restore && ['rows', 'map'].includes(restore[0]))
    $(restore[0]).querySelector(`[data-route="${restore[1]}"]`)?.focus({ preventScroll: true });
}
function share() {
  const url = new URL(location.href);
  for (const k of ['case', 'tick', 'code', 'view']) url.searchParams.set(k, s[k]);
  history.replaceState(null, '', url);
}
function pause() {
  clearTimeout(s.timer);
  s.timer = 0;
  $('play').textContent = '▶ Play';
  $('play').setAttribute('aria-label', 'Play replay');
}
function problem(message) {
  pause();
  const e = $('error');
  e.hidden = false;
  e.textContent = message;
  const btn = document.createElement('button');
  btn.textContent = 'Retry';
  btn.onclick = () => location.reload();
  e.append(btn);
}
async function load(tick) {
  const token = ++s.serial;
  s.tick = tick;
  $('scrub').value = String(tick);
  try {
    const r = await fetch(`/api/v1/replays/${s.case}/frames/${tick}`);
    if (!r.ok) throw Error();
    const f = await r.json();
    if (token !== s.serial) return;
    s.frame = f;
    $('error').hidden = true;
    render();
    share();
  } catch {
    if (token === s.serial)
      problem('Replay unavailable. The last displayed frame is historical.');
  }
}
function view(name) {
  s.view = name;
  for (const n of ['network', 'quality', 'design']) $(n).hidden = n !== name;
  document
    .querySelectorAll('[data-view]')
    .forEach((b) => b.setAttribute('aria-pressed', b.dataset.view === name));
  if (s.cat) share();
}
async function init() {
  try {
    const r = await fetch('/api/v1/catalog');
    if (!r.ok) throw Error();
    s.cat = await r.json();
    const p = new URLSearchParams(location.search);
    s.case = s.cat.scenarios.some((v) => v.id === p.get('case')) ? p.get('case') : 'surge';
    s.code = Object.hasOwn(routes, p.get('code')) ? p.get('code') : 'C03';
    const scene = s.cat.scenarios.find((x) => x.id === s.case);
    const n = p.has('tick') ? Number(p.get('tick')) : scene.entry_tick;
    s.tick = Number.isInteger(n) && n >= 0 && n <= s.cat.max_tick ? n : scene.entry_tick;
    $('scenario').innerHTML = s.cat.scenarios
      .map((c) => `<option value="${c.id}">${esc(c.title)}</option>`)
      .join('');
    $('scenario').value = s.case;
    const v = p.get('view');
    view(['network', 'quality', 'design'].includes(v) ? v : 'network');
    await load(s.tick);
    for (const id of ['scrub', 'play', 'scenario']) $(id).disabled = false;
    $('workspace').setAttribute('aria-busy', 'false');
  } catch {
    problem('Could not load the simulation catalog.');
  }
}
$('scenario').onchange = () => {
  pause();
  s.case = $('scenario').value;
  s.code = s.case === 'outage' ? 'C04' : s.case === 'recovery' ? 'C02' : 'C03';
  load(s.cat.scenarios.find((x) => x.id === s.case).entry_tick);
};
$('scrub').oninput = () => {
  pause();
  load(Number($('scrub').value));
};
$('play').onclick = () => {
  if (s.timer) {
    pause();
    return;
  }
  $('play').textContent = 'Ⅱ Pause';
  $('play').setAttribute('aria-label', 'Pause replay');
  async function step() {
    if (!s.timer) return;
    await load(s.tick === s.cat.max_tick ? 0 : s.tick + 1);
    if (!s.timer) return;
    if (s.tick === s.cat.max_tick) {
      pause();
      return;
    }
    s.timer = setTimeout(step, 800);
  }
  s.timer = setTimeout(step, 80);
};
document.addEventListener('visibilitychange', () => {
  if (document.hidden) pause();
});
document.addEventListener('click', (e) => {
  const b = e.target.closest('[data-view]');
  if (b) {
    view(b.dataset.view);
    return;
  }
  const r = e.target.closest('[data-route]');
  if (r) {
    s.code = r.dataset.route;
    render();
    share();
  }
});
$('map').addEventListener('keydown', (e) => {
  if (e.key === 'Enter' || e.key === ' ') {
    const r = e.target.closest('[data-route]');
    if (r) {
      e.preventDefault();
      s.code = r.dataset.route;
      render();
      share();
    }
  }
});
init();
