# elliotroth.com

Elliot Roth’s site. Live at [https://elliotroth.com](https://elliotroth.com).

This is the flyer: talks, the back catalog, the zine, the research bench.
[elliotroth.me](https://elliotroth.me) is the lab notebook, and it stays a
separate site.

## Preview

From the repo root:

```
python3 -m http.server 8899
```

Netlify publishes this directory as-is. There is no build step on deploy.
`main` is the production branch.

## Where a change goes

Most pages are generated. Edit the source, then rebuild. Do not hand-edit
the generated HTML.

```
python3 scripts/build_catalog.py   # homepage back catalog, from data/catalog.json
python3 scripts/build_writing.py   # /writing/, the homepage strips, /mind/
python3 scripts/build_research.py  # /research/
python3 scripts/build_archive.py   # /archive/
```

The page shell (head, nav, footer) lives in `404.html`. The generators copy
it. Styles are `assets/er-custom.css` (the flyer) and `assets/er-frame.css`
(the document frame). `assets/er-show.js` is the optional musical layer.
The page is complete without it.

## License

[MIT](LICENSE). Copyright 2026 Elliot Roth.
