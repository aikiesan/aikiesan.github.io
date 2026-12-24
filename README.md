# aikiesan.github.io

Personal site of Lucas Nakamura Cerejo: news, maps, publications, data and code, CV.
Plain HTML made by one Python script. No database.

    pip install -r requirements.txt
    python build.py                       # look at it: python -m http.server -d dist
    python build.py --release             # what goes online: finished maps only

## Each Tuesday

1. Make a folder `maps/2027-01-26-sao-paulo/` and put in `metadata.json` and the map's files
   (`map.png`, `map.mp4`, `data.csv`...). Start from `examples/metadata.json`.
2. Run `python tools/small_pictures.py maps/<folder>` for the light pictures.
3. Fill in every `[[blank]]` and set `"status": "final"`.
4. Push. The map page, the Maps page, the home page, the news and the RSS feed update themselves.
5. Once the post is out, add its address as `"linkedin"` in the `weekly_map` part of `metadata.json` and push again.

`metadata.json` is a schema.org Dataset, plus one block, `weekly_map`, with what only the page needs
(finding, method, limits, theme, place). Files over 50 MB should stay on Zenodo: give them a
`contentUrl` in `distribution`.

## Essencial maps

`python tools/import_essencial.py path/to/essencial-geo` brings in the maps of
[Essencial](https://github.com/aikiesan/essencial-geo) that are published and have a DOI: texts and light
pictures only, the data files stay there. Each page here names its Essencial page as the main address, so
search engines see one page per map and not two.

## For search engines and other software

`findable.py` writes `sitemap.xml`, `robots.txt`, `llms.txt`, the catalogue (`catalogue.json`,
`catalogue.csv`, `references.bib`) and the schema.org data in each page, all from the same content.

Text is in UK English; titles of papers and names of institutions stay as they are.

## Where things are

| To change | Open |
| --- | --- |
| Address, email, social links, bought domain | `site.yml` |
| Colours and typeface | `static/theme.css` (and `fonts` in `site.yml`) |
| Introduction, large map, dogs, research | `content/home.yml` |
| CV page and its PDF | `content/cv.yml`, then `python tools/make_cv.py` |
| A short news item | a new file in `content/news/` |
| Publications, data, CV | `content/publications.yml`, `data.yml`, `cv.yml` |
| Coming maps | `content/planned.yml` |
| What the home page lists | `home: true` on an item of `publications.yml`, `data.yml` or `cv.yml` |
| Essencial strip | `python tools/import_essencial.py path/to/essencial-geo` |
| A new place on the index map | `tools/geo.py`, then run it |

## Safety

This repository is public: a map pushed to `maps/` can be read here even while it is a draft.

`--release` leaves out drafts and future dates, and stops if a `[[blank]]` or missing file is
still on a page. Blanks are never written into the data that search engines read.

## Going online

In the repository, Settings > Pages > Source: GitHub Actions (once). After that, every push to
`main` rebuilds the site and puts it online at https://aikiesan.github.io.
With a bought domain, set `base_url` and `domain` in `site.yml` and the domain in Settings > Pages.

Credits: state borders IBGE; places GeoNames (CC BY 4.0); typefaces Alegreya and Alegreya Sans (OFL).
