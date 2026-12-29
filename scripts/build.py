"""Rebuild the whole site in site/ from src/ and data/market.json.

    python3 scripts/build.py

1. Fills the market figures into site/index.html (hand-edited, so it is filled in place) and points its
   links at the public addresses (/savannah-buyers-guide, not Savannah-Buyers-Guide.html).
2. Rebuilds the old pages (build_pages.py) and the new pages (build_new_pages.py).
3. Rewrites sitemap.xml with every page's public address; a page's lastmod changes only when its content did.
"""
import os, re, sys, subprocess, datetime, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import market
ROOT = market.ROOT; SITE = ROOT + 'site/'

# sitemap order; thank-you is left out on purpose (it's only shown after a form)
SITEMAP_PAGES = ['index.html', 'About-John-Blanton.html', 'Recently-Sold.html', 'Home-Valuation.html',
                 'Savannah-Buyers-Guide.html', 'Savannah-Sellers-Guide.html', 'Savannah-Buyers-Closing-Checklist.html',
                 'Savannah-Sellers-Closing-Checklist.html', 'Search-Homes.html', 'Moving-to-Savannah.html',
                 'Savannah-Neighborhood-Guide.html', 'Savannah-Market-Overview.html', 'Savannah-Real-Estate-Tools.html',
                 'Savannah-Real-Estate-FAQ.html', 'Savannah-Property-Taxes.html', 'Savannah-Flood-Insurance-Guide.html',
                 'Book-a-Call.html']

def digest():
    return {f: hashlib.sha256(open(SITE + f, 'rb').read()).hexdigest() for f in os.listdir(SITE) if f.endswith('.html')}

def write_sitemap(changed, B):
    today = datetime.date.today().isoformat()
    old = {}
    if os.path.exists(SITE + 'sitemap.xml'):
        for loc, lm in re.findall(r'<loc>([^<]+)</loc>\s*<lastmod>([^<]+)</lastmod>', open(SITE + 'sitemap.xml').read()):
            old[B.slug(loc.replace(B.SITE_URL, '').lstrip('/') or 'index.html')] = lm
    rows = []
    for f in SITEMAP_PAGES:
        s = B.slug(f)
        lm = today if B.out_name(f) in changed or s not in old else old[s]
        rows.append(f'  <url>\n    <loc>{B.SITE_URL}{B.url(f)}</loc>\n    <lastmod>{lm}</lastmod>\n  </url>')
    xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + '\n'.join(rows) + '\n</urlset>\n'
    open(SITE + 'sitemap.xml', 'w').write(xml)

def main():
    import build_pages as B
    before = digest()
    p = SITE + 'index.html'
    html = B.clean_links(market.fill(open(p).read()))
    open(p, 'w').write(html)
    for script in ('build_pages.py', 'build_new_pages.py'):
        subprocess.run([sys.executable, os.path.join(HERE, script)], check=True, stdout=subprocess.DEVNULL)
    after = digest()
    changed = sorted(f for f in after if before.get(f) != after[f])
    write_sitemap(set(changed), B)
    print('changed:', ', '.join(changed) if changed else 'nothing')
    return changed

if __name__ == '__main__':
    main()
