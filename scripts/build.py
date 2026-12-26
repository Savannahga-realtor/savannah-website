"""Rebuild the whole site in site/ from src/ and data/market.json.

    python3 scripts/build.py

1. Fills the market figures into site/index.html (hand-edited, so it is filled in place).
2. Rebuilds the old pages (build_pages.py) and the new pages (build_new_pages.py).
3. Updates the sitemap dates of pages whose content changed.
"""
import os, re, sys, subprocess, datetime, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import market
ROOT = market.ROOT; SITE = ROOT + 'site/'

def digest():
    return {f: hashlib.sha256(open(SITE + f, 'rb').read()).hexdigest() for f in os.listdir(SITE) if f.endswith('.html')}

def main():
    before = digest()
    p = SITE + 'index.html'
    html = market.fill(open(p).read())
    open(p, 'w').write(html)
    for script in ('build_pages.py', 'build_new_pages.py'):
        subprocess.run([sys.executable, os.path.join(HERE, script)], check=True, stdout=subprocess.DEVNULL)
    after = digest()
    changed = sorted(f for f in after if before.get(f) != after[f])
    if changed:
        today = datetime.date.today().isoformat()
        sm = open(SITE + 'sitemap.xml').read()
        for f in changed:
            loc = 'https://savannahga-realtor.com/' + ('' if f == 'index.html' else f)
            for cand in {loc, 'https://savannahga-realtor.com/' + f}:
                sm = re.sub(r'(<loc>' + re.escape(cand) + r'</loc>\s*<lastmod>)[^<]+', r'\g<1>' + today, sm)
        open(SITE + 'sitemap.xml', 'w').write(sm)
    print('changed:', ', '.join(changed) if changed else 'nothing')
    return changed

if __name__ == '__main__':
    main()
