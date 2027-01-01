"""Builds assets/*.svg for the profile README.

  uv run --with uharfbuzz --with pillow scripts/build.py [garden]

"garden" redraws only the slice with the numbers, which a daily job does from
data/*.json. The fonts in scripts/src hold only the characters drawn here.
scripts/src/dynyamic.json holds the app's own drawings, made by dynyamic.mjs.

One tall picture cut into eight slices, so each slice can carry its own link,
and a row of six link buttons below it.
Every slice has a wide (840) and a narrow (400, "-m") drawing, each with a still
"-calm" copy for people who ask for reduced motion. Text is turned
into outlines because GitHub does not load web fonts inside images.
"""
import base64, io, json, math, random, re, sys
from collections import Counter
from datetime import date, timedelta
from pathlib import Path
import uharfbuzz as hb
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
NIGHT, BLUE, DAWN, PEACH, MORNING, DAY, MEADOW = "#10213f", "#1d3b6b", "#3e6aa8", "#ffd9c2", "#bfe0f7", "#e2f0fb", "#bfe0b0"
INK, THREAD, CORAL, WHITE = "#16264a", "#ffd56b", "#e2603c", "#ffffff"
SOFT = "#c9d8ef"  # secondary text on the blues


class Face:
    def __init__(self, file):
        self.font = hb.Font(hb.Face((ROOT / "scripts/src" / file).read_bytes())); self.upem = self.font.face.upem

    def shape(self, s):
        buf = hb.Buffer(); buf.add_str(s); buf.guess_segment_properties()
        hb.shape(self.font, buf); return buf

    def width(self, s, size):
        return sum(p.x_advance for p in self.shape(s).glyph_positions) * size / self.upem


DISPLAY, BODY, BOLD = Face("Unbounded-700.ttf"), Face("Nunito-600.ttf"), Face("Nunito-800.ttf")


def text(s, x, y, size, fill, face=BODY, anchor="start"):
    k = size / face.upem
    if anchor != "start": x -= face.width(s, size) * (0.5 if anchor == "middle" else 1)
    out, pen = [], x
    buf = face.shape(s)
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        ox, oy = pen + pos.x_offset * k, y - pos.y_offset * k
        def n(px, py): return f"{ox + px * k:.1f} {oy - py * k:.1f}"
        fn = hb.DrawFuncs()
        fn.set_move_to_func(lambda a, b, _: out.append("M" + n(a, b)))
        fn.set_line_to_func(lambda a, b, _: out.append("L" + n(a, b)))
        fn.set_quadratic_to_func(lambda a, b, c, d, _: out.append("Q" + n(a, b) + " " + n(c, d)))
        fn.set_cubic_to_func(lambda a, b, c, d, e, f, _: out.append("C" + n(a, b) + " " + n(c, d) + " " + n(e, f)))
        fn.set_close_path_func(lambda _: out.append("Z"))
        face.font.draw_glyph(info.codepoint, fn, None)
        pen += pos.x_advance * k
    return f'<path fill="{fill}" d="{"".join(out)}"/>'


def lines(rows, x, y, size, fill, face=BODY, lead=1.35):
    return "".join(text(r, x, y + i * size * lead, size, fill, face) for i, r in enumerate(rows))


def pill(label, x, y, bg, fg, size=17):
    w = BOLD.width(label, size) + 44
    return f'<rect x="{x}" y="{y}" width="{w:.1f}" height="44" rx="22" fill="{bg}"/>' + text(label, x + 22, y + 28, size, fg, BOLD)


def clouds(w, h, color, seed, rise, cls):
    """A soft scalloped bank that fills the bottom edge with `color`."""
    r, x, d = random.Random(seed), -60, []
    while x < w + 60:
        rad = r.uniform(26, 52) * (1 if w > 500 else .8)
        d.append(f'<circle cx="{x:.0f}" cy="{h - rise + rad * .55:.0f}" r="{rad:.0f}"/>')
        x += rad * 1.25
    return f'<g class="{cls}" fill="{color}">{"".join(d)}<rect x="-60" y="{h - rise + 24:.0f}" width="{w + 120}" height="{rise + 10}"/></g>'


def thread(d, i, color=THREAD, width=5, extra=""):
    """The thread, plus a glint that travels down the page slice by slice."""
    a = f'd="{d}" fill="none" stroke-linecap="round" stroke-linejoin="round"'
    return (f'<path {a} stroke="{color}" stroke-width="{width}"{extra}/>'
            f'<path {a} stroke="#fff" stroke-width="{width}" pathLength="1000" class="glint" style="animation-delay:{2.8 + i * 2.2:.1f}s"/>')


CSS = """
.glint{stroke-dasharray:40 2000;stroke-dashoffset:60;animation:glint 14s linear infinite}
@keyframes glint{0%{stroke-dashoffset:60}19%,100%{stroke-dashoffset:-1020}}
.da{animation:drift 13s ease-in-out infinite alternate}.db{animation:drift 17s ease-in-out infinite alternate-reverse}
@keyframes drift{from{transform:translateX(-16px)}to{transform:translateX(16px)}}
.bob{animation:bob 5s ease-in-out infinite alternate}.bob2{animation:bob 6.5s ease-in-out infinite alternate-reverse}
@keyframes bob{from{transform:translateY(-4px)}to{transform:translateY(5px)}}
.halo{transform-box:fill-box;transform-origin:center;animation:halo 5s ease-in-out infinite alternate}
@keyframes halo{from{transform:scale(.94)}to{transform:scale(1.07)}}
.still{display:none}
"""
CALM = ".glint,.live{display:none}"  # the still drawing, served to people who ask for reduced motion


def svg(name, w, h, title, bg, body, css="", corner="", still=""):
    clip = {"top": f"M0 {h}V36Q0 0 36 0H{w-36}Q{w} 0 {w} 36V{h}Z", "bottom": f"M0 0H{w}V{h-36}Q{w} {h} {w-36} {h}H36Q0 {h} 0 {h-36}Z"}.get(corner, f"M0 0H{w}V{h}H0Z")
    for suffix, style, body in (("", CSS + css, body), ("-calm", CALM, still or body)):
        out = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{title}">'
               f'<title>{title}</title><style>{style}</style><clipPath id="c"><path d="{clip}"/></clipPath>'
               f'<g clip-path="url(#c)"><rect width="{w}" height="{h}" fill="{bg}"/>{body}</g></svg>')
        (ROOT / "assets" / f"{name}{suffix}.svg").write_text(out)
        print(f"{name + suffix:28} {len(out) / 1024:6.1f} KB")


def hero(m):
    w, h = (400, 560) if m else (840, 440)
    cx, cy, R = (200, 350, 62) if m else (652, 150, 82)
    r = random.Random(4)
    spots = [(r.uniform(12, w-12), r.uniform(14, h-120)) for _ in range(70 if m else 90)]
    spots = [(x, y) for x, y in spots if not (x < (380 if m else 525) and 34 < y < (262 if m else 318))]
    stars = "".join(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r.choice([1.2,1.6,2.2])}" fill="#fff" class="tw" style="animation-delay:{-r.uniform(0,6):.1f}s"/>' for x, y in spots)
    yarn = "".join(f'<ellipse cx="{cx}" cy="{cy}" rx="{R}" ry="{R * e:.0f}" transform="rotate({a} {cx} {cy})"/>' for a, e in [(0,.42),(28,.62),(58,.36),(88,.7),(118,.46),(150,.58)])
    if m:
        d = f"M{cx+20} {cy+58}C{cx+60} {cy+110} 330 430 318 470C308 506 262 500 268 466C274 436 330 452 320 500C314 530 300 540 300 560"
        mug = (300, 392)
        note = (44, 388)
    else:
        d = f"M{cx-30} {cy+74}C{cx-60} 262 560 262 540 292C522 322 566 344 588 316C606 290 568 270 560 304C552 352 640 392 640 440"
        mug = (706, 262); note = (470, 196)
    mx, my = mug
    cup = (f'<g class="bob"><path d="M{mx+46} {my+16}h10a15 15 0 0 1 0 30h-12" fill="none" stroke="#f6f1e7" stroke-width="8"/>'
           f'<path d="M{mx} {my+4}q0-6 6-6h40q6 0 6 6v34q0 22-22 22h-8q-22 0-22-22z" fill="#f6f1e7"/><ellipse cx="{mx+26}" cy="{my+5}" rx="20" ry="4" fill="#8a5a44"/>'
           f'<path class="steam" d="M{mx+18} {my-12}q-7-9 0-17t0-17M{mx+34} {my-12}q-7-9 0-17t0-17" fill="none" stroke="#f6f1e7" stroke-width="3.5" stroke-linecap="round"/></g>')
    nx, ny = note
    memo = (f'<g class="bob2"><g transform="rotate(-9 {nx+30} {ny+30})"><path d="M{nx+8} {ny}h46q8 0 8 8v34l-18 18h-36q-8 0-8-8v-44q0-8 8-8z" fill="#9fd0ff"/><path d="M{nx+62} {ny+42}h-10q-8 0-8 8v10z" fill="#6fb0ee"/>'
            f'<path d="M{nx+13} {ny+18}h34M{nx+13} {ny+31}h24" stroke="{NIGHT}" stroke-width="4" stroke-linecap="round"/></g></g>')
    tie = (f"M{nx+64} {ny+26}C{nx+90} {ny+30} {cx-R-14} {cy+46} {cx-R*.7:.0f} {cy+26}M{mx+63} {my+31}C{mx+86} {my+10} {cx+R+44} {cy+6} {cx+R*.8:.0f} {cy-8}")
    tie = f'<path d="{tie}" fill="none" stroke="{THREAD}" stroke-width="3" stroke-linecap="round" opacity=".8"/>'
    if m:
        words = text("HIGHSOUL", 28, 92, 50, WHITE, DISPLAY) + lines(["I’m a frontier engineer", "connecting everyday ideas", "to reality."], 28, 144, 27, WHITE, BOLD, 1.3)
    else:
        words = text("HIGHSOUL", 46, 142, 66, WHITE, DISPLAY) + lines(["I’m a frontier engineer", "connecting everyday ideas", "to reality."], 48, 202, 32, WHITE, BOLD, 1.28)
    body = (stars + f'<circle class="halo" cx="{cx}" cy="{cy}" r="{R+26}" fill="#8fb8ff" opacity=".14"/>'
            + clouds(w, h, "#172e55", 11, 78, "db") + clouds(w, h, BLUE, 5, 40, "da")
            + thread(d, 0, extra=' class="draw" pathLength="1000"')
            + tie + f'<circle cx="{cx}" cy="{cy}" r="{R*.82:.0f}" fill="#e9b949"/><g class="spin" fill="none" stroke="{THREAD}" stroke-width="5">{yarn}</g>'
            + memo + cup + words)
    css = f""".tw{{animation:tw 4s ease-in-out infinite alternate}}@keyframes tw{{from{{opacity:.15}}to{{opacity:.85}}}}
.spin{{transform-origin:{cx}px {cy}px;animation:spin 46s linear infinite}}@keyframes spin{{to{{transform:rotate(360deg)}}}}
.draw{{stroke-dasharray:1000;animation:draw 2.6s ease-in-out backwards}}@keyframes draw{{from{{stroke-dashoffset:1000}}to{{stroke-dashoffset:0}}}}
.steam{{animation:steam 3.6s ease-in-out infinite alternate}}@keyframes steam{{from{{opacity:.15;transform:translateY(4px)}}to{{opacity:.7;transform:translateY(-3px)}}}}"""
    svg("hero" + m, w, h, "HIGHSOUL. I’m a frontier engineer connecting everyday ideas to reality.", NIGHT, body, css, "top")


def note_uri(px=480):
    im = Image.open(ROOT / "scripts/src/function-fever-note.webp").convert("RGB").resize((px, px), Image.LANCZOS)
    b = io.BytesIO(); im.save(b, "WEBP", quality=86); return base64.b64encode(b.getvalue()).decode()


def fever(m):
    w, h = (400, 590) if m else (840, 410)
    cx, cy, R = (200, 158, 108) if m else (652, 152, 112)
    x0, x1, base = (366, 60, 470) if m else (770, 100, 318)
    enter, leave = (300, 14) if m else (640, 200)

    def wave(phase, amp, freq, mix):
        pts = []
        for k in range(121):
            u = k / 120; x = x0 + (x1 - x0) * u
            y = base + amp * math.sin(math.pi * u) ** 1.2 * (math.sin(freq * math.tau * u + phase) + mix * math.sin(2 * freq * math.tau * u + 2 * phase))
            pts.append(f"{x:.1f} {y:.1f}")
        return pts

    def full(phase):  # the thread itself: in at the top, behind the moon, through the wave, out below
        p = wave(phase, 21, 4, .35)
        out = 18 if m else 36
        tail = f"C{x1-30} {base} 14 {base+4} 14 {base+50}V{h}" if m else f"C{x1-50} {base} {x1-40} {base+50} {x1+20} {base+54}C{leave} {base+60} {leave} {h-24} {leave} {h}"
        return f"M{enter} 0C{enter} 60 {x0+out} 110 {x0+out} {base-60}C{x0+out} {base-16} {x0+out-8} {base} {x0} {base}L" + "L".join(p) + tail

    def morph(fn, attrs):
        ds = [fn(math.tau * k / 10) for k in range(11)]
        return (f'<path class="live" d="{ds[0]}" {attrs}><animate attributeName="d" dur="5s" repeatCount="indefinite" values="{";".join(ds)}"/></path>'
                f'<path class="still" d="{ds[0]}" {attrs}/>')
    st = 'fill="none" stroke-linecap="round" stroke-linejoin="round"'
    side = morph(lambda p: "M" + "L".join(wave(p + 1.1, 27, 3, .2)), f'{st} stroke="#ff9d3c" stroke-width="3" opacity=".75"') \
         + morph(lambda p: "M" + "L".join(wave(p + 2.6, 23, 5, .3)), f'{st} stroke="#58d7ea" stroke-width="3" opacity=".75"')
    moon = (f'<circle class="halo" cx="{cx}" cy="{cy}" r="{R+18}" fill="#8fb8ff" opacity=".2"/><circle cx="{cx}" cy="{cy}" r="{R}" fill="#040608"/>'
            f'<clipPath id="m"><circle cx="{cx}" cy="{cy}" r="{R}"/></clipPath><image clip-path="url(#m)" x="{cx-R*1.02:.0f}" y="{cy-R*1.02:.0f}" width="{R*2.04:.0f}" height="{R*2.04:.0f}" href="data:image/webp;base64,{note_uri()}"/>')
    if m:
        words = text("FUNCTION FEVER", 28, 322, 29, WHITE, DISPLAY) + text("Where mathematics becomes music.", 28, 354, 18.5, WHITE, BOLD) + lines(["Electronic music synthesized from", "functions, composed by an AI agent."], 28, 384, 17.5, SOFT) 
        btn = pill("Listen on the website", 28, 514, THREAD, INK)
    else:
        words = text("FUNCTION FEVER", 47, 86, 38, WHITE, DISPLAY) + text("Where mathematics becomes music.", 48, 126, 24, WHITE, BOLD) + lines(["Electronic music synthesized from mathematical", "functions, composed by an AI agent."], 48, 160, 18, SOFT)
        btn = pill("Listen on the website", 48, 210, THREAD, INK)
    body = clouds(w, h, "#2c5189", 21, 46 if m else 62, "db") + clouds(w, h, DAWN, 8, 22 if m else 30, "da") + side + morph(full, f'{st} stroke="{THREAD}" stroke-width="5"') + moon + words + btn
    svg("function-fever" + m, w, h, "FUNCTION FEVER. Where mathematics becomes music. Electronic music synthesized from mathematical functions, composed by an AI agent.", BLUE, body)


def music(m):
    w, h = (400, 640) if m else (840, 430)
    bx, by, bw = (28, 268, 320) if m else (48, 44, 350)
    enter, leave = (14, 300) if m else (200, 640)
    ask = ["Need hard-hitting music for a", "30 second gaming montage,", "130 BPM or faster."]
    ay, aw = by + 130, bw + (24 if m else 34)
    ax = bx
    if m: d = f"M{enter} 0V230C{enter} 262 40 270 60 290L120 400L200 520C220 590 {leave} 590 {leave} {h}"
    else: d = f"M{enter} 0V300C{enter} 420 {leave} 330 {leave} {h}"
    r = random.Random(12); n = 34 if m else 38
    step = (aw - 48) / n
    bars = ""
    for k in range(n):
        inside = 9 <= k <= n - 9
        hgt = r.uniform(26, 44) if inside else r.uniform(8, 20)
        bars += f'<rect x="{ax+24+k*step:.1f}" y="{ay+92-hgt/2:.1f}" width="{step*.56:.1f}" height="{hgt:.1f}" rx="{step*.28:.1f}" fill="{"#3e6aa8" if inside else "#c3d0e4"}"' + (f' class="bar" style="animation-delay:{(k-9)*.13:.2f}s"/>' if inside else "/>")
    sel0, sel1 = ax + 24 + 9 * step - 5, ax + 24 + (n - 8) * step + 1
    sel = f'<rect x="{sel0:.0f}" y="{ay+64}" width="{sel1-sel0:.0f}" height="56" rx="14" fill="{THREAD}" opacity=".38"/>'
    bubbles = (f'<g class="bob"><path d="M{bx+24} {by}h{bw-48}q24 0 24 24v62q0 24-24 24h-{bw-48-10}q-34 10-44 6 10-8 10-20v-72q0-24 24-24z" fill="#dbe8fa"/>{lines(ask, bx+24, by+33, 18, INK, BODY, 1.4)}</g>'
               f'<g class="bob2"><path d="M{ax+26} {ay}h{aw-52}q26 0 26 26v112q0 26-26 26H{ax+26}q-26 0-26-26v-112q0-26 26-26z" fill="#fff"/>'
               + text("NORMAL VECTOR", ax + 24, ay + 35, 19, INK, DISPLAY) + sel + bars
               + text("Drift phonk, 131 BPM. Cut to 16 bars, 29.3 s.", ax + 24, ay + 145, 14.5 if m else 16, "#4a5b7e") + "</g>")
    if m:
        words = lines(["Function Fever", "Music for AI"], 28, 62, 30, WHITE, DISPLAY, 1.22) + lines(["Free music your AI assistant", "can find, cut and credit."], 28, 138, 21, WHITE, BOLD, 1.3)
        btn = text("Claude Code plugin and MCP server.", 28, 200, 18, "#e3ecf9") ; cta = pill("Get the plugin", 28, 216, WHITE, INK)
    else:
        words = lines(["Function Fever", "Music for AI"], 467, 86, 33, WHITE, DISPLAY, 1.2) + lines(["Free music your AI assistant", "can find, cut and credit."], 468, 166, 23, WHITE, BOLD, 1.3)
        btn = text("Claude Code plugin and MCP server.", 468, 232, 18, "#e3ecf9"); cta = pill("Get the plugin", 468, 256, WHITE, INK)
    grad = f'<linearGradient id="g" gradientUnits="userSpaceOnUse" x1="0" x2="0" y1="{h-120}" y2="{h-30}"><stop stop-color="{THREAD}"/><stop offset="1" stop-color="{CORAL}"/></linearGradient>'
    body = grad + clouds(w, h, "#9db8de", 31, 92 if not m else 66, "db") + clouds(w, h, "#f9b9ab", 14, 62 if not m else 44, "da") + clouds(w, h, PEACH, 9, 30 if not m else 20, "db") + thread(d, 2, "url(#g)") + bubbles + words + btn + cta
    css = ".bar{transform-box:fill-box;transform-origin:center;animation:bar 4s ease-in-out infinite}@keyframes bar{0%,18%,100%{transform:scaleY(1)}6%{transform:scaleY(1.28);fill:#e2603c}}"
    svg("function-fever-music" + m, w, h, "Function Fever Music for AI. Free music your AI assistant can find, cut and credit. Claude Code plugin and MCP server.", DAWN, body, css)


TOODDAE_MARK = '<path d="M86 105H291C364 105 422 157 422 231C422 275 404 309 354 345L326 317C357 295 372 266 372 231C372 181 340 146 291 146H86C58 146 58 105 86 105Z"/><path d="M168 164H221V322H301L354 371L426 302L446 323L354 411L301 360H168Z"/>'


def tooddae(m):
    w, h = (400, 640) if m else (840, 430)
    cx, cy, R = (200, 130, 78) if m else (662, 126, 84)
    enter = 300 if m else 640
    k = R * 1.28 / 512
    sun = (f'<circle class="halo" cx="{cx}" cy="{cy}" r="{R+22}" fill="#ffb37f" opacity=".5"/><circle cx="{cx}" cy="{cy}" r="{R}" fill="#ff9c61"/>'
           f'<g fill="{INK}" transform="translate({cx-R*.64:.1f} {cy-R*.64:.1f}) scale({k:.4f})">{TOODDAE_MARK}</g>')
    tasks = [("8:00", "Water plants"), ("13:00", "Sketch it out"), ("19:00", "Write it down")]
    items = ""
    if m:
        lx = 48
        d = f"M{enter} 0C{enter} 60 384 110 384 220V356C384 398 366 398 340 398H92C62 398 {lx} 408 {lx} 440V560C{lx} 606 200 590 200 {h}"
        for i, (t, s) in enumerate(tasks):
            y = 448 + i * 56
            items += task(lx + 28, y - 22, 300, t, s, i, (lx, y))
        words = text("TOODDAE", 28, 270, 36, INK, DISPLAY) + text("A little more room in your day.", 28, 304, 21, INK, BOLD) + lines(["Tasks, time and notes,", "in a folder you own."], 28, 332, 18, "#4b4a63")
    else:
        ly = 292
        d = f"M{enter} 0C{enter} 80 800 120 800 220C800 270 790 {ly} 740 {ly}H96C40 {ly} 30 {ly+84} 96 {ly+92}C200 {ly+104} 420 {ly+70} 420 {h}"
        for i, (t, s) in enumerate(tasks):
            x = 74 + i * 240
            items += task(x, ly + 22, 226, t, s, i, (x + 30, ly))
        words = text("TOODDAE", 47, 84, 42, INK, DISPLAY) + text("A little more room in your day.", 48, 124, 24, INK, BOLD) + text("Tasks, time and notes, in a folder you own.", 48, 156, 18, "#4b4a63")
        cta = pill("See it on GitHub", 48, 184, INK, WHITE)
    if m: cta = pill("GitHub", 252, 322, INK, WHITE, 16)
    body = clouds(w, h, "#fff1e6", 41, 44, "da") + clouds(w, h, MORNING, 17, 20, "db") + thread(d, 3, CORAL) + sun + items + words + cta
    css = """.tick{stroke-dasharray:30;animation:tick 9s ease-out infinite backwards}@keyframes tick{0%,4%{stroke-dashoffset:30}9%,88%{stroke-dashoffset:0}96%,100%{stroke-dashoffset:30}}
.dot{animation:dot 9s ease-out infinite backwards}@keyframes dot{0%,3%{fill:#fff}7%,90%{fill:#e2603c}97%,100%{fill:#fff}}"""
    svg("tooddae" + m, w, h, "TOODDAE. A little more room in your day. Tasks, time and notes, in a folder you own.", PEACH, body, css)


def task(x, y, w, hour, label, i, knot):
    kx, ky = knot; delay = f'style="animation-delay:{i*1.5+.4}s"'
    return (f'<circle cx="{kx}" cy="{ky}" r="8" fill="{PEACH}" stroke="{CORAL}" stroke-width="4"/>'
            f'<rect x="{x}" y="{y}" width="{w}" height="46" rx="23" fill="#fff"/>'
            f'<circle class="dot" {delay} cx="{x+25}" cy="{y+23}" r="11" fill="{CORAL}" stroke="{CORAL}" stroke-width="2.5"/><path class="tick" {delay} d="M{x+19.5} {y+23.5}l4 4 7.500-8.500" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>'
            + text(label, x + 46, y + 29, 16.5, INK, BOLD) + text(hour, x + w - 18, y + 29, 14, "#6b6478", BODY, "end"))


DYNYAMIC_LOGO = re.search(r"<svg[^>]*>(.*)</svg>", (ROOT / "scripts/src/dynyamic-logo.svg").read_text(), re.S)[1]
DYNYAMIC_HEAD = re.search(r'translate\(-100 -84\)">(.*?)</g><g transform="translate\(232', DYNYAMIC_LOGO, re.S)[1]
TURNS = {"cat": 0, "dog": 0, "bear": 10, "rabbit": 26, "duck": 37}  # when each friend starts, in drawings; five a second


def friends(who, x, y, k, pose=None):
    """A flip book of the app's own drawings, standing at x on the line y. With `pose`, that one drawing."""
    book = json.loads((ROOT / "scripts/src/dynyamic.json").read_text())[who]
    act, rest, start = book["act"], book.get("rest", []), TURNS[who]
    left, foot, size = (41, 180.2, .731) if who == "cat" else (150, 201.4, 1)  # where the app put it on its own canvas
    k /= size
    if pose is not None: pages = act[pose]
    else:
        loop = 50 if rest else len(act)
        pages = "".join(f'<g class="p{loop}" style="animation-delay:{(start + i - loop)/5:.3f}s">{p}</g>' for i, p in enumerate(act))
        if rest: pages += (f'<g style="animation:rest-{who} 10s {(start - loop)/5:.3f}s step-end infinite">'
                           + "".join(f'<g class="p3" style="animation-delay:{(i - 3)/5:.3f}s">{p}</g>' for i, p in enumerate(rest))
                           + f"</g><style>@keyframes rest-{who}{{0%{{opacity:0}}{len(act)/loop*100:.2f}%,100%{{opacity:1}}}}</style>")
    return (f'<g transform="translate({x - left*k:.1f} {y - foot*k:.1f}) scale({k/2:.4f})" fill="none" stroke="#43322f" stroke-width="10" stroke-linecap="round" stroke-linejoin="round">{pages}</g>')


def dynyamic(m):
    w, h = (400, 716) if m else (840, 484)
    sx, sy, sw, sh = (28, 300, 344, 194) if m else (52, 42, 380, 202)  # the screen
    cw, ch = 312, sh - 40; cx, cy = sx + (sw - cw) / 2, sy + 8  # the card that drops out of the notch
    ground = 636 if m else 404
    if m: d = f"M200 0C200 46 14 26 14 120V{ground-46}C14 {ground-12} 30 {ground} 60 {ground}H344C394 {ground} 394 {ground+50} 344 {ground+52}C280 {ground+56} 200 {ground+36} 200 {h}"
    else: d = f"M420 0C420 90 120 60 70 200C36 270 20 {ground} 96 {ground}H748C816 {ground} 816 {ground+56} 748 {ground+58}C620 {ground+62} 420 {ground+34} 420 {h}"
    screen = (f'<rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" rx="22" fill="{NIGHT}"/><rect x="{sx+8}" y="{sy+8}" width="{sw-16}" height="{sh-16}" rx="15" fill="#ffe9b8"/><rect x="{sx-8}" y="{sy+sh-5}" width="{sw+16}" height="12" rx="6" fill="#33538a"/>'
              f'<linearGradient id="k" x2="0" y2="1"><stop offset=".12"/><stop offset="1" stop-color="#2c5fa6"/></linearGradient>'
              f'<radialGradient id="l"><stop stop-color="#a9dcf5"/><stop offset="1" stop-color="#a9dcf5" stop-opacity="0"/></radialGradient>'
              f'<clipPath id="card"><path d="M{cx-9} {cy}H{cx+cw+9}q-9 0-9 9v{ch-31}q0 22-22 22H{cx+22}q-22 0-22-22v-{ch-31}q0-9-9-9z"/></clipPath>')
    fx, fy, k = cx + cw - 112, cy + ch - 28, .52
    card = lambda pose: (f'<g clip-path="url(#card)"><rect x="{cx-9}" y="{cy}" width="{cw+18}" height="{ch}" fill="url(#k)"/><ellipse cx="{fx+6}" cy="{fy-8}" rx="130" ry="74" fill="url(#l)" opacity=".85"/>'
                         + friends("cat", fx, fy, k, pose) + "</g>" + text("5 min left", cx + 20, cy + 62, 27, WHITE, BOLD) + lines(["17:00 Dentist.", "Time to get ready"], cx + 21, cy + 88, 15, "#dbe8fa", BODY, 1.3))
    row = [("rabbit", 74, 9), ("bear", 158, 10), ("duck", 246, 6), ("dog", 334, 7)] if m else [("rabbit", 150, 9), ("bear", 318, 10), ("duck", 498, 6), ("dog", 674, 7)]
    crew = lambda still: "".join(friends(who, x, ground - 2, .46 if m else .62, pose if still else None) for who, x, pose in row)
    say = ["A cat and friends drop in", "from the top of your screen", "to look after your alarms!"]
    lx, ly, lk = (26, 76, .27) if m else (478, 40, .285)
    words = (f'<g transform="translate({lx} {ly}) scale({lk})">{DYNYAMIC_LOGO}</g>' + lines(say, *((28, 168, 22) if m else (480, 138, 22)), INK, BOLD, 1.3)
             + pill("See it on GitHub", *((28, 242) if m else (480, 214)), INK, WHITE))
    sky = clouds(w, h, "#f3faff", 27, 44, "da") + clouds(w, h, DAY, 3, 20, "db") + thread(d, 4, CORAL) + screen
    body = sky + card(None) + words + crew(False)
    css = "".join(f".p{n}{{visibility:hidden;animation:p{n} {n/5:g}s step-end infinite}}@keyframes p{n}{{0%{{visibility:visible}}{100/n+.0001:.4f}%,100%{{visibility:hidden}}}}"
                  for n in sorted({int(n) for n in re.findall(r'class="p(\d+)"', body)}))
    svg("dynyamic" + m, w, h, "Dynyamic. A cat and friends drop in from the top of your screen to look after your alarms!", MORNING,
        body, css, still=sky + card(13) + words + crew(True))


LENS = [(9.2, 54.8, 3.2, "#7B4FD0"), (9.2, 34.3, 4.7, "#2F6FEB"), (9.2, 12.8, 6.3, "#12A38C"), (29.7, 54.8, 4.7, "#2F6FEB"), (29.7, 34.3, 6.3, "#12A38C"),
        (29.7, 12.8, 8, "#F2A71B"), (51.2, 54.8, 6.3, "#12A38C"), (51.2, 34.3, 8, "#F2A71B"), (51.2, 12.8, 10, "#F0592F")]
LENS_LOGO = "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>' for x, y, r, c in LENS) + '<path d="M44.86 11.91A6.4 6.4 0 0 1 49.54 6.62" fill="none" stroke="#fff" stroke-width="2.1" stroke-linecap="round"/>'


def tenshoku(m):
    """The report's own chart: jobs that fit better sit further right, and the thread ends up at the best one."""
    w, h = (400, 660) if m else (840, 430)
    x, y, cw, ch = (28, 320, 344, 236) if m else (446, 44, 346, 268)  # the report card
    px, py, pw, ph = x + 40, y + 20, cw - 60, ch - 58  # the plot inside it
    at = lambda u, v: (px + pw * u, py + ph * (1 - v))
    bx, by = at(.8, .7)
    jobs = [(.08, .72, 7, 0), (.2, .3, 6, 1), (.3, .86, 8, 0), (.37, .55, 7, 2), (.46, .16, 6, 1), (.52, .36, 8, 2), (.65, .62, 10, 5), (.7, .2, 7, 1), (.62, .89, 9, 5), (.93, .6, 10, 5), (.9, .32, 8, 2)]
    dots = "".join(f'<circle class="job" style="animation-delay:{u * 1.6:.2f}s" cx="{at(u, v)[0]:.1f}" cy="{at(u, v)[1]:.1f}" r="{r}" fill="{LENS[c][3]}"/>' for u, v, r, c in jobs)
    zx, zy = at(.56, 1)
    grid = "".join(f"M{px} {py + ph * i / 3:.1f}h{pw}" for i in range(4)) + "".join(f"M{px + pw * i / 4:.1f} {py}v{ph}" for i in range(5))
    card = (f'<rect x="{x}" y="{y}" width="{cw}" height="{ch}" rx="28" fill="#fff"/><rect x="{zx:.1f}" y="{zy}" width="{pw * .44:.1f}" height="{ph * .5:.1f}" rx="10" fill="#d9f2e4"/>'
            f'<path d="{grid}" stroke="#dfe8f3" stroke-width="1.5"/>' + text("Condition fit", px + pw / 2, y + ch - 14, 14, "#5a6a86", BODY, "middle")
            + f'<g transform="translate({x + 26} {py + ph / 2:.1f}) rotate(-90)">{text("Chance of passing", 0, 0, 14, "#5a6a86", BODY, "middle")}</g>')
    best = (f'<circle class="halo" cx="{bx:.1f}" cy="{by:.1f}" r="27" fill="#F0592F" opacity=".25"/><circle cx="{bx:.1f}" cy="{by:.1f}" r="18" fill="#F0592F" stroke="#fff" stroke-width="3"/>'
            f'<path d="M{bx - 11:.1f} {by - 1:.1f}a11 11 0 0 1 8-9" fill="none" stroke="#fff" stroke-width="3.4" stroke-linecap="round"/>')
    say = ["Job openings in Japan,", "read against your own", "priorities."]
    more = ["An AI agent plugin that scores each", "opening and sums them up in one report."]
    if m:
        d = f"M200 0C200 40 386 20 386 90V{by - 40:.1f}C386 {by:.1f} 366 {by:.1f} {bx:.1f} {by:.1f}M200 {h}C200 600 200 600 200 {y + ch}"
        words = (f'<g transform="translate(28 44) scale(.72)">{LENS_LOGO}</g>' + text("tenshoku-lens", 27, 130, 31, INK, DISPLAY) + lines(say[:1] + ["read against your own priorities."], 28, 164, 20, INK, BOLD, 1.3)
                 + lines(more, 28, 218, 17, "#43536f", BODY, 1.35) + pill("See it on GitHub", 28, 258, INK, WHITE))
    else:
        d = f"M420 0C420 20 440 22 480 22H776C818 22 818 50 818 80C818 {by:.1f} 800 {by:.1f} {bx:.1f} {by:.1f}M420 {h}C420 370 540 380 540 {y + ch}"
        words = (f'<g transform="translate(48 44) scale(.8)">{LENS_LOGO}</g>' + text("tenshoku-lens", 47, 138, 34, INK, DISPLAY) + lines(say, 48, 178, 24, INK, BOLD, 1.3)
                 + lines(more, 48, 272, 17, "#43536f", BODY, 1.35) + pill("See it on GitHub", 48, 318, INK, WHITE))
    body = clouds(w, h, "#f3faff", 12, 50, "da") + clouds(w, h, DAY, 8, 20, "db") + card + dots + thread(d, 7, CORAL) + best + text("Apply first", zx + pw * .44 - 8, zy + 17, 13, "#0c7a68", BOLD, "end") + words
    css = ".job{transform-box:fill-box;transform-origin:center;animation:job 9s ease-in-out infinite}@keyframes job{0%,12%,100%{transform:none}6%{transform:scale(1.35)}}"
    svg("tenshoku-lens" + m, w, h, "tenshoku-lens. Job openings in Japan, read against your own priorities. An AI agent plugin that scores each opening and sums them up in one report.", DAY, body, css)


def garden(m):
    stats = json.loads((ROOT / "data/stats.json").read_text())
    per_day = Counter(json.loads((ROOT / "data/releases.json").read_text()).values())
    today, first = date.fromisoformat(stats["day"]), date.fromisoformat(min(per_day))
    cols = 12 if m else 16
    monday = lambda d: d - timedelta(days=d.weekday())
    start = max(monday(first), monday(today) - timedelta(weeks=cols - 1))  # fills left to right, then scrolls

    w, h = (400, 720) if m else (840, 470)
    c = 27; gw, gh = cols * c, 7 * c
    px, py = ((w - gw - 20) / 2, 176) if m else (340, 72)
    pw, ph = gw + (20 if m else 28), gh + 62
    gx, gy = px + (pw - gw) / 2 + c / 2, py + 44 + c / 2
    cells, months, seen = "", "", None
    for k in range(cols * 7):
        d = start + timedelta(days=k); x, y = gx + k // 7 * c, gy + k % 7 * c
        if k % 7 == 0 and d.month != seen:
            seen = d.month
            if (d + timedelta(weeks=1)).month == seen: months += text(d.strftime("%b"), x - 9, py + 30, 14, "#5a6a86")
        n = per_day.get(d.isoformat(), 0)
        if not n: cells += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="#cfdceb"/>'; continue
        size = {1: .55, 2: .72}.get(n, .9)
        cells += (f'<g transform="translate({x:.1f} {y:.1f}) scale({size})"><g class="bloom" style="animation-delay:{k // 7 * .16 + k % 7 * .05:.2f}s">'
                  f'<use href="#{"f3" if n > 2 else "f2" if n == 2 else "f1"}"/></g></g>')
    petals = "".join(f'<circle cx="{7 * math.sin(a * math.tau / 5):.1f}" cy="{-7 * math.cos(a * math.tau / 5):.1f}" r="5.6"/>' for a in range(5))
    flowers = "<defs>" + "".join(f'<g id="{i}"><g fill="{p}">{petals}</g><circle r="4.2" fill="{e}"/></g>' for i, p, e in [("f1", "#f7b267", "#fff3d6"), ("f2", "#f4845f", "#fff3d6"), ("f3", CORAL, THREAD)]) + "</defs>"

    rows = [(f'{stats["tracks"]:,}', "tracks released"), (f'{stats["seconds"] / 3600:.1f}', "hours of music"),
            (f"{len(per_day):,}", "days with new music"), (f'{stats["visits"]:,}', "profile visits")]
    sx, sy, sw = (28, 452, 344) if m else (48, 190, 262)
    chips = "".join(f'<rect x="{sx}" y="{sy + i * 52}" width="{sw}" height="44" rx="22" fill="#fff"/>' + text(n, sx + 20, sy + i * 52 + 29, 19, CORAL, DISPLAY)
                    + text(t, sx + sw - 20, sy + i * 52 + 28, 16, INK, BOLD, "end") for i, (n, t) in enumerate(rows))
    if m: words = lines(["Then it grows"], 28, 84, 32, INK, DISPLAY) + lines(["Each flower is a day new music", "came out. Bigger means more."], 28, 112, 18, "#43536f")
    else: words = lines(["Then it", "grows"], 47, 80, 34, INK, DISPLAY, 1.12) + lines(["Each flower is a day new music", "came out. Bigger means more."], 48, 148, 16.5, "#43536f", BODY, 1.3)
    d = f"M200 0C200 34 384 10 384 90V620C384 690 200 660 200 {h}" if m else f"M420 0C420 60 560 50 560 120V350C560 420 420 400 420 {h}"
    body = (flowers + clouds(w, h, "#d6ecc9", 23, 66, "db") + clouds(w, h, MEADOW, 6, 34, "da") + thread(d, 5, CORAL)
            + f'<rect x="{px:.0f}" y="{py}" width="{pw:.0f}" height="{ph}" rx="30" fill="#fff"/>' + months + cells + chips + words)
    css = ".bloom{transform-box:fill-box;transform-origin:center;animation:bloom 9s ease-in-out infinite}@keyframes bloom{0%,11%,100%{transform:none}5%{transform:scale(1.22) rotate(24deg)}}"
    label = "Then it grows. " + ", ".join(f"{n} {t}" for n, t in rows) + "."
    svg("garden" + m, w, h, label, DAY, body, css)


def home(m):
    w, h = (400, 150) if m else (840, 150)
    c = 200 if m else 420
    label, size = "highsoulstudio.com", 19
    tw = BOLD.width(label, size); pw = tw + 92; x = c - pw / 2; y = 62
    d = f"M{c} 0C{c} 26 {c-34} 26 {c-34} 12C{c-34} -2 {c} 8 {c} {y+6}"
    mark = '<path d="M8 8H28V38L44 44.4V64.4L28 58V74L8 88Z"/><path d="M88 8V88H68V74L52 67.6V47.6L68 54V22Z"/>'
    body = (thread(d, 6, CORAL) + f'<rect x="{x:.1f}" y="{y}" width="{pw:.1f}" height="56" rx="28" fill="{NIGHT}"/>'
            f'<g fill="#fff" transform="translate({x+26:.1f} {y+16}) scale(.25 .24)">{mark}</g>' + text(label, x + 64, y + 35, size, WHITE, BOLD))
    svg("home" + m, w, h, "Visit highsoulstudio.com", MEADOW, body, "", "bottom")


def links(m):
    """Link buttons under the picture, coloured from night to morning like the picture itself."""
    w, h, big, small = (136, 46, 12.5, 11) if m else (216, 52, 15, 12.5)  # three in a row on GitHub's wide column
    pw = w - (2 if m else 4)  # the drawing is a little larger than the button, so wrapped buttons keep a gap; 136 fits two on a 360 px phone
    c, R = h / 2, h / 2 - (7 if m else 8)
    note = f'<circle cx="{c}" cy="{c}" r="{R}" fill="#040608"/><clipPath id="m"><circle cx="{c}" cy="{c}" r="{R}"/></clipPath><image clip-path="url(#m)" x="{c-R}" y="{c-R}" width="{2*R}" height="{2*R}" href="data:image/webp;base64,{note_uri(96)}"/>'
    play = f'<circle cx="{c}" cy="{c}" r="{R}" fill="{THREAD}"/><path d="M{c-4} {c-6.5}L{c+7} {c}L{c-4} {c+6.5}Z" fill="{INK}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>'
    bars = f'<circle cx="{c}" cy="{c}" r="{R}" fill="#fff"/>' + "".join(
        f'<rect class="bar" style="animation-delay:{i*.18:.2f}s" x="{c-11+i*5}" y="{c-b/2}" width="3" height="{b}" rx="1.5" fill="{CORAL if i == 2 else DAWN}"/>' for i, b in enumerate((8, 15, 21, 13, 7)))
    k = R * 1.28 / 512
    sun = f'<circle cx="{c}" cy="{c}" r="{R}" fill="#ff9c61"/><g fill="{INK}" transform="translate({c-R*.64:.1f} {c-R*.64:.1f}) scale({k:.4f})">{TOODDAE_MARK}</g>'
    cat = f'<circle cx="{c}" cy="{c}" r="{R}"/><g transform="translate({c} {c}) scale({R*1.56/136:.4f}) translate(-100 -78)">{DYNYAMIC_HEAD}</g>'
    lens = f'<circle cx="{c}" cy="{c}" r="{R}" fill="#fff"/><g transform="translate({c - R*.66:.1f} {c - R*.66:.1f}) scale({R*1.32/64:.4f})">{LENS_LOGO}</g>'
    for name, label, sub, bg, fg, soft, ring, icon in (
        ("website", "Function Fever", "Official website", "#1a3159", WHITE, SOFT, "#8fb8ff", note),
        ("youtube", "YouTube", "@function_fever", "#2c5189", WHITE, "#dbe8fa", THREAD, play),
        ("music", "Music for AI", "Plugin and setup", "#b9d0ee", INK, "#34456b", WHITE, bars),
        ("tooddae", "TOODDAE", "Source and setup", PEACH, INK, "#4b4a63", "#ffb37f", sun),
        ("dynyamic", "Dynyamic", "Source and setup", MEADOW, INK, "#35523a", WHITE, cat),
        ("tenshoku-lens", "tenshoku-lens", "Source and setup", "#ffe9b8", INK, "#5b4d33", WHITE, lens)):
        body = (f'<rect x="{(w-pw)/2}" width="{pw}" height="{h}" rx="{c}" fill="{bg}"/><circle class="halo" cx="{c}" cy="{c}" r="{R+3}" fill="{ring}" opacity=".35"/>{icon}'
                + text(label, h - (4 if m else 1), c - 2, big, fg, BOLD) + text(sub, h - (4 if m else 1), c + small + 2, small, soft))
        css = ".bar{transform-box:fill-box;transform-origin:center;animation:bar 1.6s ease-in-out infinite alternate}@keyframes bar{from{transform:scaleY(.55)}to{transform:scaleY(1.1)}}"
        svg(f"link-{name}{m}", w, h + 8, f"{label}. {sub}", "none", body, css if name == "music" else "")


(ROOT / "assets").mkdir(exist_ok=True)
for m in ("", "-m"):
    for f in ([garden] if "garden" in sys.argv else [hero, fever, music, tooddae, dynyamic, tenshoku, garden, home, links]): f(m)
