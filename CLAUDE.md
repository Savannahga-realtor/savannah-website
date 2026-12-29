# savannahga-realtor.com

John Blanton's real estate website (Corcoran Austin Hill Realty, Savannah, GA). Static HTML on Netlify, deployed automatically from `main`. Netlify publishes `site/`.

- Read `README.md` for the layout and `AUTOMATION.md` for the weekly market-figure update.
- Never edit market figures in `site/` by hand: change `data/market.json` and run `python3 scripts/build.py`.
- After editing a source page or `site/index.html`'s header, menu or footer, run `python3 scripts/build.py`. The inner pages copy the shared header, menu and footer from `site/index.html`.
- Copy and data must stay fair-housing compliant: describe homes, places, parks and commutes, never who lives somewhere or who an area suits. No "safe/safest", "family-friendly", "great for families", "quiet", "young professionals", "students", school rankings ("top-rated", "#1", "best schools"), or "ideal for…" buyer types.
- Every page carries the GA4 tag (G-37P4CJX8VV); pages built by the scripts get it automatically.
- Page addresses: Netlify lowercases paths and drops .html, so pages are saved as lowercase files (site/savannah-buyers-guide.html) and every link, canonical tag, og:url and sitemap entry uses the public address (/savannah-buyers-guide). `clean_links()` in build_pages.py rewrites links at build time; sources may keep their old file names. site/_redirects sends the old .html addresses there with 301s.
