"""Generates the Edge City-inspired pointillism assets for the profile README.

Requires: fonttools, plus the Inter and Fira Code font files (paths below).
Output is deterministic: rerunning produces identical SVGs.
"""
import math, os, random
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = {
    'light': '/usr/share/fonts/opentype/inter/InterDisplay-Light.otf',
    'regular': '/usr/share/fonts/opentype/inter/Inter-Regular.otf',
    'medium': '/usr/share/fonts/opentype/inter/Inter-Medium.otf',
    'mono': '/usr/share/fonts/truetype/firacode/FiraCode-Regular.ttf',
}
INK = '#141b34'
PAPER = '#f3f3f3'
_fonts = {}


def font(name):
    if name not in _fonts:
        f = TTFont(FONTS[name])
        _fonts[name] = (f, f.getGlyphSet(), f.getBestCmap(), f['hmtx'], f['head'].unitsPerEm)
    return _fonts[name]


def measure(txt, name, size, tracking=0):
    f, gs, cmap, hmtx, upm = font(name)
    s = size / upm
    return sum(hmtx[cmap.get(ord(ch), '.notdef')][0] * s + tracking for ch in txt) - tracking


def text(txt, name, size, x, y, fill=INK, anchor='start', tracking=0, opacity=None):
    f, gs, cmap, hmtx, upm = font(name)
    s = size / upm
    w = measure(txt, name, size, tracking)
    x0 = x - (w if anchor == 'end' else w / 2 if anchor == 'middle' else 0)
    pen = SVGPathPen(gs, ntos=lambda v: ('%.1f' % v).rstrip('0').rstrip('.'))
    cur = x0
    for ch in txt:
        g = cmap.get(ord(ch), '.notdef')
        gs[g].draw(TransformPen(pen, (s, 0, 0, -s, cur, y)))
        cur += hmtx[g][0] * s + tracking
    op = f' fill-opacity="{opacity}"' if opacity is not None else ''
    return f'<path d="{pen.getCommands()}" fill="{fill}"{op}/>'


def wrap(txt, name, size, width):
    lines, line = [], ''
    for word in txt.split():
        trial = (line + ' ' + word).strip()
        if measure(trial, name, size) > width and line:
            lines.append(line)
            line = word
        else:
            line = trial
    return lines + [line]


def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def jit(c, rng, j):
    return tuple(max(0, min(255, v + rng.randint(-j, j))) for v in c)


def hx(c):
    return '#%02x%02x%02x' % c


def dot(x, y, r, c, o=None):
    return ('dot', round(x), round(y), round(r), tuple(min(255, round(v / 20) * 20) for v in c), o)


def flush(items):
    """Draws runs of dots as zero-length round-capped strokes, one path per colour and size."""
    out, run = [], {}

    def emit():
        for (c, r, o), pts in run.items():
            op = '' if o is None else f' stroke-opacity="{o:.2f}"'
            d = ''.join(f'M{x} {y}h0' for x, y in pts)
            out.append(f'<path d="{d}" stroke="{hx(c)}" stroke-width="{r * 2:g}" stroke-linecap="round"{op}/>')
        run.clear()

    for it in items:
        if isinstance(it, tuple):
            _, x, y, r, c, o = it
            run.setdefault((c, r, None if o is None else round(o, 1)), []).append((x, y))
        else:
            emit()
            out.append(it)
    emit()
    return out


def paper_grid(w, h, step=26, rx=0):
    return (f'<pattern id="grid" width="{step}" height="{step}" patternUnits="userSpaceOnUse">'
            f'<path d="M{step/2-2} {step/2}h4M{step/2} {step/2-2}v4" stroke="#c9ccd4" stroke-width="1"/></pattern>'
            f'<rect width="{w}" height="{h}" rx="{rx}" fill="{PAPER}"/><rect width="{w}" height="{h}" rx="{rx}" fill="url(#grid)"/>')


def cloud(rng, blobs, density, shade=(138, 160, 200), light=(252, 252, 255)):
    """Pointillist cumulus: dots sampled inside a union of circles, lit from the top left."""
    out = []
    xs = [b[0] - b[2] for b in blobs] + [b[0] + b[2] for b in blobs]
    ys = [b[1] - b[2] for b in blobs] + [b[1] + b[2] for b in blobs]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    n = int((x1 - x0) * (y1 - y0) * density)
    for _ in range(n):
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        best = None
        for cx, cy, r in blobs:
            d = math.hypot(x - cx, y - cy) / r
            if d <= 1 and (best is None or d < best[0]):
                best = (d, cx, cy, r)
        if not best:
            continue
        d, cx, cy, r = best
        lit = 0.8 + (cy - y) / r * 0.5 + (cx - x) / r * 0.15 - d * d * 0.25
        lit -= (y - y0) / (y1 - y0) * 0.35
        c = mix(shade, light, lit)
        out.append(dot(x, y, rng.uniform(2.4, 4.0), jit(c, rng, 6), None if d < 0.9 else 0.6))
    return out


def island(rng, cx, top, w, scale=1.0, mono=None, simple=False):
    """Floating island in the spirit of Edge City's hero art, painted in dots."""
    out = []
    w *= scale
    depth = w * 0.7
    # cliff: inverted, ragged cone of terracotta strands
    for _ in range(int(w * depth * 0.05)):
        u = rng.uniform(-1, 1)
        strand = 0.55 + 0.45 * abs(math.sin(u * 9.0 + 1.3)) * (1 - abs(u))
        y = rng.uniform(0, depth * strand * (1 - abs(u) ** 2.4) ** 0.7)
        x = cx + u * w / 2 * (1 - (y / (depth * 1.1)) ** 1.5)
        t = y / depth
        c = mix((236, 170, 128), (150, 70, 60), t * 0.9 + (u + 1) * 0.12)
        out.append(dot(x, top + 10 * scale + y, rng.uniform(1.8, 3.0) * scale, jit(c, rng, 18)))
    # grassy dome
    for _ in range(int(w * w * 0.014)):
        u = rng.uniform(-1, 1)
        hgt = (1 - u * u) ** 0.5 * w * 0.16
        y = top + 12 * scale - rng.uniform(0, hgt)
        x = cx + u * w / 2
        c = mix((150, 190, 90), (62, 112, 58), rng.random() * 0.8 + (u + 1) * 0.15)
        out.append(dot(x, y, rng.uniform(1.8, 3.0) * scale, jit(c, rng, 14)))
    if simple:
        return [(o[0], o[1], o[2], o[3], mono, o[5]) for o in out] if mono else out
    # houses with terracotta roofs
    for hx0, hw, hh in [(-0.22, 0.18, 0.12), (0.05, 0.16, 0.15), (0.24, 0.12, 0.1)]:
        bx, bw, bh = cx + hx0 * w, hw * w, hh * w
        base = top - w * 0.05
        for _ in range(int(bw * bh * 0.35)):
            x, y = rng.uniform(bx, bx + bw), rng.uniform(base - bh, base)
            out.append(dot(x, y, rng.uniform(1.2, 2.0) * scale, jit((244, 226, 200), rng, 10)))
        for _ in range(int(bw * bh * 0.22)):
            v = rng.random()
            x = rng.uniform(bx - 3, bx + bw + 3)
            y = base - bh - v * bh * 0.45 * (1 - abs((x - bx - bw / 2) / (bw / 2 + 3)))
            out.append(dot(x, y, rng.uniform(1.2, 2.0) * scale, jit((206, 96, 64), rng, 16)))
    # cypress trees
    for tx in [-0.36, -0.3, -0.05, 0.34, 0.4]:
        x0 = cx + tx * w
        th = w * rng.uniform(0.28, 0.42)
        base = top - w * 0.02
        for _ in range(int(th * 1.6)):
            v = rng.random()
            x = x0 + rng.uniform(-1, 1) * w * 0.022 * math.sin(math.pi * (0.15 + 0.85 * v))
            out.append(dot(x, base - v * th, rng.uniform(1.3, 2.2) * scale, jit((48, 110, 62), rng, 14)))
    # wind turbine
    tx, ty = cx + 0.44 * w, top - w * 0.42
    out.append(f'<path d="M{tx:.0f} {ty:.0f}V{top - w*0.04:.0f}" stroke="#f4f4f6" stroke-width="{2*scale:.1f}"/>')
    out.append(f'<g transform="translate({tx:.0f} {ty:.0f})"><g class="spin">'
               + ''.join(f'<path d="M0 0L{w*0.12*math.cos(a):.1f} {w*0.12*math.sin(a):.1f}" stroke="#f4f4f6" stroke-width="{2.2*scale:.1f}" stroke-linecap="round"/>' for a in (-1.57, 0.52, 2.62))
               + '</g></g>')
    if mono:
        out = [(o[0], o[1], o[2], o[3], mono, o[5]) if isinstance(o, tuple) else o.replace('#f4f4f6', hx(mono)) for o in out]
    return out


def sun(x, y, r=5, color=INK):
    rays = ''.join(f'M{x + math.cos(a)*(r+3):.1f} {y + math.sin(a)*(r+3):.1f}L{x + math.cos(a)*(r+6):.1f} {y + math.sin(a)*(r+6):.1f}'
                   for a in [i * math.pi / 4 for i in range(8)])
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}"/><path d="{rays}" stroke="{color}" stroke-width="1.6" stroke-linecap="round"/>'


def birds(flock):
    out = []
    for x, y, scale, delay in flock:
        w, h = 22 * scale, 9 * scale
        wing = f'M{-w:.1f} 0Q{-w / 2:.1f} {-h:.1f} 0 0Q{w / 2:.1f} {-h:.1f} {w:.1f} 0'
        out.append(f'<g transform="translate({x} {y})"><g class="fly" style="animation-delay:-{delay * 9:.1f}s">'
                   f'<g class="flap" style="animation-delay:-{delay:.2f}s"><path d="{wing}" fill="none" stroke="{INK}" '
                   f'stroke-width="{2.6 * scale:.1f}" stroke-linecap="round" stroke-linejoin="round"/></g></g></g>')
    return out


def svg(w, h, body, label, style=''):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{label}">'
            f'<style>{style}</style>' + '\n'.join(flush(body)) + '</svg>\n')


ANIM = ('.bob{animation:bob 6s ease-in-out infinite}@keyframes bob{50%{transform:translateY(-10px)}}'
        '.drift{animation:drift 14s ease-in-out infinite}@keyframes drift{50%{transform:translateX(18px)}}'
        '.spin{animation:spin 4s linear infinite}@keyframes spin{to{transform:rotate(360deg)}}'
        '.fly{animation:fly 9s ease-in-out infinite}@keyframes fly{50%{transform:translate(26px,-8px)}}'
        '.flap{transform-box:fill-box;transform-origin:center;animation:flap 0.9s ease-in-out infinite}'
        '@keyframes flap{50%{transform:scaleY(-0.6)}}')


def sky(rng, x, y, w, h, rx, top=(124, 165, 222), bottom=(190, 212, 240), n=650):
    body = [f'<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{hx(top)}"/>'
            f'<stop offset="1" stop-color="{hx(bottom)}"/></linearGradient>'
            f'<clipPath id="win"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}"/></clipPath></defs>',
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="url(#sky)"/>', '<g clip-path="url(#win)">']
    for _ in range(n):
        px, py = rng.uniform(x, x + w), rng.uniform(y, y + h)
        c = mix(top, bottom, (py - y) / h)
        body.append(dot(px, py, rng.uniform(2.0, 3.6), jit(c, rng, 12), 0.7))
    return body


def banner():
    rng = random.Random(11)
    W, H, M = 1280, 600, 18
    wx, wy, ww, wh = M, M, W - 2 * M, H - 2 * M
    b = [paper_grid(W, H, rx=28)]
    b += sky(rng, wx, wy, ww, wh, 26)
    b.append('<g class="drift">')
    b += cloud(rng, [(60, 540, 90), (170, 500, 80), (260, 530, 95), (360, 505, 75), (450, 545, 90), (-20, 520, 70)], 0.024)
    b.append('</g>')
    b += cloud(rng, [(700, 560, 100), (800, 510, 95), (900, 470, 110), (1010, 500, 100), (1110, 455, 95), (1200, 490, 90), (1270, 540, 100), (960, 560, 120)], 0.024)
    b.append('<g class="bob">')
    b += island(rng, 960, 300, 300)
    b.append('</g>')
    b += cloud(rng, [(-10, 600, 120), (200, 610, 110), (420, 620, 120), (640, 615, 100), (880, 625, 130), (1120, 612, 120), (1300, 600, 110)], 0.016,
               shade=(176, 192, 222))
    b.append('</g>')
    # nav, like Edge City's header
    b += birds([(84, 64, 1.3, 0.0), (146, 44, 1.0, 0.35), (176, 86, 0.85, 0.7)])
    for label, x in [('PROJECTS', 956), ('STACK', 1066), ('CONTACT', 1150)]:
        b.append(text(label, 'medium', 15, x, 70, fill=INK, tracking=0.6, opacity=0.72))
    # headline
    b.append(text('~/ vishnu kumar', 'mono', 17, 72, 178, opacity=0.75))
    b.append(text('Vishnu Kumar', 'light', 92, 66, 268))
    b.append(text('Full-stack & Web3 builder.', 'light', 32, 70, 318, opacity=0.85))
    rows = ['Building Tenor, a prop firm on Circle\u2019s Arc', 'Shipping at ETHGlobal, Devcon & Hack Club']
    for i, row in enumerate(rows):
        y = 372 + i * 36
        b.append(sun(80, y - 6, 4.2))
        b.append(text(row, 'regular', 21, 98, y))
    # pills
    px, py = 72, 456
    for i, label in enumerate(['Full-stack', 'Web3', 'Hackathons']):
        tw = measure(label, 'medium', 15)
        fill, ink = (INK, '#ffffff') if i == 0 else ('#ffffff', INK)
        b.append(f'<rect x="{px}" y="{py}" width="{tw + 32:.0f}" height="36" rx="18" fill="{fill}" fill-opacity="{1 if i == 0 else 0.92}"/>')
        b.append(text(label, 'medium', 15, px + 16, py + 23, fill=ink))
        px += tw + 42
    b.append(text('IST \u00b7 UTC+5:30', 'mono', 13, 1229, 100, anchor='end', opacity=0.7))
    b.append(text('\u2197 NOW: TENOR ON ARC TESTNET', 'mono', 13, 1229, 120, anchor='end', opacity=0.7))
    return svg(W, H, b, 'Vishnu Kumar: full-stack and Web3 builder', ANIM)


def mini_art(kind, rng, x, y, w, h):
    out = []
    if kind == 'tenor':
        price = 0.5
        for i in range(11):
            o = price
            price = max(0.12, min(0.88, price + rng.uniform(-0.18, 0.22)))
            c = price
            hi, lo = max(o, c) + rng.uniform(0.03, 0.1), min(o, c) - rng.uniform(0.03, 0.1)
            cx = x + 14 + i * (w - 28) / 10
            col = (52, 168, 118) if c >= o else (226, 92, 92)
            for v in [lo + (hi - lo) * k / 10 for k in range(11)]:
                out.append(dot(cx, y + h * (1 - v), 1.0, jit(col, rng, 10)))
            for v in [min(o, c) + (abs(c - o) + 0.03) * k / 12 for k in range(13)]:
                for dx in (-5, -2.5, 0, 2.5, 5):
                    out.append(dot(cx + dx, y + h * (1 - v), 1.6, jit(col, rng, 16)))
    elif kind == 'hemo':
        cx, cy, s = x + w * 0.36, y + h * 0.6, h * 0.3
        for _ in range(1400):
            u, v = rng.uniform(-1, 1), rng.uniform(-1.9, 1)
            inside = (v >= 0 and u * u + v * v <= 1) or (v < 0 and abs(u) <= (1 + v / 1.9) ** 1.3)
            if inside:
                c = mix((240, 120, 120), (170, 24, 48), (u + v + 1) / 2.5)
                out.append(dot(cx + u * s, cy + v * s, rng.uniform(1.6, 2.6), jit(c, rng, 14)))
        pts = [(cx + s * 1.1, cy + s * 0.2), (x + w * 0.72, y + h * 0.75), (x + w * 0.86, y + h * 0.3)]
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            for k in range(14):
                out.append(dot(ax + (bx - ax) * k / 14, ay + (by - ay) * k / 14, 1.6, (20, 27, 52), 0.6))
        out.append(f'<circle cx="{pts[-1][0]:.0f}" cy="{pts[-1][1]:.0f}" r="7" fill="none" stroke="{INK}" stroke-width="2"/>')
    elif kind == 'sfi':
        cx, cy, r = x + w / 2, y + h / 2, h * 0.42
        for _ in range(1000):
            a, d = rng.uniform(0, 2 * math.pi), r * math.sqrt(rng.random())
            px, py = cx + d * math.cos(a), cy + d * math.sin(a)
            hexr = r / max(abs(math.cos(((a + math.pi / 6) % (math.pi / 3)) - math.pi / 6)), 0.01) * 0.866
            if d > hexr:
                continue
            c = mix((170, 140, 255), (88, 60, 200), (py - cy + r) / (2 * r))
            if 0.5 * r < d < 0.64 * r:
                c = (255, 255, 255)
            out.append(dot(px, py, rng.uniform(1.5, 2.5), jit(c, rng, 12)))
    elif kind == 'dmail':
        ex, ey, ew, eh = x + w * 0.12, y + h * 0.2, w * 0.76, h * 0.62
        for _ in range(1000):
            px, py = rng.uniform(ex, ex + ew), rng.uniform(ey, ey + eh)
            fx = abs(px - (ex + ew / 2)) / (ew / 2)
            flap = ey + eh * 0.55 * (1 - fx)
            c = (255, 255, 255) if py > flap else (196, 210, 238)
            if abs(py - flap) < 3:
                c = (20, 27, 52)
            out.append(dot(px, py, rng.uniform(1.5, 2.4), jit(c, rng, 8)))
        bx, by = ex + ew - 2, ey - 6
        out.append(f'<circle cx="{bx:.0f}" cy="{by:.0f}" r="17" fill="#ffffff"/>')
        for k in range(26):
            a = k / 26 * 2 * math.pi
            out.append(dot(bx + 17 * math.cos(a), by + 17 * math.sin(a), 2, (52, 168, 118)))
        out.append(text('92', 'medium', 14, bx, by + 5, anchor='middle'))
    return out


def card(slug, kind, title, desc, tags, live):
    rng = random.Random(hash(slug) % 1000 if False else sum(map(ord, slug)))
    W, H = 640, 300
    b = [paper_grid(W, H, step=22, rx=24), f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="24" fill="none" stroke="#dcdee4"/>']
    ax, ay, aw, ah = 420, 28, 192, 192
    b.append(f'<defs><linearGradient id="art" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#bcd3f0"/><stop offset="1" stop-color="#eef3fb"/></linearGradient></defs>')
    b.append(f'<rect x="{ax}" y="{ay}" width="{aw}" height="{ah}" rx="18" fill="url(#art)"/>')
    for _ in range(140):
        px, py = rng.uniform(ax + 6, ax + aw - 6), rng.uniform(ay + ah * 0.72, ay + ah - 6)
        b.append(dot(px, py, rng.uniform(2.5, 4), jit((250, 251, 255), rng, 6), 0.85))
    b += mini_art(kind, rng, ax + 16, ay + 16, aw - 32, ah - 32)
    b.append(text('~/ ' + slug, 'mono', 14, 32, 50, opacity=0.7))
    b.append(text(title, 'light', 44, 30, 102))
    for i, line in enumerate(wrap(desc, 'regular', 18, 368)[:3]):
        b.append(text(line, 'regular', 18, 32, 140 + i * 26, opacity=0.82))
    px = 32
    for i, label in enumerate(tags):
        tw = measure(label, 'medium', 13)
        fill, ink = (INK, '#ffffff') if i == 0 else ('#ffffff', INK)
        b.append(f'<rect x="{px}" y="240" width="{tw + 26:.0f}" height="30" rx="15" fill="{fill}"/>')
        b.append(text(label, 'medium', 13, px + 13, 259.5, fill=ink))
        px += tw + 34
    b.append(text(('\u2197 LIVE' if live else '\u2197 REPO'), 'mono', 13, W - 30, 258, anchor='end', opacity=0.75))
    return svg(W, H, b, f'{title}: {desc}')


def footer():
    rng = random.Random(5)
    W, H, M = 1280, 220, 18
    b = [paper_grid(W, H, rx=28)]
    b += sky(rng, M, M, W - 2 * M, H - 2 * M, 26, top=(150, 186, 232), bottom=(206, 222, 244), n=500)
    b.append('<g class="drift">')
    b += cloud(rng, [(120, 190, 80), (260, 170, 90), (380, 200, 70)], 0.016)
    b.append('</g>')
    b += cloud(rng, [(900, 200, 80), (1040, 170, 95), (1180, 195, 80)], 0.016)
    b.append('</g>')
    b.append(text('The best way to build the future is to ship it.', 'light', 34, W / 2, 112, anchor='middle'))
    b.append(text('~/ thanks for stopping by', 'mono', 14, W / 2, 146, anchor='middle', opacity=0.7))
    return svg(W, H, b, 'The best way to build the future is to ship it.', '.drift{animation:drift 14s ease-in-out infinite}@keyframes drift{50%{transform:translateX(18px)}}')


CARDS = [
    ('tenor', 'tenor', 'Tenor', 'A 100% A-book prop firm on Circle\u2019s Arc: real fills, pre-funded losses onchain, USDC payouts.', ['Next.js', 'Solidity', 'viem'], True),
    ('hemoarrive', 'hemo', 'HemoArrive', 'Finds blood that can reach the patient in time, splits supply across hospitals and re-routes live.', ['React', 'TypeScript', 'Leaflet'], False),
    ('sfi', 'sfi', 'SFI', 'Soulbound tokens that carry your social identity, mintable and updatable on Base Sepolia.', ['Solidity', 'Hardhat', 'IPFS'], False),
    ('d-mail', 'dmail', 'GRC-20 D-Mail', 'Wallet-to-wallet mail with onchain reputation on every sender. Built at ETHGlobal.', ['Next.js', 'XMTP', 'Hypergraph'], False),
]

if __name__ == '__main__':
    files = {'banner.svg': banner(), 'footer.svg': footer()}
    for slug, kind, title, desc, tags, live in CARDS:
        files[f'card-{slug}.svg'] = card(slug, kind, title, desc, tags, live)
    for name, content in files.items():
        with open(os.path.join(HERE, name), 'w') as fh:
            fh.write(content)
        print(f'{name}: {len(content) // 1024} KB')
