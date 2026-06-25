# Public website generator

Generate a polished, deployable static site from the repo.

```bash
codetrials site generate --out site/
codetrials site generate --out site/ --screenshots
```

## Pages

`/` (positioning + CTA), `/demo`, `/benchmark` (Agent Trust Index), `/security`,
`/pricing`, `/docs`, `/request-benchmark`.

With `--screenshots`, demo images from `marketplace/screenshots/` or
`docs/screenshots/` are copied in. The output is plain HTML deployable to GitHub
Pages, Vercel, or Netlify. No private code is included.
