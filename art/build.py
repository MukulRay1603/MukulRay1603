"""Draws the profile README art in the portfolio's style.

Every image comes in a dark and a light version (GitHub picks one with
prefers-color-scheme). Fonts are subset per image and embedded, so the
SVGs need nothing from the network.

    pip install fonttools brotli
    python art/build.py
"""
import base64, io, math, os, sys
from html import escape
from fontTools.ttLib import TTFont
from fontTools.subset import Subsetter, Options

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'assets')
FONTS = {'serif': os.path.join(HERE, 'fonts', 'cinzel-latin.woff2'),
         'sans': os.path.join(HERE, 'fonts', 'nunito-sans-latin.woff2')}
FAMILY = {'serif': 'Cinzel', 'sans': 'Nunito Sans'}

THEMES = {
    'dark': dict(bg='#070b18', bg2='#0b1022', surface='#0e1426', line='rgba(216,182,110,.22)',
                 line2='rgba(216,182,110,.45)', text='#e7e3d7', muted='#aeb1c2', title='#f7f1e1',
                 gold='#d8b66e', gold_hi='#f0dfaf', gold_lo='#a07f3e', star='#f3ead2',
                 acc=dict(anemo='#7fd3c0', dendro='#add06a', electro='#bf9cf5', hydro='#6cc0f0',
                          cryo='#ade0ec', geo='#ebbd5c', pyro='#f29a72', gold='#d8b66e')),
    'light': dict(bg='#f6f0e3', bg2='#efe7d6', surface='#fffcf5', line='rgba(138,100,32,.22)',
                  line2='rgba(138,100,32,.45)', text='#1d2232', muted='#454d66', title='#141826',
                  gold='#8a6420', gold_hi='#6e4d12', gold_lo='#c09a4c', star='#c28f34',
                  acc=dict(anemo='#0e6a4e', dendro='#465f0e', electro='#6340b5', hydro='#145b8b',
                           cryo='#195f72', geo='#764f00', pyro='#963a17', gold='#8a6420')),
}

_metrics = {}


def width(text, kind, size, bold=False):
    """Rough advance width, used for layout (wrapping, pill sizes)."""
    if kind not in _metrics:
        f = TTFont(FONTS[kind])
        _metrics[kind] = (f.getBestCmap(), f['hmtx'], f['head'].unitsPerEm)
    cmap, hmtx, upm = _metrics[kind]
    w = sum(hmtx[cmap[ord(c)]][0] if ord(c) in cmap else upm * .55 for c in text)
    return w / upm * size * (1.06 if bold else 1)


def font_face(kind, chars):
    f = TTFont(FONTS[kind])
    opts = Options(); opts.flavor = 'woff2'; opts.layout_features = ['kern', 'liga', 'lnum']
    s = Subsetter(options=opts); s.populate(text=''.join(sorted(set(chars + ' '))))
    s.subset(f)
    buf = io.BytesIO(); f.flavor = 'woff2'; f.save(buf)
    b64 = base64.b64encode(buf.getvalue()).decode()
    return (f"@font-face{{font-family:'{FAMILY[kind]}';src:url(data:font/woff2;base64,{b64}) format('woff2');"
            f"font-weight:200 1000}}")


class SVG:
    def __init__(self, w, h, label):
        self.w, self.h, self.label = w, h, label
        self.parts, self.css, self.chars = [], [], {'serif': '', 'sans': ''}

    def add(self, s):
        self.parts.append(s)

    def text(self, x, y, s, kind='sans', size=16, fill='#fff', weight=400, anchor='start', ls=0, extra=''):
        self.chars[kind] += s
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{FAMILY[kind]}" font-size="{size}" '
                 f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}" letter-spacing="{ls}" {extra}>'
                 f'{escape(s)}</text>')

    def save(self, name):
        faces = ''.join(font_face(k, c) for k, c in self.chars.items() if c)
        out = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
               f'viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{escape(self.label)}">'
               f'<title>{escape(self.label)}</title><style>{faces}{"".join(self.css)}'
               f'@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>'
               + ''.join(self.parts) + '</svg>')
        with open(os.path.join(OUT, name), 'w', encoding='utf-8') as fh:
            fh.write(out)


def stars(svg, t, n, seed, area, twinkle=True, r=(0.6, 1.6)):
    import random
    rnd = random.Random(seed)
    x0, y0, x1, y1 = area
    for i in range(n):
        x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
        rad = rnd.uniform(*r); op = rnd.uniform(.25, .9)
        cls = f' class="tw{i % 3}"' if twinkle else ''
        svg.add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rad:.2f}" fill="{t["star"]}" opacity="{op:.2f}"{cls} '
                f'style="animation-delay:-{rnd.uniform(0, 6):.1f}s"/>')
    if twinkle:
        svg.css.append('.tw0{animation:tw 4s ease-in-out infinite}.tw1{animation:tw 6s ease-in-out infinite}'
                       '.tw2{animation:tw 9s ease-in-out infinite}@keyframes tw{50%{opacity:.08}}')


def rune(svg, t, cx, cy, s, spin=True):
    """The portfolio's hero rune, scaled to radius s*300."""
    k = s
    g1, g2 = t['gold'], t['acc']['anemo']
    svg.add(f'<defs><linearGradient id="rg1" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{g1}"/>'
            f'<stop offset="1" stop-color="{g2}"/></linearGradient><linearGradient id="rg2" x1="0" y1="0" x2="1" y2="1">'
            f'<stop offset="0" stop-color="{g2}"/><stop offset="1" stop-color="{t["acc"]["electro"]}"/></linearGradient></defs>')
    svg.add(f'<g transform="translate({cx - 300 * k:.1f} {cy - 300 * k:.1f}) scale({k})" fill="none" opacity=".55">'
            f'<g class="spin"><circle cx="300" cy="300" r="280" stroke="url(#rg1)" stroke-dasharray="8 16"/>'
            f'<circle cx="300" cy="300" r="258" stroke="url(#rg1)" stroke-width=".5" opacity=".6"/>'
            f'<polygon points="300,30 332,268 570,300 332,332 300,570 268,332 30,300 268,268" stroke="url(#rg2)" stroke-width=".9"/></g>'
            f'<g class="spinr"><circle cx="300" cy="300" r="178" stroke="url(#rg2)" stroke-dasharray="4 20"/>'
            f'<circle cx="300" cy="300" r="158" stroke="url(#rg1)" stroke-width=".5" stroke-dasharray="2 10"/>'
            f'<polygon points="300,132 378,258 378,342 300,468 222,342 222,258" stroke="url(#rg1)" stroke-width=".9"/></g>'
            f'<g stroke="url(#rg1)" opacity=".7"><path d="M300 22v22M300 556v22M22 300h22M556 300h22M88 88l14 14M498 102l14-14M88 512l14-14M512 512l-14-14"/></g></g>')
    if spin:
        svg.css.append('.spin,.spinr{transform-origin:300px 300px;transform-box:view-box}'
                       '.spin{animation:spin 120s linear infinite}.spinr{animation:spin 80s linear infinite reverse}'
                       '@keyframes spin{to{transform:rotate(360deg)}}')


def constellation(svg, t, pts, cls, delay):
    """Stars joined by a line that draws itself, holds, then fades."""
    d = 'M' + ' L'.join(f'{x} {y}' for x, y in pts)
    svg.add(f'<path d="{d}" fill="none" stroke="{t["gold"]}" stroke-width="1" stroke-opacity=".55" pathLength="100" '
            f'class="draw" style="animation-delay:{delay}s"/>')
    for x, y in pts:
        svg.add(f'<circle cx="{x}" cy="{y}" r="2.4" fill="{t["gold_hi"]}"/>')
    svg.css.append('.draw{stroke-dasharray:100;stroke-dashoffset:100;animation:draw 12s ease-in-out infinite}'
                   '@keyframes draw{0%{stroke-dashoffset:100;opacity:1}35%{stroke-dashoffset:0}80%{stroke-dashoffset:0;opacity:1}'
                   '100%{stroke-dashoffset:0;opacity:0}}')


# ───────────────────────── banner ─────────────────────────
def banner(t, mode):
    """The one drawn piece on the page: the name, the role, and the ring of stars from the portfolio's first screen."""
    W, H = 880, 232
    s = SVG(W, H, 'Mukul Rayana, AI Engineer and Forward Deployed Engineer')
    s.add(f'<defs><radialGradient id="glow" cx="80%" cy="50%" r="55%"><stop offset="0" stop-color="{t["gold"]}" stop-opacity=".17"/>'
          f'<stop offset="1" stop-color="{t["gold"]}" stop-opacity="0"/></radialGradient>'
          f'<linearGradient id="bgg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{t["bg2"]}"/><stop offset="1" stop-color="{t["bg"]}"/></linearGradient>'
          f'<linearGradient id="goldtx" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{t["gold"]}"/>'
          f'<stop offset=".40" stop-color="{t["gold"]}"/><stop offset=".5" stop-color="{"#fff7dd" if mode == "dark" else "#e0b45a"}"/>'
          f'<stop offset=".60" stop-color="{t["gold"]}"/><stop offset="1" stop-color="{t["gold"]}"/>'
          f'<animateTransform attributeName="gradientTransform" type="translate" values="-1 0;1 0;1 0" keyTimes="0;.3;1" dur="9s" repeatCount="indefinite"/>'
          f'</linearGradient></defs>')
    s.add(f'<rect width="{W}" height="{H}" rx="16" fill="url(#bgg)"/><rect width="{W}" height="{H}" rx="16" fill="url(#glow)"/>')
    stars(s, t, 34, 7, (590, 12, W - 12, H - 12))
    cx, cy = 716, H / 2
    rune(s, t, cx, cy, .36)
    for r, o in ((60, .55), (92, .32)):
        s.add(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{t["gold"]}" stroke-opacity="{o}"/>')
    # five projects, five lit stars on the ring, as on the site
    for k, (a, c) in enumerate(zip((-56, -28, 0, 28, 56), ('anemo', 'gold', 'dendro', 'electro', 'cryo'))):
        x, y = cx + 92 * math.cos(math.radians(a)), cy + 92 * math.sin(math.radians(a))
        s.add(f'<g transform="translate({x:.1f} {y:.1f})"><path d="M0-6.500 6.500 0 0 6.500-6.500 0z" fill="{t["acc"][c]}" class="lit" style="animation-delay:{k * 1.4:.1f}s"/></g>')
    s.css.append('.lit{animation:lit 7s ease-in-out infinite}@keyframes lit{0%,24%,100%{transform:none}10%{transform:scale(1.7)}}')
    s.add(f'<g transform="translate({cx} {cy})"><g class="orbit"><circle cx="-60" cy="0" r="3.500" fill="{t["gold_hi"]}"/>'
          f'<circle cx="-60" cy="0" r="9" fill="{t["gold_hi"]}" opacity=".18"/></g></g>')
    s.css.append('.orbit{animation:spin 26s linear infinite}@keyframes spin{to{transform:rotate(360deg)}}')
    size = 62
    s.text(44, 112, 'MUKUL', 'serif', size, t['title'], 700, ls=1.5)
    s.text(44 + width('MUKUL', 'serif', size, True) + 26, 112, 'RAYANA', 'serif', size, 'url(#goldtx)', 700, ls=1.5)
    s.add(f'<path d="M46 138h150" stroke="{t["gold"]}" stroke-opacity=".7" stroke-width="1.500"/><path d="M204 133l5 5-5 5-5-5z" fill="{t["gold"]}"/>')
    s.text(45, 181, 'AI Engineer', size=27, fill=t['title'], weight=800)
    s.text(45 + width('AI Engineer', 'sans', 27, True) + 12, 181, '· Forward Deployed Engineer', size=27, fill=t['text'], weight=500)
    s.css.append('@media (prefers-reduced-motion:reduce){*{animation:none!important}}')
    s.save(f'banner-{mode}.svg')


# ───────────────────────── project pictures ─────────────────────────
SHOTS = ['pharmachain', 'promise-ledger', 'irminsul', 'nemesis31', 'recon']


def shot(name, folder):
    """A real screenshot from the portfolio, 16:9, rounded, with the site's thin gold edge."""
    from PIL import Image, ImageDraw, ImageChops
    W, H, k = 640, 360, 3
    im = Image.open(os.path.join(folder, name + '-poster.webp')).convert('RGB')
    h = round(im.width * 9 / 16); im = im.crop((0, 0, im.width, min(h, im.height))).resize((W, H), Image.LANCZOS)
    m = Image.new('L', (W * k, H * k), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, W * k - 1, H * k - 1), 22 * k, fill=255)
    e = Image.new('L', (W * k, H * k), 0); ImageDraw.Draw(e).rounded_rectangle((k, k, W * k - k - 1, H * k - k - 1), 21 * k, outline=170, width=2 * k)
    m, e = m.resize((W, H), Image.LANCZOS), e.resize((W, H), Image.LANCZOS)
    im = Image.composite(Image.new('RGB', (W, H), '#b8965a'), im, e); im.putalpha(m)
    name = name.replace('31', '')
    tall = Image.new('RGBA', (W, H + 22), (0, 0, 0, 0)); tall.paste(im, (0, 0))   # a little air above the heading on phones
    tall.save(os.path.join(OUT, name + '.webp'), quality=82, method=6)
    # wide screens get the same picture at 380 px so the words sit beside it; phones get the full width with the words below
    buf = io.BytesIO(); im.save(buf, 'WEBP', quality=84, method=6)
    with open(os.path.join(OUT, name + '-side.svg'), 'w', encoding='utf-8') as fh:
        fh.write('<svg xmlns="http://www.w3.org/2000/svg" width="380" height="214" viewBox="0 0 640 360">'
                 f'<image width="640" height="360" href="data:image/webp;base64,{base64.b64encode(buf.getvalue()).decode()}"/></svg>')


ICONS = {
    'globe': '<circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M3 12h18M12 3c2.6 2.6 3.8 5.6 3.8 9s-1.2 6.4-3.8 9c-2.6-2.6-3.8-5.6-3.8-9S9.4 5.6 12 3z" fill="none" stroke="currentColor" stroke-width="1.6"/>',
    'doc': '<path d="M6 2.5h8l4.5 4.5v14.5H6z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/><path d="M14 2.5V7h4.5M9 12h7M9 16h7" fill="none" stroke="currentColor" stroke-width="1.6"/>',
    'linkedin': '<path fill="currentColor" d="M20.4 20.5h-3.6v-5.6c0-1.3 0-3-1.8-3-1.9 0-2.1 1.4-2.1 2.9v5.7H9.4V9h3.4v1.6c.5-.9 1.6-1.9 3.4-1.9 3.6 0 4.3 2.4 4.3 5.5v6.3zM5.3 7.4a2.1 2.1 0 1 1 0-4.1 2.1 2.1 0 0 1 0 4.1zm1.8 13.1H3.6V9h3.5v11.5zM22.2 0H1.8C.8 0 0 .8 0 1.7v20.6c0 .9.8 1.7 1.8 1.7h20.4c1 0 1.8-.8 1.8-1.7V1.7C24 .8 23.2 0 22.2 0z"/>',
    'hf': '<circle cx="12" cy="10.5" r="8.2" fill="none" stroke="currentColor" stroke-width="1.8"/><circle cx="9" cy="9" r="1.25" fill="currentColor"/><circle cx="15" cy="9" r="1.25" fill="currentColor"/><path d="M8.4 12.6c.9 1.7 2.2 2.5 3.6 2.5s2.7-.8 3.6-2.5" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/><ellipse cx="5.2" cy="19.2" rx="2.6" ry="1.9" fill="currentColor"/><ellipse cx="18.8" cy="19.2" rx="2.6" ry="1.9" fill="currentColor"/>',
    'mail': '<rect x="2.5" y="4.5" width="19" height="15" rx="2.5" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="m3.5 6.5 8.5 6.5 8.5-6.5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/>',
    'play': '<circle cx="12" cy="12" r="9.5" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M10 8.3v7.4l6-3.7z" fill="currentColor"/>',
}


def button(t, mode, name, label, icon, primary=False):
    size = 17
    tw = width(label, 'sans', size, True)
    W, H = int(tw + 78), 50
    s = SVG(W, H, label)
    if primary:
        s.add(f'<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{"#f0dfaf" if mode == "dark" else "#c79b48"}"/>'
              f'<stop offset="1" stop-color="{"#c99a4c" if mode == "dark" else "#8a6420"}"/></linearGradient></defs>')
        s.add(f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="{H / 2 - .5}" fill="url(#bg)"/>')
        ink = '#1a1305' if mode == 'dark' else '#fffaf0'
    else:
        s.add(f'<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="{H / 2 - .75}" fill="{t["surface"]}" stroke="{t["line2"]}" stroke-width="1.5"/>')
        ink = t['gold_hi']
    s.add(f'<g transform="translate(22 13)" color="{ink}" style="color:{ink}"><svg width="24" height="24" viewBox="0 0 24 24">{ICONS[icon]}</svg></g>')
    s.text(56, 31.5, label, size=size, fill=ink, weight=800)
    s.save(f'btn-{name}-{mode}.svg')


BUTTONS = [('portfolio', 'Portfolio', 'globe', True), ('resume', 'Resumé', 'doc', False),
           ('linkedin', 'LinkedIn', 'linkedin', False), ('email', 'Email', 'mail', False)]

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for mode, t in THEMES.items():
        banner(t, mode)
        for b in BUTTONS: button(t, mode, *b)
    if len(sys.argv) > 1:   # python art/build.py <portfolio>/assets/images
        for n in SHOTS: shot(n, sys.argv[1])
    print('built', len(os.listdir(OUT)), 'files in', os.path.abspath(OUT))
