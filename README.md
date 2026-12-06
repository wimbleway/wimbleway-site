# wimbleway.com

The Wimbleway website. Everything in `site/` is what visitors see.

## How it goes live
Every push to `main` runs `.github/workflows/deploy.yml`, which uploads `site/` to the Cloudflare Pages project **wimbleway** (the one that serves wimbleway.com and wimbleway.pages.dev). It takes about a minute. The run log is under the repository's **Actions** tab.

## One-time setup
Repository → Settings → Secrets and variables → Actions → New repository secret:
- `CLOUDFLARE_API_TOKEN`: a Cloudflare API token with **Account → Cloudflare Pages → Edit**.
- `CLOUDFLARE_ACCOUNT_ID` (optional): the workflow looks it up from the token if this is missing.

Never commit the token itself to the repository.

## Notes
- No cookies, tracking, forms or third-party fonts.
- Sound is off until a visitor turns it on. Voice and sound files are in `site/sfx/`.
- Coloring pages: print PDFs in `site/coloring/`, previews in `site/img/color-*.webp`.
- "Lumi Makes a Rainbow!" switches itself from "Coming Wed" to "New" at Wed 9 Dec 2026, 14:00 UTC (`REL` in `site/index.html`).
