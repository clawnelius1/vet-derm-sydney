# vet-derm-sydney — project notes

Static restoration of the **9th World Congress of Veterinary Dermatology (WCVD9)**
conference site, planned for Sydney 20-24 October 2020 at the original
`vetdermsydney.com`. Live at **https://www.vetdermsydney.com/** (apex 301s to
www).

## Stack

- Astro 6 + Tailwind v4 (`@tailwindcss/vite`)
- Content is JSON-driven. `src/data/pages.json` is generated from the raw
  Wayback scrape and rendered with `set:html`.
- Sidebar navigation is JSON-driven too: `src/data/navigation.json`.

## Archive Source

The final real conference-era Wayback captures are in early February 2020.
The restored source window is pinned to **2020-02-05**:

```bash
https://web.archive.org/cdx/cdx?url=vetdermsydney.com&matchType=prefix&from=20170101&to=20200205
```

The CDX index returned no 200 HTML captures after February 2020 for
`vetdermsydney.com`; the final homepage capture used here is:

```text
20200203175342 http://www.vetdermsydney.com/
```

Raw files live in `archive-real/` and should be treated as reference material.

Original visual styling was sampled from the archived `style.css` capture:

```text
20200203175342 http://www.vetdermsydney.com/style.css
```

The restored shell uses its Roboto typography, congress blue/navy palette
(`#497fbd`, `#315a88`, `#2b4d75`), pale blue table striping, and orange accent
(`#da6039`) without restoring images, logos, sponsor material, or forms.

## Extractor

`scripts/extract-content.py` transforms the downloaded PHP pages into clean
entries in `src/data/pages.json`.

Key behaviours:

- Excludes sponsor/exhibitor pages and WAVD member-organisation pages.
- Removes images, scripts, forms, embedded media, email addresses, `mailto:`
  links, sponsor blocks, and WAVD references.
- Rewrites internal `.php` links to clean static routes.
- Keeps the historical registration, accommodation, program, travel, and venue
  material as archival content.

Run after changing content policy:

```bash
python3 scripts/extract-content.py
```

## Components

- `BaseLayout.astro` — html/head/body, archive banner, favicon links
- `PageLayout.astro` — masthead + sidebar + breadcrumb + article + footer
- `Masthead.astro` — text-only WCVD9 Sydney header
- `SideNav.astro` — `<details>`-based vertical nav
- `ArchiveBanner.astro` — amber read-only archive notice
- `Footer.astro` — title + Sydney dates + link to the WCVD7 Vancouver archive

## Deploy

Deployed to Cloudflare Pages project **`vetdermsydney`**. Build and deploy:

```bash
ASTRO_TELEMETRY_DISABLED=1 npm run build
CLOUDFLARE_API_KEY="$CLOUDFLARE_API_KEY" CLOUDFLARE_EMAIL="$CLOUDFLARE_EMAIL" \
  wrangler pages deploy dist --project-name=vetdermsydney \
  --branch=main --commit-dirty=true
```

Credentials are expected in `/workspace/.env`, as in the Vancouver project.

Latest verified setup:

- `https://www.vetdermsydney.com/` serves the Pages project with HTTP 200.
- `https://vetdermsydney.com/` redirects to `https://www.vetdermsydney.com/`.
- Redirect preserves path and query string, e.g.
  `https://vetdermsydney.com/abc?x=2` →
  `https://www.vetdermsydney.com/abc?x=2`.
- Footer links to **https://www.vetdermvancouver.com/**.

## DNS / Domain

- Zone `vetdermsydney.com` on Cloudflare nameservers `kaiser` / `ophelia`,
  zone ID `7e1684432d83d045b049586a2c5f7939`
- Two proxied CNAMEs: apex `@` and `www` → `vetdermsydney.pages.dev`
- `www.vetdermsydney.com` is attached as a Cloudflare Pages custom domain.
- Apex → www 301 redirect lives as a zone Ruleset in phase
  `http_request_dynamic_redirect`, preserving path + query string.

## Editorial Policy

The site is presented as a **read-only historical archive**:

- Amber archive banner on every page
- No images, sponsor logos, embedded photos, Flash, objects, or forms
- No email addresses or `mailto:` links
- No sponsor/exhibitor pages
- No WAVD references
- Defunct transactional calls to action are removed where practical
