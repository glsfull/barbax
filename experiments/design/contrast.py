"""WCAG 2.1 contrast ratios of the current barbax.ru colours and of the palette proposed in DESIGN_TZ.md.
Run: python3 -I experiments/design/contrast.py
"""


def lum(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def ratio(fg, bg):
    a, b = sorted((lum(fg), lum(bg)), reverse=True)
    return (a + 0.05) / (b + 0.05)


PAIRS = [
    ('now: white on orange button', '#FFFFFF', '#FF9900'),
    ('now: orange text on white', '#FF9900', '#FFFFFF'),
    ('now: green "in stock"', '#6AB344', '#FFFFFF'),
    ('now: "out of stock" #f5f5f5', '#F5F5F5', '#FFFFFF'),
    ('now: #aaa links', '#AAAAAA', '#FFFFFF'),
    ('now: #999 filter counts', '#999999', '#FFFFFF'),
    ('now: #888 review meta', '#888888', '#FFFFFF'),
    ('now: #777 product code', '#777777', '#FFFFFF'),
    ('now: body #333', '#333333', '#FFFFFF'),
    ('now: footer #eee on #444', '#EEEEEE', '#444444'),
    ('now: active tab on #F5F5F5', '#FF9900', '#F5F5F5'),
    ('now: orange headings in footer', '#FF9900', '#444444'),
    ('now: white on menu bar #4E4E4E', '#FFFFFF', '#4E4E4E'),
    ('new: orange headings on #2B2B2B', '#FF9900', '#2B2B2B'),
    ('new: text #222 on white', '#222222', '#FFFFFF'),
    ('new: secondary #5C5C5C', '#5C5C5C', '#FFFFFF'),
    ('new: dark text #1A1A1A on orange #FF9900', '#1A1A1A', '#FF9900'),
    ('new: white on accent-dark #B35900', '#FFFFFF', '#B35900'),
    ('new: accent-dark #B35900 text on white', '#B35900', '#FFFFFF'),
    ('new: hover #8F4700 text on white', '#8F4700', '#FFFFFF'),
    ('new: in stock #2E7D32', '#2E7D32', '#FFFFFF'),
    ('new: out of stock #B3261E', '#B3261E', '#FFFFFF'),
    ('new: muted #5C5C5C on #F5F5F5', '#5C5C5C', '#F5F5F5'),
    ('new: footer #FFFFFF on #2B2B2B', '#FFFFFF', '#2B2B2B'),
    ('new: footer links #D6D6D6 on #2B2B2B', '#D6D6D6', '#2B2B2B'),
    ('new: border #8A8A8A on white (UI 3:1)', '#8A8A8A', '#FFFFFF'),
]

if __name__ == '__main__':
    for name, fg, bg in PAIRS:
        r = ratio(fg, bg)
        print('%-45s %s on %s  %5.2f  %s' % (name, fg, bg, r, 'AA' if r >= 4.5 else ('AA-large/UI' if r >= 3 else 'FAIL')))
