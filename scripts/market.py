"""Market figures for savannahga-realtor.com, all driven by data/market.json.

Pages carry two kinds of markers, in their sources and in the built HTML:
  <span data-m="KEY">…</span>          one value or phrase, e.g. data-m="avg_price" → $472,496
  <!--m:BLOCK-->…<!--/m:BLOCK-->      a generated block, e.g. the price-range bars or the ZIP table rows
fill(html) replaces what is inside every marker with the current figures, so it can run any number of
times. The build calls it on each source page before re-skinning, and on index.html in place.
"""
import json, math, os, re, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
DATA = ROOT + 'data/market.json'

# ZIPs shown in the Market overview table: full area name, and a short name used in sentences
AREAS = {
    '31419': ('Southside (Windsor Forest, Georgetown, Coffee Bluff)', 'the Southside'),
    '31322': ('Pooler', 'Pooler'),
    '31405': ('Ardsley Park, Baldwin Park, Midtown', 'Ardsley Park and Midtown'),
    '31407': ('Port Wentworth', 'Port Wentworth'),
    '31302': ('Bloomingdale', 'Bloomingdale'),
    '31406': ('Sandfly, Isle of Hope, South Savannah', 'Sandfly/Isle of Hope'),
    '31410': ('Wilmington Island', 'Wilmington Island'),
    '31404': ('Parkside, Live Oak, Midtown East', 'Parkside and Live Oak'),
    '31401': ('Historic District, Victorian, Starland', 'the Historic District'),
    '31411': ('Skidaway Island', 'Skidaway Island'),
    '31328': ('Tybee Island', 'Tybee Island'),
    '31415': ('West Savannah', 'West Savannah'),
    '31408': ('Garden City', 'Garden City'),
}
MIN_ZIP_SALES = 10          # ZIPs with fewer sales are left out of the table

# months of supply → market label. Under 4 = seller's market, 4 to 7 = balanced, over 7 = buyer's market
def market_kind(mos):
    return 'seller' if mos < 4 else ('buyer' if mos > 7 else 'balanced')

LABEL = {'seller': "seller’s market", 'balanced': 'balanced market', 'buyer': "buyer’s market"}
TITLE = {'seller': "Seller’s Market", 'balanced': 'Balanced Market', 'buyer': "Buyer’s Market"}

# sentences that change with the market label
TEXT = {
    'quote_end': {
        'seller': 'Well-prepared homes are drawing quick interest, so buyers should be ready to move.',
        'balanced': 'Well-prepared, correctly priced homes are still selling briskly, while overpriced listings sit.',
        'buyer': 'Buyers have choices, so condition and pricing decide which homes sell.',
    },
    'buy1_title': {
        'seller': 'A competitive market',
        'balanced': 'A balanced, workable market',
        'buyer': 'Buyers have the upper hand',
    },
    'buy1_text': {
        'seller': 'With about {mos} months of supply, good homes draw quick interest. Get pre-approved and be ready to act when the right home comes along.',
        'balanced': 'About {mos} months of supply gives buyers real leverage. You have room to negotiate on price, repairs, and closing costs without the pressure of frantic bidding wars.',
        'buyer': 'About {mos} months of supply means plenty of choice and real room to negotiate on price, repairs, and closing costs.',
    },
    'moving_market': {
        'seller': 'it’s a seller’s market, so well-priced homes move quickly',
        'balanced': 'it’s a balanced market, so buyers have room to negotiate',
        'buyer': 'it’s a buyer’s market, so buyers have choices and room to negotiate',
    },
    'sellers_table': {
        'seller': 'Buyers are competing for homes. Price it right and prepare it well, and you can expect strong interest.',
        'balanced': 'Buyers have options — your home must stand out on price, condition, and presentation to compete effectively.',
        'buyer': 'Buyers have plenty of choices — your home must stand out on price, condition, and presentation to sell.',
    },
    'buyers_overview': {
        'seller': "Savannah's housing market favors sellers right now: inventory is tight and homes are selling at roughly {s2l} of list price, so prepared, pre-approved buyers have the edge.",
        'balanced': "After years of frenzied bidding wars and rapid appreciation, Savannah's housing market has reached a welcome equilibrium: steady inventory, steady demand, and homes selling at roughly {s2l} of list price. That's real opportunity for prepared buyers who no longer have to waive every contingency to compete.",
        'buyer': "Savannah's housing market favors buyers right now: inventory is plentiful and homes are selling at roughly {s2l} of list price, giving prepared buyers real room to negotiate.",
    },
    'sellers_intro': {
        'seller': 'Demand is strong, but buyers are still price-sensitive.',
        'balanced': 'The days of putting a sign in the yard and fielding multiple offers over asking are behind us.',
        'buyer': 'Buyers have plenty of choices right now, so every listing has to earn its showings.',
    },
    'faq_contingency': {
        'seller': 'In today’s seller’s market, some buyers waive the appraisal contingency to compete. I rarely recommend waiving inspection or financing.',
        'balanced': 'In today’s balanced market, you can typically include all three. In a hot seller’s market, some buyers waive the appraisal contingency to compete.',
        'buyer': 'In today’s buyer’s market, you can typically include all three. In a hot seller’s market, some buyers waive the appraisal contingency to compete.',
    },
    'buyers_offer': {
        'seller': 'In a seller’s market, strong offers at or near list price are common for well-priced homes.',
        'balanced': 'In a balanced market, initial offers near or slightly below list price are reasonable.',
        'buyer': 'In a buyer’s market, initial offers below list price are often reasonable.',
    },
}

def load(path=None):
    return json.load(open(path or DATA))

def r(x): return int(math.floor(x + 0.5))
def money(x): return f'${r(x):,}'
def money_k(x): return f'${r(x / 1000):,}K'
def num(x): return f'{r(x):,}'
def pct(n, t): return f'{r(100 * n / t)}%' if t else '0%'
def cap(s): return s[:1].upper() + s[1:]

def joinand(xs):
    return xs[0] if len(xs) == 1 else (' and '.join(xs) if len(xs) == 2 else ', '.join(xs[:-1]) + ', and ' + xs[-1])

def band_range(bands, i, j):
    lo, hi = bands[i]['min'], bands[j]['max']
    k = lambda v: money_k(v)
    if not lo: return f'Under {k(hi)}'
    if hi is None: return f'{k(lo)}+'
    return f'{k(lo)}–{k(hi)}'

def derive(M):
    """Every value and phrase the pages use, as display strings."""
    months = M['period_days'] / 30
    mos = round(M['active'] / (M['sold'] / months), 1)
    kind = market_kind(mos)
    day = datetime.date.fromisoformat(M['as_of'])
    V = {
        'sold': num(M['sold']), 'active': num(M['active']), 'pending': num(M['pending']),
        'avg_price': money(M['avg_price']), 'med_price': money(M['med_price']),
        'avg_price_k': money_k(M['avg_price']), 'med_price_k': money_k(M['med_price']),
        'avg_dom': num(M['avg_dom']), 'med_dom': num(M['med_dom']),
        'avg_sqft': num(M['avg_sqft']), 'med_sqft': num(M['med_sqft']),
        'avg_ppsf': money(M['avg_ppsf']), 'med_ppsf': money(M['med_ppsf']),
        's2l': f"{M['sale_to_list'] * 100:.1f}%",
        'mos': f'{mos:.1f}', 'period': str(M['period_days']),
        'date_long': f'{day:%B} {day.day}, {day.year}', 'month_year': f'{day:%B %Y}',
        'market': LABEL[kind], 'market_title': TITLE[kind], 'Market': cap(LABEL[kind]),
    }
    for key, variants in TEXT.items():
        V[key] = variants[kind].format(**V)

    # sweet spot: the two neighboring price ranges with the most sales
    b = M['bands']
    best = max(range(len(b) - 1), key=lambda i: b[i]['count'] + b[i + 1]['count'])
    V['sweet_range'] = band_range(b, best, best + 1)
    V['sweet_pct'] = pct(b[best]['count'] + b[best + 1]['count'], M['sold'])

    # bedrooms (single-family)
    beds = M['beds_sfr']; tot = sum(beds.values())
    top = max(['2', '3', '4', '5+'], key=lambda k: beds.get(k, 0))
    V['beds_top'] = top
    V['beds_top_pct'] = pct(beds.get(top, 0), tot)

    for z, v in M['zips'].items():
        V['zip_' + z] = money(v['med_price'])
        V['zipk_' + z] = money_k(v['med_price'])
        V['zipdom_' + z] = num(v['med_dom'])

    # mortgage rates (Freddie Mac PMMS, national weekly averages)
    mg = M['mortgage']; rd = datetime.date.fromisoformat(mg['as_of'])
    V['rate'] = f"{mg['rate_30y']:.2f}%"
    V['rate15'] = f"{mg['rate_15y']:.2f}%"
    V['rate_val'] = f"{mg['rate_30y']:.2f}"
    V['rate_date'] = f'{rd:%B} {rd.day}, {rd.year}'
    V['rate_date_short'] = f'{rd:%b} {rd.day}, {rd.year}'

    # ZIPs
    Z = zip_rows(M)
    if Z:
        vol = Z[0]
        hi = max(Z, key=lambda z: z['med_price'])
        fast = sorted(Z, key=lambda z: (z['med_dom'], -z['sold']))
        slow = max(Z, key=lambda z: (z['med_dom'], z['sold']))
        V['zip_intro'] = (f"{cap(vol['short'])} ({vol['zip']}) led the market in volume with {num(vol['sold'])} closed sales, "
                          f"while {hi['short']} ({hi['zip']}) had the highest median price at {money(hi['med_price'])} "
                          f"and sold in a median of {num(hi['med_dom'])} days. {cap(fast[0]['short'])} ({fast[0]['zip']}) "
                          f"moved fastest at {num(fast[0]['med_dom'])} days, and {slow['short']} ({slow['zip']}) saw the longest "
                          f"median days on market at {num(slow['med_dom'])} days.")
        f3 = fast[:3]
        V['fast_zips'] = ', '.join(z['zip'] for z in f3)
        V['fast_names'] = joinand([z['short'].replace('the ', '', 1) if i else cap(z['short']) for i, z in enumerate(f3)])
        lo, hi_d = f3[0]['med_dom'], f3[-1]['med_dom']
        V['fast_range'] = f'{num(lo)}–{num(hi_d)}' if r(lo) != r(hi_d) else num(lo)
        V['fast_cmp'] = 'well below' if hi_d < M['med_dom'] else 'compared with'
        V['dom_spread'] = (f"from {num(fast[0]['med_dom'])} days in {fast[0]['short']} ({fast[0]['zip']}) "
                           f"to {num(slow['med_dom'])} days in {slow['short']} ({slow['zip']})")
    return V

def zip_rows(M):
    rows = []
    for z, v in M['zips'].items():
        if z in AREAS and v['sold'] >= MIN_ZIP_SALES:
            rows.append(dict(zip=z, name=AREAS[z][0], short=AREAS[z][1], **v))
    rows.sort(key=lambda x: -x['sold'])
    if rows:
        top = rows[0]['zip']; low = min(rows, key=lambda x: x['med_price'])['zip']
        for x in rows:
            if x['zip'] == top: x['signal'], x['badge'] = 'Active', 'badge-up'
            elif x['zip'] == low: x['signal'], x['badge'] = 'Value', 'badge-neutral'
            elif x['med_dom'] <= 55: x['signal'], x['badge'] = 'Fast', 'badge-up'
            elif x['med_dom'] >= 80: x['signal'], x['badge'] = 'Slower', 'badge-neutral'
            else: x['signal'], x['badge'] = 'Steady', 'badge-neutral'
    return rows

# ---------------------------------------------------------------- blocks (written in the old pages' source markup)
def bar_rows(items, total, indent='      '):
    mx = max(n for _, n in items) or 1
    out = []
    for label, n in items:
        w = r(100 * n / mx)
        color = '#1E5480' if n == mx else '#1A3A5C'
        out.append(f'''{indent}<div class="bar-row">
{indent}  <div class="bar-label">{label}</div>
{indent}  <div class="bar-track"><div class="bar-fill" style="width:{w}%;background:{color}"><span class="bar-count">{num(n)}</span></div></div>
{indent}  <div class="bar-val">{pct(n, total)}</div>
{indent}</div>''')
    return '\n' + '\n'.join(out) + '\n' + indent

def blocks(M):
    beds = M['beds_sfr']; btot = sum(beds.values())
    zr = '\n'.join(f'''        <tr><td><strong>{x['zip']}</strong></td><td>{x['name']}</td><td>{num(x['sold'])}</td><td class="td-price">{money(x['med_price'])}</td><td class="td-dom">{num(x['med_dom'])} days</td><td><span class="stat-badge {x['badge']}">{x['signal']}</span></td></tr>'''
                   for x in zip_rows(M))
    return {
        'bands': bar_rows([(b['label'], b['count']) for b in M['bands']], M['sold']),
        'types': bar_rows(list(M['types'].items()), M['sold']),
        'beds': bar_rows([(f'{k} bedroom', beds.get(k, 0)) for k in ['2', '3', '4', '5+']], btot, '        '),
        'zip_rows': '\n' + zr + '\n      ',
    }

# ---------------------------------------------------------------- fill
SPAN = re.compile(r'(<span data-m="([\w]+)"[^>]*>)(.*?)(</span>)', re.S)
ATTR = re.compile(r'(value=")([^"]*)("\s+data-mv="([\w]+)")')   # <input value="7.21" data-mv="rate_val">
BLOCK = re.compile(r'(<!--m:([\w]+)-->)(.*?)(<!--/m:\2-->)', re.S)

def fill(html, M=None):
    M = M or load()
    V, B = derive(M), blocks(M)
    def sp(m):
        k = m.group(2)
        if k not in V: raise KeyError(f'unknown market value "{k}"')
        return m.group(1) + V[k] + m.group(4)
    def bl(m):
        k = m.group(2)
        if k not in B: raise KeyError(f'unknown market block "{k}"')
        return m.group(1) + B[k] + m.group(4)
    def at(m):
        k = m.group(4)
        if k not in V: raise KeyError(f'unknown market value "{k}"')
        return m.group(1) + V[k] + m.group(3)
    return ATTR.sub(at, BLOCK.sub(bl, SPAN.sub(sp, html)))

if __name__ == '__main__':
    M = load()
    for k, v in derive(M).items(): print(f'{k:16} {v}')
