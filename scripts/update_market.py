"""Weekly market update: check new 180-day figures, save them, and rebuild the site.

    python3 scripts/update_market.py data/market-new.json [--force]

The new file has the same shape as data/market.json (see AUTOMATION.md). If any check fails, nothing is
changed and the script exits with status 1, listing the problems. --force skips only the
"changed too much since the last update" checks, for a change John has confirmed.

On success: the previous figures are kept in data/history/<as_of>.json, data/market.json is replaced, the site is
rebuilt (scripts/build.py), and a short old → new summary is printed for the commit message and for John.
"""
import json, os, sys, shutil, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import market, build

BANDS = [('Under $250K', 0, 250000), ('$250K – $350K', 250000, 350000), ('$350K – $450K', 350000, 450000),
         ('$450K – $600K', 450000, 600000), ('$600K – $800K', 600000, 800000), ('$800K+', 800000, None)]
NUMBERS = ['sold', 'active', 'pending', 'avg_price', 'med_price', 'avg_dom', 'med_dom',
           'avg_sqft', 'med_sqft', 'avg_ppsf', 'med_ppsf', 'sale_to_list']
RANGES = {  # plausible values for Savannah / Chatham County; anything outside means a mapping mistake
    'sold': (300, 10000), 'active': (100, 10000), 'pending': (0, 5000),
    'avg_price': (100000, 3000000), 'med_price': (80000, 2000000),
    'avg_dom': (5, 365), 'med_dom': (3, 365), 'avg_sqft': (800, 6000), 'med_sqft': (800, 6000),
    'avg_ppsf': (60, 1500), 'med_ppsf': (60, 1500), 'sale_to_list': (0.85, 1.10),
}
MAX_CHANGE = {'sold': .6, 'active': .6, 'pending': .8, 'avg_price': .3, 'med_price': .3, 'avg_dom': .8, 'med_dom': .8}

def check(new, old, force=False):
    errs = []
    for k in ['as_of', 'period_days', 'bands', 'types', 'beds_sfr', 'zips', 'mortgage'] + NUMBERS:
        if k not in new: errs.append(f'missing "{k}"')
    if errs: return errs
    try:
        day = datetime.date.fromisoformat(new['as_of'])
        if day <= datetime.date.fromisoformat(old['as_of']): errs.append(f"as_of {new['as_of']} is not newer than {old['as_of']}")
        if day > datetime.date.today(): errs.append(f"as_of {new['as_of']} is in the future")
    except ValueError:
        errs.append(f"as_of must be YYYY-MM-DD, got {new['as_of']!r}")
    if new['period_days'] != 180: errs.append('period_days must be 180')
    for k in NUMBERS:
        v = new[k]
        if not isinstance(v, (int, float)): errs.append(f'"{k}" must be a number'); continue
        lo, hi = RANGES[k]
        if not lo <= v <= hi: errs.append(f'"{k}" = {v} is outside the plausible range {lo}–{hi}')
    if errs: return errs
    if new['med_price'] > new['avg_price'] * 1.5: errs.append('median price is far above the average')
    if new['med_dom'] > new['avg_dom'] * 2: errs.append('median days on market is far above the average')
    # price ranges
    b = new['bands']
    if [(x.get('label'), x.get('min'), x.get('max')) for x in b] != BANDS:
        errs.append('bands must be the six standard price ranges, in order, with the same label/min/max')
    else:
        tot = sum(x['count'] for x in b)
        if abs(tot - new['sold']) > max(10, .05 * new['sold']):
            errs.append(f"price ranges add up to {tot}, but sold is {new['sold']}")
    # property types and bedrooms
    if set(new['types']) != {'Single Family', 'Townhouse', 'Condo'}: errs.append('types must have Single Family, Townhouse and Condo')
    elif sum(new['types'].values()) > new['sold'] * 1.02: errs.append('property types add up to more than sold')
    if set(new['beds_sfr']) - {'0', '1', '2', '3', '4', '5+'}: errs.append('beds_sfr keys must be 0, 1, 2, 3, 4 and 5+')
    elif not sum(new['beds_sfr'].values()): errs.append('beds_sfr is empty')
    elif abs(sum(new['beds_sfr'].values()) - new['types']['Single Family']) > max(10, .05 * new['types']['Single Family']):
        errs.append('bedroom counts should add up to the single-family count')
    # ZIPs
    shown = [z for z in market.AREAS if new['zips'].get(z, {}).get('sold', 0) >= market.MIN_ZIP_SALES]
    if len(shown) < 8: errs.append(f'only {len(shown)} of the {len(market.AREAS)} table ZIPs have {market.MIN_ZIP_SALES}+ sales')
    for z, v in new['zips'].items():
        if set(v) != {'sold', 'med_price', 'med_dom'}: errs.append(f'ZIP {z} must have sold, med_price and med_dom'); break
    # mortgage rates (Freddie Mac PMMS)
    mg, omg = new['mortgage'], old.get('mortgage', {})
    try:
        rd = datetime.date.fromisoformat(mg['as_of'])
        for k in ('rate_30y', 'rate_15y'):
            if not 2 <= mg[k] <= 12: errs.append(f'mortgage {k} = {mg[k]} is outside 2–12%')
        if not 0 <= (datetime.date.fromisoformat(new['as_of']) - rd).days <= 14:
            errs.append(f"mortgage rate date {mg['as_of']} should be within 14 days before as_of {new['as_of']}")
        if omg and abs(mg['rate_30y'] - omg['rate_30y']) > 1 and not force:
            errs.append(f"30-year rate moved {omg['rate_30y']} → {mg['rate_30y']}; confirm, then rerun with --force")
    except (KeyError, TypeError, ValueError) as e:
        errs.append(f'mortgage needs rate_30y, rate_15y and as_of (YYYY-MM-DD): {e!r}')
    # every value the pages use must be computable
    try:
        market.derive(new); market.blocks(new)
    except Exception as e:
        errs.append(f'could not compute page values: {e!r}')
    # big swings since last time
    if not force:
        for k, lim in MAX_CHANGE.items():
            a, c = old[k], new[k]
            if a and abs(c - a) / a > lim:
                errs.append(f'"{k}" changed {abs(c - a) / a:.0%} ({a} → {c}); confirm with John, then rerun with --force')
    return errs

def summary(old, new):
    o, n = market.derive(old), market.derive(new)
    rows = [('Average sale price', 'avg_price'), ('Median sale price', 'med_price'), ('Days on market (avg)', 'avg_dom'),
            ('Sale to list', 's2l'), ('Months of supply', 'mos'), ('Closed sales', 'sold'), ('Active listings', 'active'),
            ('Market', 'market'), ('30-year rate (Freddie Mac)', 'rate')]
    lines = [f"Market figures as of {n['date_long']} (last 180 days):"]
    lines += [f'- {label}: {o[k]} → {n[k]}' if o[k] != n[k] else f'- {label}: {n[k]} (no change)' for label, k in rows]
    return '\n'.join(lines)

def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    force = '--force' in sys.argv
    if len(args) != 1: sys.exit(__doc__)
    new = json.load(open(args[0])); old = market.load()
    errs = check(new, old, force)
    if errs:
        print('NOT UPDATED. Problems with the new figures:'); [print(' -', e) for e in errs]; sys.exit(1)
    os.makedirs(market.ROOT + 'data/history', exist_ok=True)
    shutil.copy(market.DATA, market.ROOT + f"data/history/{old['as_of']}.json")
    json.dump(new, open(market.DATA, 'w'), indent=1)
    changed = build.main()
    print(); print(summary(old, new))
    if args[0] != market.DATA and os.path.abspath(args[0]).startswith(market.ROOT + 'data/'):
        os.remove(args[0])   # the new figures now live in data/market.json

if __name__ == '__main__':
    main()
