# savannahga-realtor.com

John Blanton's real estate website (Corcoran Austin Hill Realty, Savannah, GA). Static HTML on Netlify, deployed automatically from `main`. Netlify publishes `site/`.

- Read `README.md` for the layout and `AUTOMATION.md` for the weekly market-figure update.
- Never edit market figures in `site/` by hand: change `data/market.json` and run `python3 scripts/build.py`.
- After editing a source page or `site/index.html`'s header, menu or footer, run `python3 scripts/build.py`. The inner pages copy the shared header, menu and footer from `site/index.html`.
- Copy and data must stay fair-housing compliant: describe homes, places, parks and commutes, never who lives somewhere or who an area suits. No "safe/safest", "family-friendly", "great for families", "quiet", "young professionals", "students", school rankings ("top-rated", "#1", "best schools"), or "ideal for…" buyer types.
- Every page carries the GA4 tag (G-37P4CJX8VV); pages built by the scripts get it automatically.
- Keep this GitHub repo public. John's Netlify plan is free, and on a private repo it blocks every build from a commit not authored by John ("Build blocked: Unrecognized Git contributor"). All of Dec 26–28's pushes were blocked until the repo went public on Dec 28, 2026. Never commit passwords, tokens, client details or MLS listing records here; the repo is visible to anyone. The Google Maps key is locked to savannahga-realtor.com and www.savannahga-realtor.com, Maps JavaScript API only.
- Page addresses: Netlify lowercases paths and drops .html, so pages are saved as lowercase files (site/savannah-buyers-guide.html) and every link, canonical tag, og:url and sitemap entry uses the public address (/savannah-buyers-guide). `clean_links()` in build_pages.py rewrites links at build time; sources may keep their old file names. site/_redirects sends the old .html addresses there with 301s.
