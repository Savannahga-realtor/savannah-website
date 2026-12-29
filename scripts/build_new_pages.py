"""Build the new long-form pages (taxes, flood and insurance, moving to Savannah, book a call) in the shared design."""
import sys, os, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_pages as B

SRC = B.ROOT + 'src/new-pages/'
OUT = B.OUT

PAGES = [
    dict(f='Savannah-Property-Taxes.html', src='taxes.html', img='still-rooftops', crumb='Property taxes',
         eye='Chatham County · City of Savannah · 2026', h1='Chatham County and Savannah property taxes',
         lede='How your bill is figured, the 2026 rates for Chatham County and the City of Savannah, the exemptions that lower it, and the taxes you’ll see at closing.',
         title='Chatham County Property Taxes Explained | John Blanton',
         desc='2026 millage rates, a worked example on a $400,000 home, and how to file for homestead and Stephens-Day exemptions by April 1.', toc=True,
         related=['Savannah-Flood-Insurance-Guide.html','Savannah-Buyers-Guide.html','Savannah-Sellers-Guide.html','Savannah-Real-Estate-Tools.html','Savannah-Buyers-Closing-Checklist.html','Moving-to-Savannah.html']),
    dict(f='Savannah-Flood-Insurance-Guide.html', src='flood.html', img='still-harbor', crumb='Flood and insurance guide',
         eye='Flood zones · Insurance · Storm season', h1='Savannah flood zones and home insurance',
         lede='What buyers and sellers in Savannah should know about flood zones, the new FEMA maps, flood insurance, and storm deductibles, from an agent with a career in corporate risk management and insurance.',
         title='Savannah Flood Zones and Insurance Guide | John Blanton',
         desc='What FEMA’s November 2026 flood maps mean for Savannah homes, how flood and wind coverage work, and what to check before you make an offer.', toc=True,
         related=['Savannah-Property-Taxes.html','Savannah-Buyers-Guide.html','Savannah-Sellers-Guide.html','Savannah-Neighborhood-Guide.html','Savannah-Real-Estate-Tools.html','Moving-to-Savannah.html']),
    dict(f='Moving-to-Savannah.html', src='moving.html', img='still-skyline', crumb='Moving to Savannah',
         eye='Relocation guide · Savannah and Chatham County', h1='Moving to Savannah, Georgia',
         lede='Where to live, what it costs, where the jobs are, and what to take care of in your first 30 days, from a Savannah native who helps people relocate here.',
         title='Moving to Savannah, GA: A Native’s Guide | John Blanton',
         desc='Where to live, what it costs and what to do in your first 30 days in Savannah, from a native who helps out-of-state buyers purchase remotely.', toc=True),
    dict(f='Search-Homes.html', src='search.html', img='still-river', crumb='Search homes',
         eye='Live MLS search · Savannah and the coast', h1='Homes for sale in Savannah and Chatham County',
         lede='Every active listing in the Savannah-area MLS, from downtown to the islands, in one place.',
         title='Search Savannah Homes for Sale | John Blanton, REALTOR®',
         desc='Search every Savannah-area MLS listing by neighborhood, price and size, then ask John Blanton about flood zone, street and recent sales.'),
    dict(f='Book-a-Call.html', src='book.html', img='still-bridge', crumb='Book a call',
         eye='15 minutes · No pressure', h1='Book a call with John',
         lede='Buying, selling, or just curious? Pick a time that works for you.',
         title='Book a Call | John Blanton, Savannah REALTOR®',
         desc='Book a free 15-minute call with John Blanton about buying, selling or moving to Savannah. He confirms by text or email, usually the same day.'),
    dict(f='404.html', src='404.html', img='still-river', crumb='Page not found',
         eye='Error 404', h1='That page isn’t here',
         lede='The address may have a typo, or the page may have moved. These are the pages people look for most.',
         title='Page Not Found | John Blanton, Savannah REALTOR®',
         desc='This page could not be found on savannahga-realtor.com.', noindex=True),
]

TOC_JS = '''<script>
{
  const links = [...document.querySelectorAll('.g-toc a')];
  const map = new Map(links.map(a => [a.getAttribute('href').slice(1), a]));
  if ('IntersectionObserver' in window && links.length) {
    const io = new IntersectionObserver(es => es.forEach(e => {
      if (e.isIntersecting) { links.forEach(a => a.classList.remove('on')); const a = map.get(e.target.id); if (a) a.classList.add('on'); }
    }), { rootMargin: '-30% 0px -60% 0px' });
    map.forEach((a, id) => { const s = document.getElementById(id); if (s) io.observe(s); });
  }
}
</script>'''

def page(p):
    body = B.market.fill(open(SRC + p['src']).read())   # 180-day figures from data/market.json
    og_desc = p['desc'].replace('"', '&quot;')
    canon = '<meta name="robots" content="noindex">' if p.get('noindex') else '<link rel="canonical" href="' + B.SITE_URL + B.url(p['f']) + '">'
    head = f'''<!DOCTYPE html>
<html lang="en">
<head>
<!-- BUILD-2026-12-12-REDESIGN-v2-MOODY -->
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{p['title']}</title>
<meta name="description" content="{og_desc}">
{canon}
<meta property="og:type" content="website">
<meta property="og:site_name" content="John Blanton, Savannah REALTOR®">
<meta property="og:title" content="{p['title']}">
<meta property="og:description" content="{og_desc}">
<meta property="og:url" content="{B.SITE_URL + B.url(p['f'])}">
<meta property="og:image" content="https://savannahga-realtor.com/img/og-image.jpg">
<meta name="twitter:card" content="summary_large_image">
{B.HEAD_SHARED}
<link rel="stylesheet" href="css/guide.css">
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
{B.SPRITE}
{B.HEADER.replace('class="l" href="' + B.url(p['f']) + '"', 'class="l" href="' + B.url(p['f']) + '" aria-current="page"')}
{B.MENU}
<section class="phero" data-hero style="background-image:url(media/{p['img']}.jpg)"><div class="wrap">
<div class="crumb fx"><a href="index.html">Home</a><span aria-hidden="true">/</span><span>{p['crumb']}</span></div>
<p class="caps fx">{p['eye']}</p>
<h1 class="fx">{p['h1']}</h1>
<p class="lede fx">{p['lede']}</p>
</div></section>
<main id="main">
{body}
{('<div class="wrap related-wrap">' + B.related_html(p['related']) + '</div>') if p.get('related') else ''}
</main>
{B.FOOTER}
{B.FCALL}
<script src="js/site.js"></script>
{TOC_JS if p.get('toc') else ''}
</body>
</html>
'''
    html = B.clean_links(B.add_gtag(head))
    if p.get('noindex'):   # served at any missing address, so every local path must start at the site root
        html = re.sub(r'((?:src|href)=")(?!https?:|/|#|mailto:|tel:|data:)', r'\1/', html)
        html = html.replace('url(media/', 'url(/media/')
    open(OUT + B.out_name(p['f']), 'w').write(html)
    print('built', p['f'], len(head))

if __name__ == '__main__':
    for p in PAGES: page(p)
