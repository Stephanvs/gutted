# gutted.dev

Use Node 24 and npm from this directory.

```sh
npm ci
npm run dev
```

Blume runs Astro and Vite with hot reload. The homepage lives in `pages/index.astro`. The docs use the root README and `../docs/` as shared Markdown sources for the website, GitHub, and offline manual. Links to repository files and feature tables open on GitHub.

Use MDX for component-based pages under `content/docs/`. On Windows, restart the dev server after adding an MDX page if the new route does not render. The roadmap uses `content/roadmap.mdx` to combine the interactive feature table with the implementation notes from `../docs/roadmap.md`. The table reads `../docs/*/features.tsv` at build time.

## Verify

```sh
npm run build
npx playwright install chromium
npm test
```

Use `npm run preview` to serve the production build locally. To use an existing Chrome installation for tests, set `CHROME_CHANNEL` to `chrome` and skip the Chromium download. The tests serve the generated pages through Playwright's local request interception.

## Cloudflare Pages

1. Create a Direct Upload Pages project named **gutted** with production branch **main**. With an authenticated Wrangler installation, run `wrangler pages project create gutted --production-branch main`.
2. Add GitHub Actions repository secrets `CLOUDFLARE_ACCOUNT_ID` and `CLOUDFLARE_API_TOKEN`. Scope the token to the target account with Cloudflare Pages Edit permission.
3. Merge to main or run the Gutted website workflow on main. Check the deployment at https://gutted.pages.dev (or the project URL assigned by Cloudflare).
4. With gutted.dev active as a zone in the same Cloudflare account, open the Pages project's Custom domains tab, add gutted.dev and complete DNS validation. Verify HTTPS after the certificate is active.

Matching pull requests build and test without deployment credentials. On main, changes to website inputs, Markdown and feature tables under `docs/`, the root README, `.gitattributes`, or the website workflow publish `web/dist` directly through Wrangler. Running the workflow manually on main also publishes the site. No Git integration or deploy hook is needed.

## Illustrations

The red plates are cropped and recolored public-domain illustrations from the 1918 US edition of Gray's Anatomy via Wikimedia Commons.
[Heart](https://commons.wikimedia.org/wiki/File:Gray492.png) · [Lungs](https://commons.wikimedia.org/wiki/File:Gray490.png) · [Cutaway](https://commons.wikimedia.org/wiki/File:Gray493.png).
Font licenses are copied into the output alongside the self-hosted fonts.

The homepage shows the [workbench Split view](../docs/design/workbench.md#reproduce-the-comparison). To refresh the full image and the mobile crop, run these commands from the repository root on Windows or macOS with Blood and ImageMagick installed.

```sh
blood run gutted.workbench.main -- --capture
magick build/workbench/split-2x.png -define webp:lossless=true -strip web/public/workbench.webp
magick build/workbench/split-2x.png -crop 960x520+512+136 +repage -define webp:lossless=true -strip web/public/workbench-detail.webp
```
