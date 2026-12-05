"""Acid Graphics: the small line drawings the interface uses (skins/acid.css), written into the block between
/* shapes:begin */ and /* shapes:end */ there.

  drips      the head of each page is a sheet of paper that has started to melt: its bottom edge runs into four drips
             (paper, outlined like the sheet; a light and a dark version, the colours baked in)
  floor      a wireframe floor running away to a horizon at the top edge, fading out to the left (the Now and Next screens)
  barcode    on the poll, which is a ballot
  arrow      the arrowhead that ends a long rule (ink; acid after dark)
  arrowrule  a short rule and its arrowhead, after a link
  plusi      a + where the calendar's lines cross (ink; lilac after dark)
Drawings used as masks are black; the CSS colours them.

usage: python tools/acid/shapes.py
"""
import math, os, random, re, sys

INK, LILAC, ACID = '#0e0b14', '#c4b3f7', '#c3f53c'
PAPER_L, PAPER_D, EDGE_D = '#f6f4fe', '#110f17', '#a898de'      # --panel and the big sheets' edge, light and dark


def svg(W, H, body):
    s = "<svg xmlns='http://www.w3.org/2000/svg' width='%g' height='%g' viewBox='0 0 %g %g'>%s</svg>" % (W, H, W, H, body)
    return 'url("data:image/svg+xml,' + s.replace('#', '%23').replace('"', "'") + '")'


def drips(paper, edge, sw=1.5):
    """four drips off a sheet's bottom edge. y0 is the middle of the sheet's border in the picture (the CSS puts the
    picture's top 4 px above the border's top); each drip leaves the border with a small fillet, narrows to its neck
    and ends in a bulb a little wider than the neck. Paper fills it (and covers the border where it leaves), then the
    outline is drawn as an open line that starts and ends on the border, so the two run together."""
    y0 = 4 + sw / 2
    W, H = 300, 40
    paper_d, ink_d = '', ''
    for cx, a, L, b in ((40, 4.6, 19, 6.2), (118, 6.4, 31, 8), (186, 3.4, 12, 4.8), (246, 4.8, 23, 6.4)):
        f = 4.6                                                   # the fillet where it leaves the edge
        n = a * .78                                               # the neck, just above the bulb
        top = y0 + L - b                                          # the bulb's centre
        p = 'M%.2f %.2fC%.2f %.2f %.2f %.2f %.2f %.2f' % (cx - a - f, y0, cx - a - f * .45, y0, cx - a, y0 + f * .45, cx - a, y0 + f)
        p += 'C%.2f %.2f %.2f %.2f %.2f %.2f' % (cx - a, top - b * 1.6, cx - n, top - b * 1.5, cx - n, top - b * .95)
        p += 'C%.2f %.2f %.2f %.2f %.2f %.2f' % (cx - n, top - b * .55, cx - b, top - b * .55, cx - b, top)
        p += 'A%.2f %.2f 0 0 0 %.2f %.2f' % (b, b, cx + b, top)
        p += 'C%.2f %.2f %.2f %.2f %.2f %.2f' % (cx + b, top - b * .55, cx + n, top - b * .55, cx + n, top - b * .95)
        p += 'C%.2f %.2f %.2f %.2f %.2f %.2f' % (cx + n, top - b * 1.5, cx + a, top - b * 1.6, cx + a, y0 + f)
        p += 'C%.2f %.2f %.2f %.2f %.2f %.2f' % (cx + a, y0 + f * .45, cx + a + f * .45, y0, cx + a + f, y0)
        ink_d += p
        paper_d += p + 'L%.2f %.2fL%.2f %.2fZ' % (cx + a + f, y0 - 1.2, cx - a - f, y0 - 1.2)
    body = "<path d='%s' fill='%s'/><path d='%s' fill='none' stroke='%s' stroke-width='%g'/>" % (paper_d, paper, ink_d, edge, sw)
    return svg(W, H, body)


def barcode(seed=7):
    rnd = random.Random(seed)
    x, d = 0.0, ''
    W, H = 132, 24
    while x < W - 4:
        w = rnd.choice((1, 1, 1, 2, 2, 3, 4))
        d += 'M%g 0h%gv%gh-%gz' % (x, w, H if rnd.random() > .12 else H - 5, w)
        x += w + rnd.choice((1, 1, 2, 2, 3))
    return svg(W, H, "<path d='%s'/>" % d)


def floor():
    """lines from a vanishing point above the box to its bottom edge, crossed by lines closer together as they near the
    horizon (the top edge); fading out towards the left"""
    W, H, vx, vy = 240, 120, 150, -70
    g = ("<defs><linearGradient id='g' gradientUnits='userSpaceOnUse' x1='0' y1='0' x2='%d' y2='0'>"
         "<stop offset='0' stop-opacity='0'/><stop offset='.62' stop-opacity='1'/></linearGradient></defs>") % W
    d = ''
    for i in range(-9, 16):
        xb = vx + i * 34
        xa = vx + (xb - vx) * ((0 - vy) / (H - vy))
        d += 'M%.2f 0L%.2f %d' % (xa, xb, H)
    for k in range(1, 9):
        d += 'M0 %.2fH%d' % (H * (k / 8) ** 1.9, W)
    g += "<path d='%s' fill='none' stroke='url(#g)' stroke-width='1'/>" % d
    return svg(W, H, g)


def block():
    L = ['/* shapes:begin (written by tools/acid/shapes.py; edit that, not this) */']
    for mode in ('light', 'dark'):
        dark = mode == 'dark'
        sel = ':root[data-skin="acid"]' + ('[data-mode="dark"]' if dark else '')
        props = [
            '--ac-drips:' + drips(PAPER_D if dark else PAPER_L, EDGE_D if dark else INK),
            '--ac-arrow:' + svg(12, 11, "<path d='M1 1L11.5 5.5L1 10Z' fill='%s'/>" % (ACID if dark else INK)),
            '--ac-plusi:' + svg(11, 11, "<path d='M5 0h1v11H5zM0 5h11v1H0z' fill='%s'/>" % (LILAC if dark else INK)),
        ]
        L.append(sel + '{\n  ' + ';\n  '.join(props) + '}')
    props = ['--ac-floor:' + floor(), '--ac-barcode:' + barcode(),
             '--ac-arrowrule:' + svg(18, 9, "<path d='M0 4h12v1H0z'/><path d='M10 .5L17.5 4.5L10 8.5Z'/>")]
    L.append(':root[data-skin="acid"]{\n  ' + ';\n  '.join(props) + '}')
    L.append('/* shapes:end */')
    return '\n'.join(L)


if __name__ == '__main__':
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    css = os.path.join(root, 'skins', 'acid.css')
    t = open(css, encoding='utf-8', newline='').read()
    nl = '\r\n' if '\r\n' in t else '\n'
    b = block().replace('\n', nl)
    if '/* shapes:begin' not in t:
        print('no shapes block in acid.css; printing it'); print(b); sys.exit(0)
    t = re.sub(r'/\* shapes:begin.*?/\* shapes:end \*/', lambda m: b, t, flags=re.S)
    open(css, 'w', encoding='utf-8', newline='').write(t)
    print('shapes written', len(b), 'chars')
