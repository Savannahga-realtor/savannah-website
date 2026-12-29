"""Re-skin the inner pages of savannahga-realtor.com in the new dark design.

Keeps each page's own content, components and scripts. Replaces the old back bar, hero and footer
with the shared header, a film-still page header and the shared footer, and remaps every color
in the page's CSS, inline styles and scripts to the dark palette by role (background, text, border).
"""
import re, sys, os, colorsys
from bs4 import BeautifulSoup, NavigableString, Comment
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import market

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
SRC = ROOT + 'src/old-pages/'
OUT = ROOT + 'site/'
HOME = open(OUT + 'index.html').read()

# ---------------------------------------------------------------- page addresses
# Netlify lowercases every path and serves /page from page.html, so each page's public address is
# https://savannahga-realtor.com/<lowercase name, no .html>. Files, links, canonical tags, og:url and the
# sitemap all use that form, so Google never sees a URL that redirects.
SITE_URL = 'https://savannahga-realtor.com'
PAGE_NAMES = ['index.html', 'About-John-Blanton.html', 'Book-a-Call.html', 'Home-Valuation.html', 'Moving-to-Savannah.html',
              'Recently-Sold.html', 'Savannah-Buyers-Closing-Checklist.html', 'Savannah-Buyers-Guide.html',
              'Savannah-Flood-Insurance-Guide.html', 'Savannah-Market-Overview.html', 'Savannah-Neighborhood-Guide.html',
              'Savannah-Property-Taxes.html', 'Savannah-Real-Estate-FAQ.html', 'Savannah-Real-Estate-Tools.html',
              'Savannah-Sellers-Closing-Checklist.html', 'Savannah-Sellers-Guide.html', 'Search-Homes.html', 'thank-you.html']
def slug(f):
    f = f.split('/')[-1]
    return '' if f.lower() == 'index.html' else f[:-5].lower() if f.lower().endswith('.html') else f.lower()
def url(f): return '/' + slug(f)
def out_name(f): return (slug(f) or 'index') + '.html'
_LINK = re.compile(r"""(?<=["'(])(?:\./)?(%s)(#[\w-]*)?(?=["')])""" % '|'.join(re.escape(n) for n in PAGE_NAMES), re.I)
def clean_links(html):
    """Point every internal page link at its public address: Savannah-Buyers-Guide.html#x -> /savannah-buyers-guide#x."""
    return _LINK.sub(lambda m: url(m.group(1)) + (m.group(2) or ''), html)

# ---------------------------------------------------------------- shared chrome pulled from the home page
def between(s, start, end, include_end=True):
    a = s.index(start); b = s.index(end, a) + (len(end) if include_end else 0)
    return s[a:b]
SPRITE = between(HOME, '<svg width="0" height="0"', '</svg>\n\n<!-- ============ HEADER', False).rstrip() + '\n</svg>'   # the icon sprite, closed
HEADER = between(HOME, '<div class="top" id="top" role="banner">', '</div>\n\n<!-- ============ MENU', False) + '</div>'
MENU = between(HOME, '<div class="menu" id="menu"', '\n\n<main id="main">', False)
FOOTER = between(HOME, '<div class="foot" role="contentinfo">', '\n\n<!-- ============ FLOATING CALL', False)
FCALL = between(HOME, '<a class="fcall"', '</a>')

# ---------------------------------------------------------------- color mapping
NAMED = {'white': '#ffffff', 'black': '#000000'}
def parse(c):
    c = c.strip().lower()
    c = NAMED.get(c, c)
    if c.startswith('#'):
        h = c[1:]
        if len(h) in (3, 4): h = ''.join(x * 2 for x in h)
        r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
        a = int(h[6:8], 16) / 255 if len(h) == 8 else 1.0
        return r, g, b, a
    m = re.match(r'rgba?\(\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)\s*(?:,\s*([\d.]+)\s*)?\)', c)
    if m:
        r, g, b = (int(float(m.group(i))) for i in (1, 2, 3))
        return r, g, b, float(m.group(4)) if m.group(4) else 1.0
    return None

def lum(r, g, b):
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)

def fmt(r, g, b, a):
    a = round(min(1, max(0, a)), 3)
    return f'rgba({r},{g},{b},{a:g})' if a < 1 else '#%02X%02X%02X' % (r, g, b)
def hx(h, a=1.0):
    r, g, b, _ = parse(h); return fmt(r, g, b, a)

SPECIAL_FG = {(45, 122, 58): '#8FC79A', (184, 58, 42): '#E8907E'}
def map_fg_js(c):
    p = parse(c)
    if p and p[:3] == (196, 113, 74): return '#E8957A'
    return map_fg(c)
EXACT_BG = {(255, 255, 255): '#2A2526', (247, 243, 236): '#1A1718', (242, 234, 216): '#231F20', (255, 243, 236): '#2A2526', (232, 228, 220): '#2A2526'}

def info(c):
    p = parse(c)
    if not p: return None
    r, g, b, a = p
    return r, g, b, a, lum(r, g, b), (max(r, g, b) - min(r, g, b)) / 255

def map_bg(c):
    i = info(c)
    if not i: return c
    r, g, b, a, L, C = i
    if a == 0 or (r, g, b) == (0, 0, 0): return c
    if L >= 0.75:
        if a < 1: return c
        return EXACT_BG.get((r, g, b), '#2A2526')
    if L >= 0.4:
        if C >= 0.25: return '#8C6A45' if a == 1 else fmt(212, 165, 116, a)
        return '#332C2D' if a == 1 else fmt(255, 255, 255, a * .15)
    if L < 0.1 and C < 0.35: return fmt(19, 16, 17, a)
    if a < 1:
        if g > r + 30 and g > b: return fmt(143, 199, 154, min(1, a + .04))
        if r > g + 60 and r > b + 60 and r < 200: return fmt(232, 144, 126, min(1, a + .04))
        return fmt(212, 165, 116, a)
    if C < 0.15: return '#3A3334'
    return '#8C6A45'

def map_fg(c):
    i = info(c)
    if not i: return c
    r, g, b, a, L, C = i
    if a == 0: return c
    if (r, g, b) in SPECIAL_FG: return hx(SPECIAL_FG[(r, g, b)], a)
    if L >= 0.75: return c
    if L >= 0.4: return hx('#D4A574', a) if C >= 0.2 else hx('#B8AEA8', a)
    if L < 0.1:
        if a < 1: return fmt(239, 233, 228, a)
        return '#EFE9E4' if C < 0.12 else '#FFFFFF'
    if C < 0.15: return hx('#B8AEA8', a)
    return hx('#D4A574', a)

def map_bd(c):
    i = info(c)
    if not i: return c
    r, g, b, a, L, C = i
    if a == 0 or (r, g, b) == (0, 0, 0): return fmt(r, g, b, min(.6, a * 2)) if (r, g, b) == (0, 0, 0) else c
    if L >= 0.4:
        if C >= 0.25: return fmt(212, 165, 116, a)
        return fmt(255, 255, 255, min(a, .18)) if a < 1 else 'rgba(255,255,255,.13)'
    if L < 0.1 and C < 0.12: return fmt(0, 0, 0, min(.6, a * 3)) if a < 1 else 'rgba(255,255,255,.22)'
    if L < 0.1: return fmt(212, 165, 116, .55 * a)
    if C < 0.15: return fmt(255, 255, 255, .2 * a)
    return fmt(212, 165, 116, a)

COLOR_RX = re.compile(r'#[0-9a-fA-F]{3,8}\b|rgba?\([^)]*\)|\b(?:white|black)\b')
BG_P = r'background(?:-color|-image)?'
FG_P = r'color|fill|stroke|-webkit-text-fill-color|caret-color|accent-color'
BD_P = r'border(?:-(?:top|right|bottom|left))?(?:-color)?|outline(?:-color)?|box-shadow|text-shadow|text-decoration(?:-color)?|column-rule'
DECL_RX = re.compile(r'(?<![\w-])(' + BG_P + '|' + BD_P + '|' + FG_P + r')(\s*:\s*)([^;{}"\']+)')

def remap_value(prop, val):
    fn = map_bg if re.fullmatch(BG_P, prop) else map_fg if re.fullmatch(FG_P, prop) else map_bd
    return COLOR_RX.sub(lambda m: fn(m.group(0)), val)

def resolve_vars(text, defs):
    for _ in range(3):
        text = re.sub(r'var\(\s*(--[\w-]+)\s*(?:,\s*([^)]+))?\)', lambda m: defs.get(m.group(1), m.group(2) or m.group(0)), text)
    return text

def remap_decls(text):
    return DECL_RX.sub(lambda m: m.group(1) + m.group(2) + remap_value(m.group(1), m.group(3)), text)

def fonts(text):
    text = text.replace('Playfair Display', 'Caslon').replace('Libre Baskerville', 'Caslon').replace('Cormorant Garamond', 'Franklin')
    return re.sub(r'\bJost\b', 'Franklin', text)

def serif_block_fix(decls):
    if 'Caslon' not in decls: return decls
    decls = re.sub(r'font-weight\s*:\s*\d+', 'font-weight:400', decls)
    decls = re.sub(r'font-style\s*:\s*italic', 'font-style:normal', decls)
    if 'font-weight' not in decls: decls = decls.rstrip().rstrip(';') + ';font-weight:400'
    return decls

def transform_css(css, defs):
    roots = []
    def keep_root(m):
        roots.append(m.group(0)); return f'/*ROOT{len(roots)-1}*/'
    css = re.sub(r':root\s*\{[^}]*\}', keep_root, css)
    css = fonts(resolve_vars(css, defs))
    css = remap_decls(css)
    extra = []
    def block(m):
        sel, decls = m.group(1), m.group(2)
        if sel.strip().startswith('@'): return m.group(0)
        decls = re.sub(r'font-style\s*:\s*italic', 'font-style:normal', decls)
        if re.fullmatch(r'\s*(html\s*,\s*)?body\s*', sel):
            decls = re.sub(r"font-family\s*:\s*[^;}]+", "font-family:'Franklin',Helvetica,Arial,sans-serif", decls)
            decls = re.sub(r'font-size\s*:\s*1[0-5]px', 'font-size:16px', decls)
            decls = re.sub(r'background(?:-color)?\s*:\s*[^;}]+', 'background:#1A1718', decls)
            return sel + '{' + decls + '}'
        if re.search(r'(^|[\s,>])em\s*$', sel.strip()) or sel.strip().endswith(' em'):
            decls = re.sub(r'font-style\s*:\s*italic', 'font-style:normal', decls)
        if 'Caslon' in decls:
            decls = serif_block_fix(decls)
            sels = [x.strip() for x in sel.split(',') if x.strip() and ':' not in x]
            if sels: extra.append(','.join(x + ' em' for x in sels) + '{font-style:normal}')
        return sel + '{' + decls + '}'
    css = re.sub(r'([^{}]+)\{([^{}]*)\}', block, css)
    # variables stay defined for scripts that read them; give them dark-friendly text values
    for i, r in enumerate(roots):
        r2 = re.sub(r'(--[\w-]+)(\s*:\s*)([^;}]+)', lambda m: m.group(1) + m.group(2) + COLOR_RX.sub(lambda c: map_fg(c.group(0)), m.group(3)), fonts(r))
        css = css.replace(f'/*ROOT{i}*/', r2)
    return css + '\n' + '\n'.join(extra)

def transform_inline(style, defs):
    s = remap_decls(fonts(resolve_vars(style, defs)))
    s = re.sub(r'font-style\s*:\s*italic', 'font-style:normal', s)
    return serif_block_fix(s) if 'Caslon' in s else s

JS_STYLE_RX = re.compile(r"(\.style\.)(background(?:Color)?|color|borderColor|border)(\s*=\s*)(['\"])([^'\"]*)\4")
def transform_js(js, defs):
    js = fonts(js)
    def prop_assign(m):
        val = resolve_vars(m.group(5), defs)
        prop = {'background': 'background', 'backgroundColor': 'background', 'color': 'color', 'borderColor': 'border-color', 'border': 'border'}[m.group(2)]
        mapped = COLOR_RX.sub(lambda c: map_fg_js(c.group(0)), val) if prop == 'color' else remap_value(prop, val)
        return m.group(1) + m.group(2) + m.group(3) + m.group(4) + mapped + m.group(4)
    js = JS_STYLE_RX.sub(prop_assign, js)
    # style="..." strings built in scripts
    def style_str(m):
        return m.group(1) + transform_inline(m.group(2), defs) + m.group(3)
    js = re.sub(r'(style=\\?")([^"\\]*)(\\?")', style_str, js)
    # quoted color literals that get concatenated into style strings (text and border colors)
    js = re.sub(r"(\.style\.\w+\s*=\s*)?(['\"])(#[0-9a-fA-F]{3,6})\2", lambda m: m.group(0) if m.group(1) else m.group(2) + map_fg_js(m.group(3)) + m.group(2), js)
    js = re.sub(r"(\.style\.\w+\s*=\s*)?(['\"])var\((--[\w-]+)\)\2", lambda m: m.group(0) if (m.group(1) or m.group(3) not in defs) else m.group(2) + map_fg(defs[m.group(3)]) + m.group(2), js)
    return js

# ---------------------------------------------------------------- emoji
EMOJI_RX = re.compile('[\U0001F000-\U0001FAFF☀-☄☆-⛿✉✅❌✂✏️‍⭐⬆⬇⏰-⏺]')
def strip_emoji(soup):
    for t in soup.find_all(string=True):
        if t.parent and t.parent.name in ('script', 'style'): continue
        if isinstance(t, Comment): continue
        if EMOJI_RX.search(t):
            new = EMOJI_RX.sub('', t)
            new = re.sub(r'^\s+(?=\S)', lambda m: ' ' if t.previous_sibling else '', new) if new.strip() else new.strip()
            t.replace_with(new)

# ---------------------------------------------------------------- pages
NAV_MATCH = {
    'Savannah-Buyers-Guide.html': 'Savannah-Buyers-Guide.html', 'Savannah-Sellers-Guide.html': 'Savannah-Sellers-Guide.html',
    'Savannah-Neighborhood-Guide.html': 'Savannah-Neighborhood-Guide.html', 'Savannah-Market-Overview.html': 'Savannah-Market-Overview.html',
    'About-John-Blanton.html': 'About-John-Blanton.html'}

PAGES = [
    dict(f='About-John-Blanton.html', img='still-bridge', css='.cta-btn:hover,.cta-btn.primary{background:#D4A574!important;border-color:#D4A574!important;color:#231F20!important}', crumb='About John', eye='Savannah native · REALTOR®', h1='Meet John Blanton',
         title='About John Blanton | Savannah REALTOR®',
         desc='John Blanton is a Savannah native and REALTOR® with Corcoran Austin Hill Realty: 16 closed sales worth $6.8 million, a finance and risk management background, and Georgia license 425634.',
         related=['Recently-Sold.html','Book-a-Call.html','Moving-to-Savannah.html','Savannah-Flood-Insurance-Guide.html']),
    dict(f='Recently-Sold.html', img='still-downtown', crumb='Listings and sales', eye='Closed sales and listings · MLS records', h1='My Savannah sales and listings',
         title='John Blanton’s Sales and Listings | Savannah REALTOR®',
         desc='Every closing by John Blanton, REALTOR®: 16 sales worth $6.8 million in Savannah and nearby, with closing dates and the side he represented, plus his current listings.',
         related=['About-John-Blanton.html','Home-Valuation.html','Savannah-Sellers-Guide.html','Book-a-Call.html']),
    dict(f='Home-Valuation.html', img='still-skyline', css='''
.field .radio-opt{display:flex;align-items:center;text-transform:none;letter-spacing:0;font-size:15px}
.field .check-opt{display:flex;align-items:center;text-transform:none;letter-spacing:0;font-size:15px}
.radio-opt span,.check-opt span{font-size:15px;text-transform:none;letter-spacing:0}
.radio-opt input,.check-opt input{accent-color:#D4A574;margin:0}
.submit-btn{background:#fff!important;color:#231F20!important;border:1px solid #fff!important;letter-spacing:.16em}
.submit-btn:hover{background:#D4A574!important;border-color:#D4A574!important;opacity:1}''', crumb='Home valuation', eye='Free · No obligation · Savannah, GA', h1='What’s my Savannah home worth?',
         title='Free Savannah Home Valuation | John Blanton',
         related=['Savannah-Sellers-Guide.html','Savannah-Market-Overview.html','Savannah-Real-Estate-Tools.html','Savannah-Sellers-Closing-Checklist.html']),
    dict(f='thank-you.html', img='hero-desktop', crumb='Thank you', eye='Request received', h1='Thank you. I’ll be in touch soon.', title='Thank You | John Blanton | Savannah REALTOR®',
         desc='Thank you for requesting a home valuation from John Blanton, Corcoran Austin Hill Realty.'),
    dict(f='Savannah-Buyers-Guide.html', img='still-river', crumb='Buyer’s guide', eye='Complete home buyer’s guide', h1='How to buy a home in Savannah', xtra='div.stats',
         title='Savannah Home Buyer’s Guide (2026) | John Blanton',
         related=['Savannah-Neighborhood-Guide.html','Savannah-Property-Taxes.html','Savannah-Flood-Insurance-Guide.html','Moving-to-Savannah.html','Savannah-Buyers-Closing-Checklist.html','Savannah-Real-Estate-Tools.html'],
         desc='A complete guide to buying a home in Savannah, GA: an eight-step roadmap, a neighborhood index, current market data and mortgage rates, from John Blanton, Corcoran Austin Hill Realty.'),
    dict(f='Savannah-Sellers-Guide.html', img='still-downtown', crumb='Seller’s guide', eye='Complete home seller’s guide', h1='How to sell a home in Savannah', xtra='div.stats',
         title='Savannah Home Seller’s Guide (2026) | John Blanton',
         related=['Home-Valuation.html','Savannah-Market-Overview.html','Savannah-Real-Estate-Tools.html','Savannah-Sellers-Closing-Checklist.html'],
         desc='A complete guide to selling a home in Savannah, GA: pricing strategy, prep projects that pay off, Georgia closing costs and current market data, from John Blanton, Corcoran Austin Hill Realty.'),
    dict(f='Savannah-Buyers-Closing-Checklist.html', img='still-harbor', crumb='Buyer’s closing checklist', eye='2026 edition · Savannah, Georgia', h1='Savannah buyer’s closing checklist', cover=True,
         title='Savannah Buyer’s Closing Checklist | John Blanton',
         related=['Savannah-Property-Taxes.html','Savannah-Flood-Insurance-Guide.html','Moving-to-Savannah.html','Savannah-Buyers-Guide.html'],
         desc='Everything to do after you close on a Savannah home: utilities, safety, address updates, property tax, homestead exemption and more, from John Blanton, Corcoran Austin Hill Realty.'),
    dict(f='Savannah-Sellers-Closing-Checklist.html', img='still-rooftops', crumb='Seller’s closing checklist', eye='2026 edition · Savannah, Georgia', h1='Savannah seller’s closing checklist', cover=True,
         title='Savannah Seller’s Closing Checklist | John Blanton',
         related=['Savannah-Property-Taxes.html','Savannah-Sellers-Guide.html','Savannah-Market-Overview.html','Home-Valuation.html']),
    dict(f='Savannah-Neighborhood-Guide.html', img='still-skyline', map=True, css=".hmap{margin:0 0 40px}.hmap-head{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:6px 24px;margin-bottom:14px}.hmap-head h2{font-family:'Caslon',serif;font-weight:400;font-size:clamp(26px,1.2rem + 1vw,34px);line-height:1.1;color:#FFFFFF;margin:0}.hmap-head p{font-size:14px;color:#B8AEA8;margin:0}.hmap-box{position:relative;height:clamp(340px,56vh,500px);border:1px solid rgba(255,255,255,.13);background:#131011}#hoodMap{position:absolute;inset:0;background:#131011;font-family:'Franklin',sans-serif}#hoodMap .leaflet-tile-pane{filter:invert(1) hue-rotate(180deg) brightness(.9) contrast(.9) saturate(.35)}.hm-pin{display:grid;place-items:center}.hm-pin span{width:14px;height:14px;border-radius:50%;background:#D4A574;border:2px solid #131011;box-shadow:0 0 0 3px rgba(212,165,116,.3);transition:transform .2s}.hm-pin:hover span,.hm-pin:focus span,.hm-pin.on span{transform:scale(1.45)}.hm-pin:focus{outline:none}.hm-pin:focus-visible span{box-shadow:0 0 0 3px #FFFFFF}#hoodMap .leaflet-popup-content-wrapper,#hoodMap .leaflet-popup-tip{background:#1A1718;color:#EFE9E4;box-shadow:0 10px 30px rgba(0,0,0,.5)}#hoodMap .leaflet-popup-content-wrapper{border-radius:2px;border:1px solid rgba(255,255,255,.13)}#hoodMap .leaflet-popup-content{margin:16px 20px;font-size:14px;line-height:1.5}#hoodMap a.leaflet-popup-close-button{color:#B8AEA8}.hm-zip{font-size:10px;letter-spacing:.18em;text-transform:uppercase;color:#D4A574;margin:0 0 6px!important}.hm-name{font-family:'Caslon',serif;font-weight:400;font-size:21px;line-height:1.15;color:#FFFFFF;margin:0 0 4px}.hm-price{font-size:14px;color:#B8AEA8;margin:0 0 12px!important}#hoodMap a.hm-go{color:#D4A574;font-size:13px;font-weight:600;text-decoration:none;border-bottom:1px solid rgba(212,165,116,.5)}#hoodMap .leaflet-tooltip{background:#1A1718;color:#FFFFFF;border:1px solid rgba(255,255,255,.13);border-radius:2px;box-shadow:none;font-size:13px;padding:5px 9px}#hoodMap .leaflet-tooltip-top:before{border-top-color:#1A1718}#hoodMap .leaflet-bar{border:1px solid rgba(255,255,255,.13);box-shadow:none}#hoodMap .leaflet-bar a,#hoodMap .leaflet-bar a:hover{background:#1A1718;color:#EFE9E4;border-bottom-color:rgba(255,255,255,.13)}#hoodMap .leaflet-control-attribution{background:rgba(19,16,17,.8);color:#B8AEA8}#hoodMap .leaflet-control-attribution a{color:#EFE9E4}.map-btn{display:inline-flex;align-items:center;gap:6px;min-height:36px;margin-top:12px;padding:0 14px;background:transparent;border:1px solid rgba(255,255,255,.13);border-radius:18px;color:#D4A574;font-family:'Franklin',sans-serif;font-size:11px;font-weight:600;letter-spacing:.12em;text-transform:uppercase;cursor:pointer}.map-btn:hover,.map-btn:focus-visible{border-color:#D4A574}.map-btn .ic{width:15px;height:15px}.hood-card{scroll-margin-top:calc(var(--hh) + 84px)}.hood-card.flash{box-shadow:0 0 0 2px #D4A574}@media(max-width:680px){.filter-bar{top:var(--hh)}.hmap-box{height:360px}}", crumb='Neighborhood guide', eye='Local’s guide · 2026', h1='Savannah neighborhood guide',
         title='Savannah Neighborhood Guide | John Blanton',
         desc='A local’s guide to 16 Savannah-area neighborhoods, from downtown to the islands: home styles, price ranges, flood notes, and where to eat and drink, from John Blanton, Corcoran Austin Hill Realty.',
         related=['Savannah-Buyers-Guide.html','Savannah-Market-Overview.html','Savannah-Flood-Insurance-Guide.html','Moving-to-Savannah.html']),
    dict(f='Savannah-Market-Overview.html', img='still-bridge', live=True, css='.bar-fill{background:#4A403E!important}.bar-fill[style*="width:100%"]{background:#D4A574!important}.bar-fill[style*="width:100%"] .bar-count{color:#231F20!important}', crumb='Market overview', eye='Last 180 days · Chatham County', h1='Savannah real estate market overview', xtra='div.report-date',
         title='Savannah Real Estate Market: Last 180 Days | John Blanton',
         related=['Savannah-Neighborhood-Guide.html','Savannah-Buyers-Guide.html','Savannah-Sellers-Guide.html','Home-Valuation.html'],
         desc='Savannah and Chatham County real estate market data: live monthly MLS charts updated nightly, plus the last 180 days of sale prices, days on market, sale-to-list ratio, inventory and prices by ZIP code.'),
    dict(f='Savannah-Real-Estate-Tools.html', img='hero-desktop', css='.hint a{color:#D4A574;text-underline-offset:2px}#p-bc-seller[style*="#131011"],#p-bc-buyer[style*="#131011"]{background:#D4A574!important;color:#231F20!important}.slider-wrap input[type=range]{height:4px!important;padding:0!important;border:0!important;background:#4A403E!important;box-shadow:none!important}.slider-wrap input[type=range]::-webkit-slider-thumb{background:#D4A574!important;border:0!important}.slider-wrap input[type=range]::-moz-range-thumb{background:#D4A574;border:0;width:20px;height:20px;border-radius:50%}@media(max-width:900px){.tab-nav{justify-content:flex-start!important;overflow-x:auto;-webkit-overflow-scrolling:touch;scrollbar-width:none}.tab-nav::-webkit-scrollbar{display:none}.tab-btn{flex:none!important}}', crumb='Calculators', eye='Free tools · Savannah, Georgia · 2026', h1='Savannah real estate calculators',
         title='Savannah Mortgage and Closing Cost Calculators | John Blanton',
         related=['Savannah-Property-Taxes.html','Savannah-Flood-Insurance-Guide.html','Savannah-Buyers-Guide.html','Savannah-Sellers-Guide.html'],
         desc='Free Savannah real estate calculators: mortgage payment, seller net proceeds and closing costs, plus a relocation checklist, from John Blanton, Corcoran Austin Hill Realty.'),
    dict(f='Savannah-Real-Estate-FAQ.html', img='still-river', crumb='FAQ', eye='Answers · Savannah real estate · 2026', h1='Savannah real estate questions, answered',
         title='Savannah Real Estate FAQ | John Blanton',
         related=['Savannah-Buyers-Guide.html','Savannah-Sellers-Guide.html','Savannah-Property-Taxes.html','Savannah-Flood-Insurance-Guide.html']),
]

LIVE_HTML = '  <div class="section-divider"></div>\n\n  <!-- LIVE MLS CHARTS: ShowingTime+ InfoSparks embeds, refreshed nightly (js/live-charts.js) -->\n  <section class="live" id="live" aria-labelledby="liveTitle">\n    <div class="section-head">\n      <div class="section-eye">Live from the MLS · Updated nightly</div>\n      <h2 class="section-title" id="liveTitle">Chatham County, <em>month by month</em></h2>\n    </div>\n    <p class="live-intro">These charts pull straight from the Savannah Multi-List and refresh on their own every night. Pick a measure to see how it’s trending.</p>\n    <div class="live-tabs" role="tablist" aria-label="Market measures">\n      <button type="button" role="tab" id="liveTab-sale-price" aria-selected="true" aria-controls="livePanel" tabindex="0" data-id="tdveq-dbl" data-note="The average price of homes that closed each month.">Sale price</button>\n      <button type="button" role="tab" id="liveTab-price-sqft" aria-selected="false" aria-controls="livePanel" tabindex="-1" data-id="tdveK-5oC" data-note="The median sale price per square foot. Useful for comparing homes of different sizes.">Price per sq ft</button>\n      <button type="button" role="tab" id="liveTab-pct-original" aria-selected="false" aria-controls="livePanel" tabindex="-1" data-id="tdvey-f87" data-note="What sellers received compared with their first asking price. 100% is full price; lower usually means price cuts or negotiation.">% of original price</button>\n      <button type="button" role="tab" id="liveTab-days-on-market" aria-selected="false" aria-controls="livePanel" tabindex="-1" data-id="tdver-mW5" data-note="The average number of days homes spent on the market before selling.">Days on market</button>\n      <button type="button" role="tab" id="liveTab-homes-for-sale" aria-selected="false" aria-controls="livePanel" tabindex="-1" data-id="tdveX-pt2" data-note="How many homes were for sale each month. More homes for sale means more choice for buyers.">Homes for sale</button>\n      <button type="button" role="tab" id="liveTab-months-supply" aria-selected="false" aria-controls="livePanel" tabindex="-1" data-id="tdveD-L9d" data-note="How long the homes for sale would last at the recent pace of sales. Lower numbers favor sellers; higher numbers favor buyers.">Months of supply</button>\n      <button type="button" role="tab" id="liveTab-new-listings" aria-selected="false" aria-controls="livePanel" tabindex="-1" data-id="tdve3-Pgd" data-note="Homes newly put on the market each month.">New listings</button>\n      <button type="button" role="tab" id="liveTab-pending-sales" aria-selected="false" aria-controls="livePanel" tabindex="-1" data-id="tdves-lxI" data-note="Homes that went under contract each month, often the earliest sign of where closed sales are headed.">Pending sales</button>\n      <button type="button" role="tab" id="liveTab-closed-sales" aria-selected="false" aria-controls="livePanel" tabindex="-1" data-id="tdvez-v6I" data-note="Homes that finished closing each month.">Closed sales</button>\n    </div>\n    <div class="live-frame" id="livePanel" role="tabpanel" aria-labelledby="liveTab-sale-price">\n      <p class="live-wait">Loading live chart…</p>\n      <noscript><iframe src="https://sav.stats.showingtime.com/infoserv/s-v1/tdveq-dbl?w=800&amp;h=560" title="Sale price, Chatham County, month by month"></iframe></noscript>\n    </div>\n    <p class="live-note" id="liveNote" aria-live="polite"><b>Sale price. </b>The average price of homes that closed each month.</p>\n    <p class="live-src">Each point is one month of activity. Data from the Savannah Multi-List Corporation via ShowingTime+ InfoSparks, deemed reliable but not guaranteed.</p>\n  </section>\n\n'
LIVE_CSS = '.live{scroll-margin-top:calc(var(--hh) + 24px)}.live .section-title{margin:0}.live-intro{font-size:16px;line-height:1.6;color:var(--soft);max-width:44em;margin:0 0 20px}.live-tabs{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 16px}.live-tabs button{flex:none;min-height:42px;padding:0 16px;border:1px solid var(--line);border-radius:21px;background:transparent;color:var(--text);font:600 12px/1 var(--sans);letter-spacing:.08em;text-transform:uppercase;white-space:nowrap;cursor:pointer;transition:border-color .2s,background .2s,color .2s}.live-tabs button:hover{border-color:var(--accent)}.live-tabs button[aria-selected=true]{background:var(--accent);border-color:var(--accent);color:var(--ink)}.live-tabs button:focus-visible{outline:2px solid #fff;outline-offset:2px}.live-frame{position:relative;height:560px;background:#fff;border:1px solid var(--line);overflow:hidden}.live-frame iframe{position:relative;z-index:1;display:block;width:100%;height:100%;border:0;opacity:0;transition:opacity .35s}.live-frame iframe.on{opacity:1}.live-frame iframe[hidden]{display:none}.live-wait{position:absolute;inset:0;display:grid;place-items:center;margin:0;font:600 12px/1 var(--sans);letter-spacing:.14em;text-transform:uppercase;color:#6E6567}.live-frame noscript iframe{opacity:1}.live-note{font-size:15px;line-height:1.6;color:var(--soft);max-width:52em;margin:16px 0 6px;min-height:3.2em}.live-note b{color:var(--text);font-weight:600}.live-src{font-size:12px;line-height:1.5;color:var(--soft);opacity:.8;margin:0}@media(max-width:899px){.live-frame{height:420px}}@media(max-width:680px){.live-tabs{flex-wrap:nowrap;overflow-x:auto;-webkit-overflow-scrolling:touch;scrollbar-width:none;margin:0 -24px 14px;padding:0 24px 4px;-webkit-mask-image:linear-gradient(90deg,transparent 0,#000 20px,#000 calc(100% - 36px),transparent);mask-image:linear-gradient(90deg,transparent 0,#000 20px,#000 calc(100% - 36px),transparent)}.live-tabs::-webkit-scrollbar{display:none}.live-frame{margin:0 -24px;border-left:0;border-right:0}}'

RELATED_INFO = {
    'About-John-Blanton.html': ('About John', 'Savannah native, REALTOR® and finance background.'),
    'Recently-Sold.html': ('My sales and listings', 'All 16 closings, with dates and sides.'),
    'Home-Valuation.html': ('What’s my home worth?', 'A free, no-obligation estimate.'),
    'Savannah-Buyers-Guide.html': ('Buyer’s guide', 'Eight steps from pre-approval to closing.'),
    'Savannah-Sellers-Guide.html': ('Seller’s guide', 'Pricing, prep and Georgia closing costs.'),
    'Savannah-Buyers-Closing-Checklist.html': ('Buyer’s closing checklist', 'What to do after you get the keys.'),
    'Savannah-Sellers-Closing-Checklist.html': ('Seller’s closing checklist', 'What to wrap up before and after closing.'),
    'Savannah-Neighborhood-Guide.html': ('Neighborhood guide', '16 areas with a map and price ranges.'),
    'Savannah-Market-Overview.html': ('Market overview', 'Prices and days on market, updated weekly.'),
    'Savannah-Real-Estate-Tools.html': ('Calculators', 'Mortgage, net proceeds and closing costs.'),
    'Savannah-Real-Estate-FAQ.html': ('FAQ', 'Straight answers to common questions.'),
    'Savannah-Property-Taxes.html': ('Property taxes', '2026 rates, exemptions and deadlines.'),
    'Savannah-Flood-Insurance-Guide.html': ('Flood and insurance guide', 'Flood zones, new FEMA maps and premiums.'),
    'Moving-to-Savannah.html': ('Moving to Savannah', 'Where to live, costs and your first 30 days.'),
    'Search-Homes.html': ('Search homes', 'Every active listing in the MLS.'),
    'Book-a-Call.html': ('Book a call', 'Fifteen minutes, no pressure.'),
}
def related_html(files):
    items = ''.join(f'<li><a href="{url(f)}"><b>{RELATED_INFO[f][0]}</b><span>{RELATED_INFO[f][1]}</span></a></li>' for f in files)
    return f'<nav class="related" aria-labelledby="relTitle"><h2 id="relTitle">Keep reading</h2><ul>{items}</ul></nav>'

def hood_id(name): return 'hood-' + re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')

HEAD_SHARED = '''<meta name="theme-color" content="#1A1718">
<link rel="icon" href="img/favicon.ico" sizes="any">
<link rel="icon" type="image/png" sizes="96x96" href="img/jb-icon-96.png">
<link rel="apple-touch-icon" href="img/jb-icon-180.png">
<link rel="preload" href="fonts/caslon-400.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="fonts/franklin-300.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="css/site.css">
<script>document.documentElement.classList.add('js')</script>'''

def build(p):
    raw = open(SRC + p['f']).read()
    # page-specific class names that clash with the shared stylesheet
    if p['f'] == 'thank-you.html':
        raw = re.sub(r'\.btn\b', '.tbtn', raw)
        raw = re.sub(r'class="btn\b', 'class="tbtn', raw)
    if p['f'] == 'Savannah-Real-Estate-FAQ.html':
        raw = raw.replace('In the current Savannah market (13.5 months of supply as of May 2026), median days on market is 60 days.',
                          'In the current Savannah market (<span data-m="mos">5.2</span> months of supply as of <span data-m="month_year">December 2026</span>), homes average <span data-m="avg_dom">86</span> days on market (median <span data-m="med_dom">63</span>).')
    if p['f'] == 'Savannah-Market-Overview.html':
        raw = raw.replace('Corcoran Austin Hill Realty · September 2026', 'Corcoran Austin Hill Realty · November 2026')
        raw = raw.replace('  <div class="section-divider"></div>\n\n  <!-- PRICE DISTRIBUTION -->', LIVE_HTML + '  <div class="section-divider"></div>\n\n  <!-- PRICE DISTRIBUTION -->', 1)
        assert 'id="live"' in raw
    if p['f'] == 'Savannah-Sellers-Guide.html':
        raw = re.sub(r'\.skip\b(?!-)', '.skp', raw)
        raw = re.sub(r'class="skip"', 'class="skp"', raw)
        raw = raw.replace('Market data reflects conditions as of May 2026', 'Market data reflects conditions as of <span data-m="month_year">December 2026</span>')
    raw = market.fill(raw)   # 180-day figures from data/market.json
    soup = BeautifulSoup(raw, 'html.parser')
    head, body = soup.head, soup.body

    # variable definitions used by this page
    css_all = '\n'.join(st.string or '' for st in soup.find_all('style'))
    defs = {}
    for blk in re.findall(r':root\s*\{([^}]*)\}', css_all):
        for k, v in re.findall(r'(--[\w-]+)\s*:\s*([^;]+)', blk): defs[k] = v.strip()

    # ---- head
    for l in head.find_all('link'):
        href = l.get('href') or ''
        if 'fonts.g' in href or href in ('favicon.ico', 'jb-logo-96.png', 'jb-logo-180.png', 'jb-logo-512.png'): l.decompose()
    canon = soup.new_tag('link', rel='canonical', href=SITE_URL + url(p['f']))
    head.append(canon)
    for st in soup.find_all('style'):
        st.string = transform_css(st.string or '', defs)
    if head.title: head.title.string = p['title']
    desc = head.find('meta', attrs={'name': 'description'})
    if p.get('desc'):
        if not desc:
            desc = soup.new_tag('meta'); desc['name'] = 'description'; head.title.insert_after(desc)
        desc['content'] = p['desc']
    d_now = head.find('meta', attrs={'name': 'description'})
    og = f'''<meta property="og:type" content="website">
<meta property="og:site_name" content="John Blanton, Savannah REALTOR®">
<meta property="og:title" content="{p['title']}">
{f'<meta property="og:description" content="{d_now["content"]}">' if d_now else ''}
<meta property="og:url" content="{SITE_URL + url(p['f'])}">
<meta property="og:image" content="https://savannahga-realtor.com/img/og-image.jpg">
<meta name="twitter:card" content="summary_large_image">'''
    head.append(BeautifulSoup(og, 'html.parser'))
    first_style = head.find('style')
    frag = BeautifulSoup(HEAD_SHARED, 'html.parser')
    if first_style: first_style.insert_before(frag)
    else: head.append(frag)
    head.insert(0, Comment(' BUILD-2026-12-12-REDESIGN-v2-MOODY '))

    # ---- remove old chrome
    for btn in body.find_all('button', onclick=re.compile(r"index\.html")):
        bar = btn.find_parent('div')
        if bar and bar.parent is body: bar.decompose()
    for sel in ['div.back-bar', 'div.ribbon', 'div.copyright', 'div.site-header', 'div.site-hdr', 'div.site-footer', 'div.site-ftr']:
        for e in body.select(sel): e.decompose()
    for e in body.find_all('footer'): e.decompose()
    for d in body.find_all('div', style=re.compile(r'position:\s*fixed')):
        if d.find('a', href=re.compile('^tel:')): d.decompose()
    nav = body.find('nav')
    if nav:
        nav['class'] = (nav.get('class') or []) + ['pnav']
        for e in nav.select('.nav-logo'): e.decompose()

    # ---- page header
    old = body.select_one('div.hero') or body.select_one('div.cover')
    lede = p.get('lede')
    xtra = None
    if old is not None:
        sub = old.select_one('.hero-sub') or old.select_one('.cover-topics')
        if not lede and sub: lede = sub.get_text(' ', strip=True)
        if p.get('xtra'): xtra = old.select_one(p['xtra'])
        if xtra: xtra.extract()
    ph = BeautifulSoup(f'''<section class="phero" data-hero style="background-image:url(media/{p['img']}.jpg)"><div class="wrap">
<div class="crumb fx"><a href="index.html">Home</a><span aria-hidden="true">/</span><span>{p['crumb']}</span></div>
<p class="caps fx">{p['eye']}</p>
<h1 class="fx">{p['h1']}</h1>
{f'<p class="lede fx">{lede}</p>' if lede else ''}
</div></section>''', 'html.parser')
    if xtra:
        box = ph.new_tag('div', attrs={'class': 'xtra fx'}); box.append(xtra); ph.select_one('.wrap').append(box)
    if old is not None and not p.get('cover'):
        old.replace_with(ph)
    elif old is not None:  # checklist cover lives inside the .page wrapper
        page = old.find_parent('div', class_='page')
        old.decompose()
        (page or body.find('main')).insert_before(ph)
    else:
        (body.find('main') or body.contents[0]).insert_before(ph)

    # ---- inline styles and inline handlers
    for t in body.find_all(style=True):
        if 'phero' in (t.get('class') or []): continue
        t['style'] = transform_inline(t['style'], defs)
    for t in body.find_all(True):
        for attr in ('onmouseover', 'onmouseout', 'onclick', 'onfocus', 'onblur'):
            if t.has_attr(attr): t[attr] = transform_js(t[attr], defs)
    for sc in soup.find_all('script'):
        if sc.get('type') == 'application/ld+json' or not sc.string: continue
        sc.string = transform_js(sc.string, defs)

    strip_emoji(body)
    for t in body.find_all(string=re.compile('912-667-1129')):
        if t.parent and t.parent.name not in ('script', 'style'): t.replace_with(t.replace('912-667-1129', '912.667.1129'))
    if p['f'] == 'thank-you.html':
        card = body.select_one('div.card')
        if card:
            for sel in ['.icon', '.eyebrow', 'h1']:
                e = card.select_one(sel)
                if e: e.decompose()
    for img in body.find_all('img', src='john-blanton-headshot.png'):
        img['src'] = 'img/john-blanton-portrait.jpg'
    for tb in body.find_all('table'):
        if tb.parent and 'tscroll' in (tb.parent.get('class') or []): continue
        wrap = soup.new_tag('div', attrs={'class': 'tscroll'}); tb.wrap(wrap)

    # ---- real headings and anchors
    if p['f'] == 'Savannah-Real-Estate-FAQ.html':
        for q in body.select('button.faq-q'):
            h = soup.new_tag('h3', attrs={'class': 'faq-h'}); q.wrap(h)
    if p['f'] == 'Savannah-Neighborhood-Guide.html':
        for card in body.select('div.hood-card'):
            nm = card.select_one('div.card-name')
            if nm:
                card['id'] = hood_id(nm.get_text(strip=True)); nm.name = 'h3'
    if p.get('related'):
        rel = BeautifulSoup(related_html(p['related']), 'html.parser')
        main = body.find('main')
        if main: main.append(rel)
        else:
            box = soup.new_tag('div', attrs={'class': 'wrap related-wrap'}); box.append(rel); body.append(box)

    # ---- shared header, menu, footer
    hdr = HEADER
    cur = NAV_MATCH.get(p['f'])
    if cur: hdr = hdr.replace(f'class="l" href="{url(cur)}"', f'class="l" href="{url(cur)}" aria-current="page"')
    top = BeautifulSoup('<a class="skip" href="#main">Skip to content</a>\n' + SPRITE + '\n' + hdr + '\n' + MENU, 'html.parser')
    body.insert(0, top)
    main = body.find('main')
    if main and not main.get('id'): main['id'] = 'main'
    elif not main: ph_el = body.select_one('section.phero'); ph_el['id'] = 'main'
    tail = BeautifulSoup('\n' + FOOTER + '\n' + FCALL + '\n<script src="js/site.js"></script>\n', 'html.parser')
    body.append(tail)
    return soup

ACCENT = os.environ.get('ACCENT', '#C2E86A')            # labels, icons, rules, links
ACCENT_DEEP = os.environ.get('ACCENT_DEEP', '#55701F')  # accent backgrounds that carry white text
GTAG = '<!-- Google tag (gtag.js) -->\n<script async src="https://www.googletagmanager.com/gtag/js?id=G-37P4CJX8VV"></script>\n<script>\n  window.dataLayer = window.dataLayer || [];\n  function gtag(){dataLayer.push(arguments);}\n  gtag(\'js\', new Date());\n  gtag(\'config\', \'G-37P4CJX8VV\');\n</script>'

def add_gtag(html):
    """Google Analytics tag, first thing inside <head> on every page."""
    if 'G-37P4CJX8VV' in html: return html
    assert html.count('<head>') == 1
    return html.replace('<head>', '<head>\n' + GTAG + '\n', 1)

def accentize(html):
    # the color mapping writes the original gold values; swap in the chosen accent here
    r, g, b, _ = parse(ACCENT)
    html = html.replace('#D4A574', ACCENT.upper()).replace('#8C6A45', ACCENT_DEEP.upper())
    return re.sub(r'rgba\(212,165,116,', f'rgba({r},{g},{b},', html)

GMAPS_KEY = 'AIzaSyCTYVRiii6VWHXqjmAw4tw2R6bwU3SJOnE'   # browser key; restrict it to savannahga-realtor.com in Google Cloud
MAP_CSS_G = ".hm-g{position:absolute;width:24px;height:24px;margin:-12px 0 0 -12px;padding:0;border:0;background:none;cursor:pointer}.hm-gpop{position:absolute;transform:translate(-50%,calc(-100% - 20px));width:max-content;min-width:190px;max-width:260px;background:#1A1718;color:#EFE9E4;border:1px solid rgba(255,255,255,.13);border-radius:2px;padding:16px 36px 16px 20px;box-shadow:0 10px 30px rgba(0,0,0,.5);font-family:'Franklin',sans-serif;font-size:14px;line-height:1.5;cursor:auto;white-space:normal}.hm-gpop::after{content:'';position:absolute;left:50%;bottom:-7px;width:12px;height:12px;background:#1A1718;border-right:1px solid rgba(255,255,255,.13);border-bottom:1px solid rgba(255,255,255,.13);transform:translateX(-50%) rotate(45deg)}.hm-x{position:absolute;top:6px;right:6px;width:30px;height:30px;border:0;background:none;color:#B8AEA8;font-size:22px;line-height:1;cursor:pointer}.hm-x:hover{color:#FFFFFF}.hm-gpop .hm-zip,.hm-gpop .hm-price{margin:0 0 6px}"
MAP_HTML = """<section class="hmap" aria-labelledby="hmapTitle">
  <div class="hmap-head"><h2 id="hmapTitle">Neighborhood map</h2><p>Tap or click a pin for details, or use the filters above. Pin locations are approximate.</p></div>
  <div class="hmap-box"><div id="hoodMap" role="region" aria-label="Interactive map of Savannah neighborhoods" data-gkey="GMAPS_KEY_HERE" data-leaflet-js="js/leaflet.js" data-leaflet-css="css/leaflet.css"></div></div>
</section>
"""

def post(html, p):
    if p.get('css'): html = html.replace('</style>', p['css'] + '\n</style>', 1)
    html = html.replace('</style>', 'h3.faq-h{margin:0;font:inherit}h3.card-name{margin-top:0}.mkt-summary{font-family:\'Caslon\',serif;font-size:clamp(20px,1rem + .8vw,26px);line-height:1.45;color:#FFFFFF;max-width:40em;margin:0 0 14px}.mkt-byline{font-size:13px;letter-spacing:.04em;color:#B8AEA8;margin:0 0 44px}\n</style>', 1)
    if p.get('live'):
        html = html.replace('</style>', LIVE_CSS + '\n</style>', 1)
        html = html.replace('<script src="js/site.js"></script>', '<script src="js/site.js"></script>\n<script src="js/live-charts.js"></script>', 1)
    if p.get('map'):
        # interactive neighborhood map (Leaflet, self-hosted) above the card grid
        html = html.replace('</style>', MAP_CSS_G + '\n</style>', 1)
        html = html.replace('<div class="hood-grid" id="hoodGrid">', MAP_HTML.replace('GMAPS_KEY_HERE', GMAPS_KEY) + '<div class="hood-grid" id="hoodGrid">', 1)
        html = html.replace('<script src="js/site.js"></script>', '<script src="js/site.js"></script>\n<script src="js/hood-map.js"></script>', 1)
    # active toggle buttons: gold with dark text
    html = re.sub(r"(\w+)\.style\.background = '#131011'; \1\.style\.color = '#D4A574'", r"\1.style.background = '#D4A574'; \1.style.color = '#231F20'", html)
    # sticky in-page nav sits under the fixed header
    html = re.sub(r'(position\s*:\s*sticky\s*;\s*top\s*:\s*)\d+(?:px)?(?![\w.])', r'\1var(--hh)', html)
    return html

if __name__ == '__main__':
    only = sys.argv[1:]
    for p in PAGES:
        if only and p['f'] not in only: continue
        soup = build(p)
        html = post(str(soup), p)
        if not html.lstrip().lower().startswith('<!doctype'): html = '<!DOCTYPE html>\n' + html
        html = clean_links(add_gtag(accentize(html)))
        open(OUT + out_name(p['f']), 'w').write(html)
        print('built', p['f'], len(html))
