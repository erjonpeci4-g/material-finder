const $ = id => document.getElementById(id);
const NAMES = {Mg:'magnesium',Al:'aluminium',Ti:'titanium',Cr:'chromium',Fe:'iron',Co:'cobalt',Ni:'nickel',Cu:'copper',Zr:'zirconium',Mo:'molybdenum',Pd:'palladium',Ag:'silver',Ta:'tantalum',W:'tungsten',Pt:'platinum',Au:'gold'};
const PRECIOUS = ['Pt','Pd','Au','Ag'];
const WISH = {
  hard:{button:'Hardest to squeeze', ask:'Which metal mix is hardest to squeeze?', unit:'GPa', of:(k,d)=>k, who:()=>true, title:'hardest to squeeze'},
  light:{button:'Hard to squeeze, but light', ask:'Which metal mix is hard to squeeze but light?', unit:'GPa per g/cm³', of:(k,d)=>k/d.density, who:()=>true, title:'hardest for their weight'},
  cheap:{button:'Hard to squeeze, no precious metals', ask:'Which mix is hard to squeeze without precious metals?', unit:'GPa', of:(k,d)=>k, who:d=>!d.symbols.some(s=>PRECIOUS.includes(s)), title:'hardest without precious metals'}};
const ALU = {symbols:['Al'], cell:[[0,2.02,2.02],[2.02,0,2.02],[2.02,2.02,0]], frac:[[0,0,0]], group:225, physics:0, slope:0};
let data, wish = 'hard', chosen, showAll = false, force = 0, turn = [-0.42, 0.6], run = 0;

const counts = d => { const c = {}; d.symbols.forEach(s => c[s] = (c[s] || 0) + 1); return Object.entries(c).sort((a, b) => b[1] - a[1]); };
function mix(d) {
  const [a, b] = counts(d), g = (x, y) => y ? g(y, x % y) : x, q = g(a[1], b[1]);
  const t = `${NAMES[a[0]]} and ${NAMES[b[0]]}`;
  return {name: t[0].toUpperCase() + t.slice(1), parts: a[1] === b[1] ? 'half and half' : `${a[1] / q} parts to ${b[1] / q}`};
}
// Volume left under pressure p, from the fitted curve (Murnaghan).
const left = (p, k, s) => Math.pow(1 + s * p / k, -1 / s);

// ---- crystals -------------------------------------------------------------------------------------------------
function block(d) {
  const c = d.cell, det = Math.abs(c[0][0]*(c[1][1]*c[2][2]-c[1][2]*c[2][1]) - c[0][1]*(c[1][0]*c[2][2]-c[1][2]*c[2][0]) + c[0][2]*(c[1][0]*c[2][1]-c[1][1]*c[2][0]));
  const a = Math.cbrt(det * (d.group === 221 ? 1 : 4)), size = a < 5 ? 2 * a : a, kinds = d.symbols.length > 1 ? counts(d).map(x => x[0]) : d.symbols, out = [];
  const n = 5;
  for (let i = -n; i <= n; i++) for (let j = -n; j <= n; j++) for (let k = -n; k <= n; k++) d.frac.forEach((f, q) => {
    const p = [0, 1, 2].map(x => (f[0]+i)*c[0][x] + (f[1]+j)*c[1][x] + (f[2]+k)*c[2][x]);
    if (p.every(v => v > -0.05 && v < size + 0.05)) out.push([p.map(v => v / size - 0.5), kinds.indexOf(d.symbols[q])]);
  });
  let near = 9;
  for (let i = 1; i < out.length; i++) near = Math.min(near, Math.hypot(...out[0][0].map((v, x) => v - out[i][0][x])));
  return {atoms: out, r: near * 0.46};
}
function draw(canvas, b, k, s) {
  const box = canvas.getBoundingClientRect(), dpr = Math.min(devicePixelRatio || 1, 2), W = box.width, H = box.height, x = canvas.getContext('2d');
  if (canvas.width !== Math.round(W * dpr)) { canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr); }
  x.setTransform(dpr, 0, 0, dpr, 0, 0); x.clearRect(0, 0, W, H);
  const shrink = 1 - 3 * (1 - Math.cbrt(left(force, k, s))), S = Math.min(W, H) * 0.45, [cx, sx, cy, sy] = [Math.cos(turn[0]), Math.sin(turn[0]), Math.cos(turn[1]), Math.sin(turn[1])];
  const pts = b.atoms.map(([p, t]) => { const X = p[0]*cy + p[2]*sy, Z = -p[0]*sy + p[2]*cy, Y = p[1]*cx - Z*sx, Q = p[1]*sx + Z*cx; return [X*shrink, Y*shrink, Q, t]; }).sort((a, c) => a[2] - c[2]);
  const r = b.r * S * shrink, reach = Math.max(...pts.map(p => Math.abs(p[1]))) * S + r, mid = H / 2, jaw = 26;
  const bar = (y, up) => { x.fillStyle = '#1d262c'; x.fillRect(W*0.06, up ? y - jaw : y, W*0.88, jaw); x.fillRect(W*0.41, up ? 0 : y + jaw, W*0.18, up ? Math.max(0, y - jaw) : Math.max(0, H - y - jaw)); };
  bar(mid - reach - 3, true); bar(mid + reach + 3, false);
  for (const [px, py, pz, t] of pts) {
    const X = W/2 + px*S, Y = mid + py*S, far = (pz + 0.87) / 1.74, g = x.createRadialGradient(X - r*.35, Y - r*.4, r*.08, X, Y, r);
    const tone = t ? [[255,255,255],[226,232,235],[120,132,140]] : [[190,201,208],[84,98,107],[29,38,44]];
    tone.forEach((c, i) => g.addColorStop([0, .5, 1][i], `rgb(${c.map(v => Math.round(v*(.62+.38*far) + 195*(.38-.38*far))).join()})`));
    x.fillStyle = g; x.beginPath(); x.arc(X, Y, r, 0, 7); x.fill();
  }
}
let shapes = [];
function paint() { draw($('c0'), shapes[0], chosen.physics || chosen.ai, chosen.slope || 4.5); draw($('c1'), shapes[1], data.aluminium.K, data.aluminium.K1); }
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
function press() {
  const me = ++run, t0 = performance.now(), from = force, to = force > 0 ? 0 : 30;
  $('squeeze').textContent = to ? 'Let go' : 'Squeeze both';
  $('l0').textContent = $('l1').textContent = '';
  const step = t => { if (me !== run) return; const u = calm ? 1 : Math.min(1, (t - t0) / 1100); force = from + (to - from) * u * u * (3 - 2*u); paint();
    if (u < 1) return requestAnimationFrame(step);
    if (to) { $('l0').textContent = `Shrinks ${lost(chosen.physics || chosen.ai, chosen.slope || 4.5)}`; $('l1').textContent = `Shrinks ${lost(data.aluminium.K, data.aluminium.K1)}`; } };
  requestAnimationFrame(step);
}
const lost = (k, s) => Math.round(100 * (1 - left(30, k, s))) + '%';
function release() { run++; force = 0; $('squeeze').textContent = 'Squeeze both'; $('l0').textContent = $('l1').textContent = ''; }

// ---- page -----------------------------------------------------------------------------------------------------
const score = (k, d) => WISH[wish].of(k, d);
const num = v => v >= 100 ? Math.round(v) : v.toFixed(1);
function pick(d, keep) { chosen = d; shapes = [block(d), block(ALU)]; if (!keep) release(); show(); }
function show() {
  const w = WISH[wish], m = mix(chosen), pool = data.pool.filter(w.who), checked = pool.filter(d => d.physics).sort((a, b) => score(b.physics, b) - score(a.physics, a));
  $('ask').textContent = w.ask;
  $('wishes').querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', b.dataset.w === wish));
  $('n0').textContent = m.name; $('m0').innerHTML = `${m.parts} <s>${NAMES[counts(chosen)[0][0]]}</s><s class="w">${NAMES[counts(chosen)[1][0]]}</s>`;
  const place = checked.indexOf(chosen) + 1, off = chosen.physics && Math.round(100 * (chosen.ai / chosen.physics - 1));
  $('found').innerHTML = `<b class="ai">${num(score(chosen.ai, chosen))}</b><span><span class="ai">AI's guess</span>, in ${w.unit}</span>` + (chosen.physics ?
    `<b class="phys">${num(score(chosen.physics, chosen))}</b><span><span class="phys">Physics check</span>, number ${place} of ${checked.length}. The guess was ${off === 0 ? 'less than 1% off' : Math.abs(off) + '% too ' + (off > 0 ? 'high' : 'low')}.</span>` :
    '<b class="phys">–</b><span>The physics check did not finish for this one.</span>');
  const top = data.picks[wish].map(i => data.pool.find(d => d.id === i));
  const rows = showAll ? [...pool].sort((a, b) => score(b.ai, b) - score(a.ai, a)) : top;
  $('title').textContent = showAll ? `All ${pool.length}, the AI's order` : `The AI's ten ${w.title}`;
  $('all').textContent = showAll ? 'Back to the ten' : `Show all ${pool.length}`;
  $('list').className = showAll ? 'all' : '';
  const max = Math.max(...pool.flatMap(d => [score(d.ai, d), d.physics ? score(d.physics, d) : 0])) * 1.04, best = new Set(data.best[wish]);
  $('list').innerHTML = rows.map((d, i) => { const m = mix(d); return `<li><button data-id="${d.id}" aria-current="${d === chosen}"><span class="n">${i + 1}</span><span class="w">${m.name}<br><small>${m.parts}</small></span>
    <span class="rule"><span class="a" style="left:${100 * score(d.ai, d) / max}%"></span>${d.physics ? `<span class="p" style="left:${100 * score(d.physics, d) / max}%"></span>` : ''}</span>
    <span class="v">${showAll ? (best.has(d.id) ? 'Best fifth' : '') : best.has(d.id) ? 'Confirmed' : 'Missed'}</span></button></li>`; }).join('');
  const s = data.score[wish], n = best.size;
  $('verdict').textContent = `${s.net} of the AI's 10 picks were confirmed`;
  $('how').textContent = `Every one of the ${pool.length} mixes was calculated. A pick is confirmed when it lands in the best ${n}. The AI had never seen any mix of these metals.`;
  $('race').innerHTML = [['The AI', s.net], ['Averaging the two metals', s.mixture], ['Fast simulation (LAMMPS)', s.lammps], ['Picked at random', s.random]].map(([t, v]) =>
    `<span>${t}</span><span class="pips" aria-hidden="true">${Array.from({length: 10}, (_, i) => `<i class="${i < v ? 'y' : ''}"></i>`).join('')}</span><b>${v} of 10</b>`).join('');
  paint();
}
function setWish(w) { wish = w; showAll = false; const best = new Set(data.best[w]); pick(data.pool.find(d => d.id === (data.picks[w].find(i => best.has(i)) || data.picks[w][0]))); }

fetch('/data.json').then(r => r.json()).then(j => {
  data = j;
  $('wishes').innerHTML = Object.entries(WISH).map(([k, w]) => `<button data-w="${k}">${w.button}</button>`).join('');
  $('wishes').onclick = e => e.target.dataset.w && setWish(e.target.dataset.w);
  $('list').onclick = e => { const b = e.target.closest('button'); if (!b) return; const y = $('list').scrollTop; pick(data.pool.find(d => d.id === b.dataset.id)); $('list').scrollTop = y;
    $('list').querySelector(`[data-id="${b.dataset.id}"]`).focus({preventScroll: true}); if (innerWidth < 900) $('c0').scrollIntoView({behavior: calm ? 'auto' : 'smooth', block: 'center'}); };
  $('all').onclick = () => { showAll = !showAll; show(); };
  $('squeeze').onclick = press;
  for (const c of [$('c0'), $('c1')]) {
    let from = null;
    c.onpointerdown = e => { from = [e.clientX, e.clientY, ...turn]; c.setPointerCapture(e.pointerId); };
    c.onpointermove = e => { if (!from) return; turn = [Math.max(-1.5, Math.min(1.5, from[2] - (e.clientY - from[1]) / 140)), from[3] + (e.clientX - from[0]) / 140]; paint(); };
    c.onpointerup = c.onpointercancel = () => from = null;
    c.onkeydown = e => { const m = {ArrowLeft:[0,-.15],ArrowRight:[0,.15],ArrowUp:[.15,0],ArrowDown:[-.15,0]}[e.key]; if (m) { e.preventDefault(); turn = [turn[0] + m[0], turn[1] + m[1]]; paint(); } };
  }
  addEventListener('resize', paint);
  setWish('hard');
});
