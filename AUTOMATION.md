# Weekly market update

Every Monday morning, a scheduled task refreshes the 180-day market figures on savannahga-realtor.com. It pulls the figures from John's MLS connection (SourceRE), saves them in `data/market.json`, rebuilds the pages that show them, and pushes to `main`. Netlify then publishes the site on its own.

The live charts on the Market overview page are separate: they come from ShowingTime+ InfoSparks and refresh themselves nightly.

## Where the figures appear

`scripts/market.py` fills every figure on these pages:

- home page
- Market overview
- buyer's guide
- seller's guide
- FAQ
- Moving to Savannah

Pages mark figures with `<span data-m="KEY">` and generated blocks with `<!--m:NAME-->`. Never edit numbers in `site/` by hand: change `data/market.json` and run `python3 scripts/build.py`.

Rules the pages follow:

- Months of supply = active listings ÷ (closed sales ÷ 6).
- The market label depends on months of supply:
  - under 4: seller's market
  - 4 to 7: balanced
  - over 7: buyer's market
- A few sentences change with that label. They are in `TEXT` in `scripts/market.py`.
- ZIP table signals:
  - Active: the ZIP with the most sales
  - Value: the lowest median price
  - Fast: a median of 55 days or less
  - Slower: a median of 80 days or more
  - Steady: everything else
- Only the 13 ZIPs in `AREAS` with 10 or more sales are shown in the ZIP table.

## Steps for each weekly run

Work in a clone of `Savannahga-realtor/savannah-website`. Run `pip install beautifulsoup4` if it's missing.

### 1. Period and scope

- `end` = yesterday, `start` = `end` − 179 days, both YYYY-MM-DD. That covers 180 days, inclusive.
- Every call uses `countyOrParish: "Chatham"` **and** `stateOrProvince: "GA"`. Without the state, the MLS also matches Chatham County, North Carolina (273xx ZIPs).
- Every sale call uses `propertyType: "Residential"`.

### 2. MLS calls

Use only the SourceRE tools below, and keep only the totals they return. Never save listing rows or addresses to the repo, a file or anywhere else: the site shows market statistics only. Each run makes 10 calls.

| # | Tool and arguments | Gives |
|---|---|---|
| A | `property_search_data`: statuses `["Closed"]`, soldAfter start, soldBefore end, groupBy `["postalCode"]`, limit 200 | `data.overall`: sold, average/median close price, average list price, average/median days on market, average/median living area, average/median price per sq ft. `data.groups`: per ZIP, count, median close price, median days on market (skip the group with an empty ZIP) |
| B | Same as A with groupBy `["propertySubType"]` | counts for Single Family Residence, Townhouse, Condominium |
| C | Same as A with propertySubType `"Single Family Residence"`, groupBy `["bedroomsTotal"]` | single-family sales by bedrooms |
| E1–E6 | Same as A with groupBy `["propertyType"]`, once per price range (bounds are inclusive): maxPrice 249999 · 250000–349999 · 350000–449999 · 450000–599999 · 600000–799999 · minPrice 800000 | the total count in each range |
| F | `property_search_data`: statuses `["Active","Active Under Contract","Pending"]`, propertyType `"Residential"`, countyOrParish `"Chatham"`, stateOrProvince `"GA"`, groupBy `["standardStatus"]` | active = Active. pending = Active Under Contract + Pending |

If a result has `summary.complete` false or `diagnostics.truncated` true, stop and tell John instead of publishing. The notes about sold-date windows costing several upstream requests are normal.

All of A, B, C and E1–E6 use the same filters: statuses `["Closed"]`, soldAfter, soldBefore, propertyType `"Residential"`, countyOrParish `"Chatham"`, stateOrProvince `"GA"`. For E1–E6, read `summary.matchCount`; the price filter applies to the close price on a closed-only search.

There is no call for sale-to-list: it is A's mean close price ÷ A's mean list price (total sale prices ÷ total list prices). `real_estate_performance` has no state filter, so don't use it.

### 2b. Mortgage rates (Freddie Mac)

Look up Freddie Mac's latest Primary Mortgage Market Survey (PMMS). It is published on Thursdays at freddiemac.com/pmms, and its press releases appear on GlobeNewswire. Use WebSearch or WebFetch; the shell can't reach these sites. Take the **30-year and 15-year fixed averages** and the survey's **"as of" date**. Use only Freddie Mac's own figures, never a lender's or a news site's estimate. The pages show these as national averages, on the home page, in the buyer's guide, and as the calculators' starting rate.

### 3. Write the figures to `data/market-new.json`

Use exactly this shape. Use the close price for every price, and the close-price figure for price per sq ft.

```json
{
 "as_of": "<end>",
 "period_days": 180,
 "scope": "Closed residential sales in Chatham County, Savannah Multi-List, via SourceRE",
 "source": "mls",
 "sold": <A overall count>,
 "active": <F Active>,
 "pending": <F Active Under Contract + Pending>,
 "avg_price": <A mean close price>,
 "med_price": <A median close price>,
 "avg_dom": <A mean days on market>,
 "med_dom": <A median days on market>,
 "avg_sqft": <A mean living area>,
 "med_sqft": <A median living area>,
 "avg_ppsf": <A mean price per sq ft>,
 "med_ppsf": <A median price per sq ft>,
 "sale_to_list": <A mean close price ÷ A mean list price, 4 decimals, e.g. 0.9699>,
 "bands": [
  {"label": "Under $250K", "min": 0, "max": 250000, "count": <E1>},
  {"label": "$250K – $350K", "min": 250000, "max": 350000, "count": <E2>},
  {"label": "$350K – $450K", "min": 350000, "max": 450000, "count": <E3>},
  {"label": "$450K – $600K", "min": 450000, "max": 600000, "count": <E4>},
  {"label": "$600K – $800K", "min": 600000, "max": 800000, "count": <E5>},
  {"label": "$800K+", "min": 800000, "max": null, "count": <E6>}
 ],
 "types": {"Single Family": <B>, "Townhouse": <B>, "Condo": <B Condominium>},
 "beds_sfr": {"0": <C>, "1": <C>, "2": <C>, "3": <C>, "4": <C>, "5+": <C: every bedroomsTotal of 5 or more, summed, including obvious typos like 33>},
 "zips": {"31419": {"sold": <A group count>, "med_price": <A group median close>, "med_dom": <A group median DOM>}, "…": "one entry per five-digit ZIP in A's groups"},
 "mortgage": {"rate_30y": <e.g. 7.21>, "rate_15y": <e.g. 6.59>, "as_of": "<PMMS date, YYYY-MM-DD>", "source": "Freddie Mac Primary Mortgage Market Survey"}
}
```

Keep the numbers as the tools return them. Don't round; the pages do the rounding. Copy the band labels exactly, including the spaces around "–".

### 4. Check and build

Run `python3 scripts/update_market.py data/market-new.json`.

It checks the figures for:

- missing fields
- implausible values
- price ranges that don't add up
- jumps of more than 30% in price or 60% in sales or listings since the last update
- a mortgage rate outside 2–12%, a survey date more than 14 days before `as_of`, or a move of more than 1 point

If anything fails, it changes nothing and exits with status 1. If it passes, it:

- keeps the previous figures in `data/history/`
- rebuilds the pages and updates the sitemap dates
- prints an old → new summary

### 5. Publish or report

**If it passed:**

1. Commit everything as `Market figures through <Month D, YYYY>`, with the summary in the commit body.
2. Push to `main`. Netlify deploys on its own.
3. Send John the summary in two or three plain sentences: the date, average and median price, days on market, months of supply, and the market label.

**If it failed, or a SourceRE call was refused:**

- Push nothing.
- Tell John in plain words what happened. For example: the MLS connection's monthly request limit was reached, with the date it resets; or which figure looked wrong.
- Use `--force` only when John has confirmed that a large change is real.

## Run log

- Dec 28, 2026: mortgage rates added to the weekly update (7.21% / 6.59%, Freddie Mac, Dec 24). Fair-housing wording fixed across the neighborhood guide, buyer's guide, Tools, FAQ and seller's guide.
- Dec 28, 2026: first run straight from the MLS, done by hand in chat (figures through Dec 27). 1,932 sales; all checks passed. Lessons now built into the steps above: add the Georgia filter, compute sale-to-list from call A, and skip the empty-ZIP group.
