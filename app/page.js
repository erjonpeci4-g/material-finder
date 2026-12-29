const $ = id => document.getElementById(id);
const NAMES = {Mg:'magnesium',Al:'aluminium',Ti:'titanium',Cr:'chromium',Fe:'iron',Co:'cobalt',Ni:'nickel',Cu:'copper',Zr:'zirconium',Mo:'molybdenum',Pd:'palladium',Ag:'silver',Ta:'tantalum',W:'tungsten',Pt:'platinum',Au:'gold'};
const PRECIOUS = ['Pt','Pd','Au','Ag'], INK = '#240c36', PRESSURE = 30, LARGER = 4;
const WISH = {
  hard:{button:'Hard to squeeze', ask:'Which metal mix is hardest to squeeze?', unit:'GPa', of:k=>k, who:()=>true},
  light:{button:'Hard to squeeze, but light', ask:'Hardest to squeeze for its weight?', unit:'GPa per g/cm³', of:(k,d)=>k/d.density, who:()=>true},
  cheap:{button:'Hard to squeeze, no precious metals', ask:'Hardest to squeeze, no precious metals?', unit:'GPa', of:k=>k, who:d=>!d.symbols.some(s=>PRECIOUS.includes(s))}};
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
let data, wish = 'hard', chosen, row = [], force = 0, turn = [-0.42, 0.6], run = 0, spots = [], open = false;

// ---- words ----------------------------------------------------------------------------------------------------
const count = d => { const c = {}; d.symbols.forEach(s => c[s] = (c[s] || 0) + 1); return Object.entries(c).sort((a, b) => b[1] - a[1]); };
const ratio = d => { const c = count(d); if (c.length < 2) return [1]; const g = (x, y) => y ? g(y, x % y) : x, q = g(c[0][1], c[1][1]); return c.map(x => x[1] / q); };
const title = d => { const t = count(d).map(x => NAMES[x[0]]).join(' and '); return t[0].toUpperCase() + t.slice(1); };
const sub = n => n > 1 ? '₀₁₂₃₄₅₆'[n] : '';
const short = d => d.id === 'Al' ? 'Al' : count(d).map((x, i) => x[0] + sub(ratio(d)[i])).join('');
const score = (k, d) => WISH[wish].of(k, d);
const num = v => v >= 100 ? Math.round(v) : v.toFixed(1);
const stiff = d => [d.physics || d.ai, d.slope || 4.5];
const left = (k, s, p) => Math.pow(1 + s * p / k, -1 / s);   // share of the volume left under pressure p (Murnaghan)

// ---- crystals -------------------------------------------------------------------------------------------------
const kept = {};
function crystal(d) {   // atoms of one cube, corners included, from -0.5 to 0.5
  if (kept[d.id]) return kept[d.id];
  const c = d.cell, cross = [c[1][1]*c[2][2]-c[1][2]*c[2][1], c[1][2]*c[2][0]-c[1][0]*c[2][2], c[1][0]*c[2][1]-c[1][1]*c[2][0]];
  const a = Math.cbrt(Math.abs(c[0][0]*cross[0] + c[0][1]*cross[1] + c[0][2]*cross[2]) * (d.group === 221 ? 1 : 4)), size = a < 5 ? 2 * a : a;
  const kinds = count(d).map(x => x[0]), atoms = [];
  for (let i = -5; i < 6; i++) for (let j = -5; j < 6; j++) for (let k = -5; k < 6; k++) d.frac.forEach((f, q) => {
    const p = [0, 1, 2].map(x => (f[0]+i)*c[0][x] + (f[1]+j)*c[1][x] + (f[2]+k)*c[2][x]);
    if (p.every(v => v > -0.05 && v < size + 0.05)) atoms.push([p.map(v => v / size - 0.5), kinds.indexOf(d.symbols[q])]);
  });
  let near = 9;
  for (const [p] of atoms.slice(1)) near = Math.min(near, Math.hypot(...p.map((v, x) => v - atoms[0][0][x])));
  return kept[d.id] = {atoms, r: near * 0.46};
}
function balls(x, d, X, Y, S, shrink) {   // returns how far the crystal reaches above and below Y
  const b = crystal(d), [cx, sx, cy, sy] = [Math.cos(turn[0]), Math.sin(turn[0]), Math.cos(turn[1]), Math.sin(turn[1])], r = b.r * S * shrink;
  const pts = b.atoms.map(([p, t]) => { const u = p[0]*cy + p[2]*sy, w = p[2]*cy - p[0]*sy; return [u, p[1]*cx - w*sx, p[1]*sx + w*cx, t]; }).sort((a, c) => a[2] - c[2]);
  for (const [px, py, pz, t] of pts) {
    const h = X + px*S*shrink, v = Y + py*S*shrink, deep = .55 + .45 * (pz + .87) / 1.74, g = x.createRadialGradient(h - r*.36, v - r*.42, r*.05, h, v, r);
    const tone = t ? [[255,255,255],[236,230,245],[128,108,150]] : [[205,192,220],[84,68,98],[30,14,42]];
    tone.forEach((c, i) => g.addColorStop([0, .45, 1][i], `rgb(${c.map((n, q) => Math.round(n*deep + [185,160,222][q]*(1 - deep)))})`));
    x.fillStyle = g; x.beginPath(); x.arc(h, v, r, 0, 7); x.fill();
  }
  return Math.max(...pts.map(p => Math.abs(p[1]))) * S * shrink + r;
}
function sheet(canvas, H) {
  const W = canvas.clientWidth, k = Math.min(devicePixelRatio || 1, 2);
  if (H) canvas.style.height = H + 'px'; else H = canvas.clientHeight;
  if (canvas.width !== Math.round(W*k) || canvas.height !== Math.round(H*k)) { canvas.width = Math.round(W*k); canvas.height = Math.round(H*k); }
  const x = canvas.getContext('2d'); x.setTransform(k, 0, 0, k, 0, 0); x.clearRect(0, 0, W, H); return [x, W, H];
}
const drawn = d => 1 - LARGER * (1 - Math.cbrt(left(...stiff(d), force)));
function bench() {
  const W0 = $('bench').clientWidth, cols = W0 < 800 ? 6 : 12, rows = 12 / cols, tall = cols === 6 ? 196 : Math.min(330, Math.max(270, W0 * .2));
  const [x, W] = sheet($('bench'), tall * rows), edge = cols === 6 ? 6 : Math.max(24, (W - 1500) / 2), step = (W - 2*edge) / cols, best = new Set(data.best[wish]);
  spots = [];
  for (let q = 0; q < rows; q++) { x.fillStyle = INK; x.fillRect(0, q*tall, W, cols === 6 ? 16 : 24); x.fillRect(0, q*tall + tall*.74, W, cols === 6 ? 7 : 10); }
  row.forEach((d, i) => {
    const X = edge + step * (i % cols + .5), top = Math.floor(i / cols) * tall, floor = top + tall*.74, S = Math.min(step * .56, tall * .42);
    if (d === chosen) { x.fillStyle = '#d3c2ec'; x.fillRect(X - step/2 + 2, top + (cols === 6 ? 16 : 24), step - 4, floor - top - (cols === 6 ? 16 : 24)); x.fillRect(X - step/2 + 2, floor + (cols === 6 ? 7 : 10), step - 4, tall*.26 - 10); }
    const s = drawn(d), full = crystal(d), reach = Math.max(...full.atoms.map(([p]) => { const w = p[2]*Math.cos(turn[1]) - p[0]*Math.sin(turn[1]); return Math.abs(p[1]*Math.cos(turn[0]) - w*Math.sin(turn[0])); }))*S*s + full.r*S*s;
    balls(x, d, X, floor - reach, S, s);
    const head = floor - 2*reach, w = step * .72;
    x.fillStyle = INK; x.fillRect(X - w/2, head - 12, w, 12); x.fillRect(X - w*.14, top, w*.28, Math.max(0, head - top - 12));
    x.textAlign = 'center'; x.font = `800 ${cols === 6 ? 15 : 20}px Anybody`; x.fillText(short(d), X, floor + (cols === 6 ? 25 : 38));
    x.font = `500 ${cols === 6 ? 10.5 : 14}px Anybody`;
    x.fillText(force > 29.9 ? `shrinks ${lost(d)}` : i > 9 ? (d.id === 'Al' ? 'aluminium' : 'softest') : best.has(d.id) ? 'confirmed' : d.physics ? 'missed' : 'unfinished', X, floor + (cols === 6 ? 41 : 58));
    spots.push([X - step/2, top, step, tall, d]);
  });
}
const lost = d => Math.round(100 * (1 - left(...stiff(d), PRESSURE))) + '%';
function big() { const [x, W, H] = sheet($('big')); balls(x, chosen, W/2, H/2, Math.min(W, H) * .5, 1); }
function paint() { bench(); big(); if (innerWidth >= 800) $('ask').style.fontStretch = 125 - 60 * force / PRESSURE + '%'; }

function press() {
  const me = ++run, t0 = performance.now(), from = force, to = force > 0 ? 0 : PRESSURE;
  $('squeeze').textContent = to ? 'Let go' : 'Squeeze them all';
  const step = t => { if (me !== run) return; const u = calm ? 1 : Math.min(1, Math.max(0, t - t0) / 1200); force = from + (to - from) * u*u*(3 - 2*u); paint(); if (u < 1) requestAnimationFrame(step); };
  requestAnimationFrame(step);
}

// ---- page -----------------------------------------------------------------------------------------------------
function show() {
  const d = chosen, w = WISH[wish], pool = data.pool.filter(w.who), order = pool.filter(d => d.physics).sort((a, b) => score(b.physics, b) - score(a.physics, a));
  $('title').textContent = title(d);
  const c = count(d), r = ratio(d);
  $('parts').innerHTML = c.length < 2 ? 'Pure metal, for comparison' : (r[0] === r[1] ? 'Half and half' : `${r[0]} parts to ${r[1]}`) + `<i></i>${NAMES[c[0][0]]}<i class="w"></i>${NAMES[c[1][0]]}`;
  const max = Math.max(...pool.flatMap(d => [score(d.ai, d), d.physics ? score(d.physics, d) : 0])) * 1.02, at = v => 100 * v / max;
  const p = d.physics && score(d.physics, d), a = d.ai && score(d.ai, d);
  $('scale').innerHTML = (p ? `<i class="solid" style="left:${at(p)}%"></i><div class="p" style="left:${Math.max(14, Math.min(86, at(p)))}%">Physics check <b>${num(p)}</b></div>` : '') +
    (a ? `<i class="hollow" style="left:${at(a)}%"></i><div class="a" style="left:${Math.max(12, Math.min(88, at(a)))}%">AI's guess <b>${num(a)}</b></div>` : '');
  const off = a && p && Math.round(100 * (a / p - 1)), unit = ` The scale is stiffness in ${w.unit}.`;
  $('say').textContent = (!a ? 'Many everyday things are made of it, from cans to bicycles.' : !p ? 'The physics check did not finish for this mix.' :
    `Number ${order.indexOf(d) + 1} of ${order.length} in the physics check. The guess was ${off === 0 ? 'less than 1% off' : Math.abs(off) + '% too ' + (off > 0 ? 'high' : 'low')}.`) +
    (d.physics && d.known && Math.abs(d.known / d.physics - 1) > .2 ? ` The open dataset says ${num(d.known)} GPa for this mix and this check says ${num(d.physics)}, so treat it with care.` : '') + unit;
  document.querySelectorAll('#wishes button').forEach(b => b.setAttribute('aria-pressed', b.dataset.w === wish));
  paint();
}
function list() {
  const w = WISH[wish], pool = data.pool.filter(w.who), best = new Set(data.best[wish]);
  $('all').textContent = open ? 'Close the full list' : `See all ${pool.length} mixes`;
  $('table').innerHTML = !open ? '' : `<table><thead><tr><th>Mix</th><th class="num">AI's guess</th><th class="num">Physics check</th><th></th></tr></thead><tbody>` + [...pool].sort((a, b) => score(b.ai, b) - score(a.ai, a)).map(d =>
    `<tr><td><button data-id="${d.id}">${title(d)} ${short(d)}</button></td><td class="num">${num(score(d.ai, d))}</td><td class="num">${d.physics ? num(score(d.physics, d)) : 'failed'}</td><td>${best.has(d.id) ? 'best fifth' : ''}</td></tr>`).join('') + '</tbody></table>';
}
function setWish(w) {
  wish = w; run++; force = 0; $('squeeze').textContent = 'Squeeze them all';
  const by = i => data.pool.find(d => d.id === i), best = new Set(data.best[w]), pool = data.pool.filter(WISH[w].who);
  row = [...data.picks[w].map(by), {physics: data.aluminium.K, slope: data.aluminium.K1, ai: null, id: 'Al', symbols: ['Al'], cell: [[0,2.02,2.02],[2.02,0,2.02],[2.02,2.02,0]], frac: [[0,0,0]], group: 225, density: 2.7},
         pool.filter(d => d.physics).sort((a, b) => a.physics - b.physics)[0]];
  chosen = row.find(d => best.has(d.id)) || row[0];
  $('ask').textContent = WISH[w].ask;
  const s = data.score[w];
  $('verdict').textContent = `${s.net} of the AI's 10 picks were confirmed`;
  const missing = pool.filter(d => !d.physics).length;
  $('how').textContent = `Quantum physics was used to calculate ${pool.length} mixes. ${missing ? `${missing} of them did not finish and count${missing > 1 ? '' : 's'} as not confirmed. ` : ''}A pick is confirmed when it lands in the best ${best.size}. The AI had never seen a mix made only of these 16 metals. It had seen the pure metals. This is a calculation, not a laboratory test, and the AI learned from calculations of the same kind.`;
  $('race').innerHTML = [['The AI', 'net'], ['Simpler AI (random forest)', 'forest'], ['Averaging the two metals', 'mixture'], ['Fast simulation', 'lammps'], ['Picked at random', 'random']].map(([t, m]) => [t, s[m], data.off[m]]).map(([t, v, o]) =>
    `<span>${t}</span><span class="dots" aria-hidden="true">${Array.from({length: 10}, (_, i) => `<i class="${i < v ? 'y' : ''}"></i>`).join('')}</span><b>${v} of 10</b><span class="off">${o ? `guesses typically ${Math.round(o)}% off` : 'no guess'}</span>`).join('');
  list(); show();
}
function turning(c) {
  let from = null;
  c.onpointerdown = e => { from = [e.clientX, e.clientY, ...turn]; c.setPointerCapture(e.pointerId); };
  c.onpointermove = e => { if (from) { turn = [Math.max(-1.5, Math.min(1.5, from[2] - (e.clientY - from[1]) / 150)), from[3] + (e.clientX - from[0]) / 150]; paint(); } };
  c.onpointerup = c.onpointercancel = () => from = null;
  c.onkeydown = e => { const m = {ArrowLeft:[0,-.15],ArrowRight:[0,.15],ArrowUp:[.15,0],ArrowDown:[-.15,0]}[e.key]; if (m) { e.preventDefault(); turn = [turn[0] + m[0], turn[1] + m[1]]; paint(); } };
}
Promise.all([fetch('/data.json').then(r => r.json()), document.fonts.load('800 20px Anybody')]).then(([j]) => {
  data = j;
  $('wishes').innerHTML = Object.entries(WISH).map(([k, w]) => `<button data-w="${k}">${w.button}</button>`).join('');
  $('wishes').onclick = e => e.target.dataset.w && setWish(e.target.dataset.w);
  $('bench').onclick = e => { const b = $('bench').getBoundingClientRect(), [X, Y] = [e.clientX - b.left, e.clientY - b.top], s = spots.find(s => X >= s[0] && X < s[0]+s[2] && Y >= s[1] && Y < s[1]+s[3]); if (s) { chosen = s[4]; show(); } };
  $('bench').onkeydown = e => { const m = {ArrowLeft: -1, ArrowRight: 1}[e.key]; if (m) { e.preventDefault(); chosen = row[(Math.max(0, row.indexOf(chosen)) + m + row.length) % row.length]; show(); } };
  $('squeeze').onclick = press;
  $('all').onclick = () => { open = !open; list(); };
  $('table').onclick = e => { const id = e.target.dataset.id; if (id) { chosen = row.find(d => d.id === id) || data.pool.find(d => d.id === id); show(); $('big').scrollIntoView({behavior: calm ? 'auto' : 'smooth', block: 'center'}); } };
  turning($('big'));
  addEventListener('resize', paint);
  setWish('hard');
});
