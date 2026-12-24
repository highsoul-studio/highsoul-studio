// Redraws scripts/src/dynyamic.json, the moving friends of the Dynyamic slice, with the app's own brush.
// Only needed when a friend changes in the app:
//   node scripts/dynyamic.mjs <Dynyamic repo>
// The app draws on a canvas. This hands it a canvas that writes SVG paths down instead, five drawings a second.
import { readFileSync, writeFileSync } from "fs";
import vm from "vm";
const web = process.argv[2] + "/web/", FPS = 5, INK = "#43322f";
// The cat plays its five-minute card; the others rest until it is their turn, then do what they do when petted
const CAST = [["cat", 0, "bell", 7], ["dog", 0, "propeller", 3], ["rabbit", 0, "clover", 2.7], ["bear", 0, "nightcap", 3.8], ["duck", 1, "tube", 2.6]];

// Drop the points a straight line can do without (Ramer, Douglas, Peucker)
const thin = (p, eps = .7) => {
  if (p.length < 3) return p;
  const [a, b] = [p[0], p.at(-1)], dx = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dx, dy); let far = 0, k = 0;
  p.forEach(([x, y], i) => { const d = l ? Math.abs((x - a[0]) * dy - (y - a[1]) * dx) / l : Math.hypot(x - a[0], y - a[1]); if (d > far) far = d, k = i; });
  return far <= eps ? [a, b] : [...thin(p.slice(0, k + 1), eps).slice(0, -1), ...thin(p.slice(k), eps)];
};
const same = (a, b) => a[0] == b[0] && a[1] == b[1];
// Whole half-pixels, relative steps. Thinned in two halves so that a ring keeps its shape
const path = (pts, ring) => {
  const h = pts.length >> 1, q = [...thin(pts.slice(0, h + 1)).slice(0, -1), ...thin(pts.slice(h))].map(v => v.map(n => Math.round(n * 2)));
  let at = [0, 0]; const step = q.map(p => { const d = [p[0] - at[0], p[1] - at[1]]; at = p; return d; }).filter((d, i) => i < 2 || d[0] || d[1]);
  const n = d => d.join(" ").replace(/ -/g, "-");
  return "M" + n(step[0]) + "l" + n(step.slice(1).flat()) + (ring ? "z" : "");
};

function record(paint) {
  const out = []; let pts = [], open = 0, stack = [], run = null;
  const flush = () => { if (!run) return; let { p, w, c } = run; run = null; const ring = p.length > 4 && same(p[0], p.at(-2)) && same(p[1], p.at(-1)); out.push({ d: path(ring ? p.slice(0, -2) : p, ring), stroke: c, w: Math.round(w.reduce((a, b) => a + b) / w.length * 2) / 2 }); };
  const g = new Proxy({
    globalAlpha: 1, beginPath() { pts = []; }, moveTo(...p) { pts = [p]; }, lineTo(...p) { pts.push(p); }, closePath() {}, setTransform() {}, clearRect() {},
    // The brush draws one line as many short ones that share an end. Put them back together
    stroke() { if (run && run.c == this.strokeStyle && same(run.p.at(-1), pts[0]) && run.brush && pts.length <= 5) run.p.push(...pts.slice(1)), run.w.push(this.lineWidth); else { flush(); run = { p: [...pts], w: [this.lineWidth], c: this.strokeStyle, brush: pts.length <= 5 }; } },
    fill() { flush(); out.push({ d: path(pts), fill: this.fillStyle, a: this.globalAlpha }); },
    save() { flush(); stack.push(open); }, restore() { flush(); while (open > stack.at(-1)) out.push("</g>"), open--; stack.pop(); },
    translate(x, y) { out.push(`<g transform="translate(${+(x * 2).toFixed(1)} ${+(y * 2).toFixed(1)})">`); open++; },
    clip() { flush(); out.push({ clip: path(pts) }); open++; }
  }, { get: (o, k) => { if (k in o || ["fillStyle", "strokeStyle", "lineWidth", "lineCap", "lineJoin"].includes(k)) return o[k]; throw Error("the app's brush now uses " + String(k)); } });
  paint(g); flush(); return out;
}

function markup(ops, id) {
  // A shape filled and then outlined is one element
  const rings = new Set(ops.map(o => o.d)), whole = d => rings.has(d + "z") ? d + "z" : d;
  for (const o of ops) if (o.fill) o.d = whole(o.d); else if (o.clip) o.clip = whole(o.clip);
  ops = ops.filter((o, i) => { const n = ops[i + 1]; if (o.fill && n?.stroke && n.d == o.d && o.a == 1) { n.fill = o.fill; return false; } return true; });
  // Neighbours in one color become one path: cheeks, dots, dashes
  ops = ops.reduce((all, o) => { const p = all.at(-1); if (o.d && p?.d && p.d.length < 150 && o.fill == p.fill && o.stroke == p.stroke && o.w == p.w && (o.a ?? 1) == 1 && (p.a ?? 1) == 1) p.d += o.d; else all.push({ ...o, ...(typeof o == "string" && { raw: o }) }); return all; }, []);
  const uses = {}; for (const o of ops) { const d = o.d || o.clip; if (d) uses[d] = (uses[d] || 0) + (o.clip ? 2 : 1); }
  const names = Object.keys(uses).filter(d => uses[d] > 1 && d.length > 40), ref = d => names.includes(d) ? `<use href="#${id}${names.indexOf(d)}"` : `<path d="${d}"`;
  let clips = 0;
  return (names.length ? "<defs>" + names.map((d, i) => `<path id="${id}${i}" d="${d}"/>`).join("") + "</defs>" : "") + ops.map(o => {
    if (o.raw) return o.raw;
    if (o.clip) { const c = `${id}c${clips++}`; return `<clipPath id="${c}">${ref(o.clip)}/></clipPath><g clip-path="url(#${c})">`; }
    return ref(o.d) + (o.fill ? ` fill="${o.fill}"` : "") + (o.stroke ? (o.stroke == INK ? "" : ` stroke="${o.stroke}"`) + (o.w == 5 ? "" : ` stroke-width="${o.w * 2}"`) : ' stroke="none"') + (o.a < 1 ? ` opacity="${o.a}"` : "") + "/>";
  }).join("");
}

const result = {};
CAST.forEach(([who, coat, item, long], n) => {
  let g; const cv = { clientWidth: 300, clientHeight: 212, getContext: () => new Proxy({}, { get: (_, k) => typeof g?.[k] == "function" ? g[k].bind(g) : g ? g[k] : () => {}, set: (_, k, v) => { if (g) g[k] = v; return true; } }) };
  const box = vm.createContext({ matchMedia: () => ({ matches: false }), performance: { now: () => 0 }, setTimeout() {}, clearTimeout() {}, cancelAnimationFrame() {}, devicePixelRatio: 1, cv });
  vm.runInContext(["cast", "draw", "play"].map(f => readFileSync(web + f + ".js", "utf8")).join("\n"), box);
  const play = scene => { const p = vm.runInContext(`PLAY.play(cv, "${who}", "${scene}", { coat: ${coat}, item: "${item}" })`, box); p.stop(); return p; };
  const shoot = (p, k, id, from = 0, step = 1 / FPS) => Array.from({ length: k }, (_, i) => markup(record(c => { g = c; p.draw(from + i * step); }), id + i + "_"));
  const id = "abcde"[n], act = play(who == "cat" ? "five" : "hi"), out = {};
  if (who != "cat") { out.rest = shoot(act, 3, id + "r", 3.1, 1 / 8);  // three wobbles of one pose, between the wave and the blink
    g = null; act.poke(who); }
  out.act = shoot(act, Math.round(long * FPS), id);
  result[who] = out;
  console.log(who.padEnd(7), out.act.length, "drawings", (JSON.stringify(out).length / 1024).toFixed(0), "KB");
});
writeFileSync(new URL("src/dynyamic.json", import.meta.url), JSON.stringify(result));
