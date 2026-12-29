# savannahga-realtor.com

The website of John Blanton, REALTOR®, Corcoran Austin Hill Realty, Savannah, GA.

- `site/` is the finished website, with lowercase page files served at clean addresses (e.g. /savannah-buyers-guide). Netlify publishes this folder on every push to `main` (see `netlify.toml`).
- `src/old-pages/` and `src/new-pages/` are the page sources. `site/index.html` is edited by hand.
- `scripts/` builds the pages: `python3 scripts/build.py` rebuilds everything in `site/`.
- `data/market.json` holds the 180-day market figures shown across the site (see `AUTOMATION.md`).
