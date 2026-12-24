"""What search engines, data catalogues and AI tools read: structured data, sitemaps, citations.

It repeats what the pages show, in formats that software understands. Nothing here is hidden from readers.
"""
import csv
import io
import json
import re
from datetime import date

CC_BY = "https://creativecommons.org/licenses/by/4.0/"
LONG_NAME = "Interdisciplinary Center for Energy Planning (NIPE), University of Campinas (UNICAMP)"
FORMATS = {"gpkg": "application/geopackage+sqlite3", "csv": "text/csv", "svg": "image/svg+xml", "png": "image/png",
           "tif": "image/tiff", "zip": "application/zip"}


def orcid(site):
    return next(x["url"] for x in site["links"] if x["name"] == "ORCID")


def creator(site):
    return {"@type": "Person", "@id": orcid(site), "name": site["name"], "givenName": "Lucas Nakamura",
            "familyName": "Cerejo", "url": site["base_url"], "sameAs": orcid(site)}


def person(site):
    return creator(site) | {
        "image": f"{site['base_url']}img/portrait.jpg", "email": site["email"], "jobTitle": "Postdoctoral researcher",
        "affiliation": {"@type": "Organization", "name": LONG_NAME, "url": "https://www.nipe.unicamp.br/"},
        "description": site["description"], "knowsAbout": site["topics"],
        "alumniOf": [{"@type": "CollegeOrUniversity", "name": n} for n in site["alumni"]],
        "sameAs": [x["url"] for x in site["links"] if x["url"]]}


def crumbs(base, *steps):
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i, "name": name, "item": base + where}
        for i, (name, where) in enumerate(steps, 1)]}


def clean(x):
    """Drop empty values: software reads them as facts."""
    if isinstance(x, dict):
        return {k: v for k, v in ((k, clean(v)) for k, v in x.items()) if v not in (None, "", [], {})}
    return [clean(v) for v in x] if isinstance(x, list) else x


def short(text, most=155):
    """The first sentences that fit under a search result."""
    out = ""
    for s in re.split(r"(?<=[.?!])\s+", text):
        if out and len(out) + len(s) >= most:
            break
        out = f"{out} {s}".strip()
    return out if len(out) <= most + 60 else out[:most].rsplit(" ", 1)[0] + "…"


def graph(*nodes):
    return {"@context": "https://schema.org", "@graph": [n for n in nodes if n]}


def picture(site, url, page, caption):
    return {"@type": "ImageObject", "contentUrl": url, "caption": caption, "license": CC_BY,
            "acquireLicensePage": page, "creditText": site["name"], "creator": creator(site),
            "copyrightNotice": f"{site['name']}, CC BY 4.0"}


def cite_atlas(m):
    """The same APA and BibTeX lines as on the map's Essencial page."""
    year, low = m["date"][:4], m["subtitle_pt"][:1].lower() + m["subtitle_pt"][1:]
    doi, english = f"https://doi.org/{m['doi']}", f"{m['title']}: {m['subtitle']}"
    key = re.sub(r"^\d+-", "", m["slug"]).replace("-", "_")
    return {
        "citation": f"Cerejo, L. N. ({year}). {m['title_pt']}: {low} [{english}] (Version {m['version']}) [Data set]. Zenodo. {doi}",
        "bibtex": "\n".join([
            f"@dataset{{cerejo{year}_{key},", "  author    = {Cerejo, Lucas Nakamura},",
            f"  title     = {{{m['title_pt']}: {m['subtitle_pt']}}},", f"  year      = {{{year}}},",
            "  publisher = {Zenodo},", f"  version   = {{{m['version']}}},", f"  doi       = {{{m['doi']}}},",
            f"  url       = {{{doi}}},", "  language  = {portuguese},",
            f"  note      = {{English title: {english}. Licence CC BY 4.0}}", "}"])}


def atlas_dataset(site, m, base):
    """The map as a schema.org Dataset. Its main page is the one in Essencial, so `url` and `sameAs` point there."""
    doi = f"https://doi.org/{m['doi']}"
    return {
        "@type": "Dataset", "@id": doi, "identifier": doi, "url": m["page"], "sameAs": [doi, m["page"]],
        "name": f"{m['title']}: {m['subtitle']}", "alternateName": f"{m['title_pt']}: {m['subtitle_pt']}",
        "description": m["text"], "creator": creator(site), "publisher": {"@type": "Organization", "name": "Zenodo"},
        "license": CC_BY, "isAccessibleForFree": True, "datePublished": m["date"], "version": m["version"],
        "keywords": [m["theme"], m["collection"], m["area"], "maps of Brazil", "open data", "GIS"],
        "spatialCoverage": {"@type": "Place", "name": m["area"] if m["area"] == "Brazil" else f"{m['area']}, Brazil"},
        "temporalCoverage": f"{m['years'][0]}/{m['years'][-1]}" if m["years"] else None,
        "measurementTechnique": m["method"],
        "variableMeasured": [f["what"] for f in m["figures"]],
        "isBasedOn": [{"@type": "CreativeWork", "name": s["name"]} | ({"url": s["url"]} if s["url"] else {}) for s in m["sources"]],
        "includedInDataCatalog": {"@type": "DataCatalog", "name": f"Maps and data by {site['name']}", "url": f"{base}data/"},
        "distribution": [{"@type": "DataDownload", "name": f["text"], "contentUrl": f["url"], "contentSize": f["size"],
                          "encodingFormat": FORMATS.get(f["url"].rsplit(".", 1)[-1], FORMATS[f["format"]])} for f in m["files"]]}


def article(site, item, group):
    kind = {"Journal articles": "ScholarlyArticle", "Book chapter": "Chapter", "Theses": "Thesis"}.get(group, "CreativeWork")
    authors = [creator(site) if n.startswith("Cerejo") else {"@type": "Person", "name": n}
               for n in (x.strip() for x in item["authors"].split(";")) if n != "et al."]
    out = {"@type": kind, "name": item["title"], "author": authors, "datePublished": str(item["year"]), "isPartOf": item["where"]}
    if "url" in item:
        out |= {"url": item["url"]} | ({"sameAs": item["url"], "identifier": item["url"]} if "doi.org" in item["url"] else {})
    return out


def catalogue(site, base, datasets):
    return {"@context": "https://schema.org", "@type": "DataCatalog", "@id": f"{base}data/", "url": f"{base}data/",
            "name": f"Maps and data by {site['name']}", "description": f"{len(datasets)} open data sets about Brazil, each with its map, method, sources and DOI.",
            "creator": creator(site), "license": CC_BY, "dateModified": date.today().isoformat(), "dataset": datasets}


def table(rows):
    out = io.StringIO()
    w = csv.DictWriter(out, list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return out.getvalue()


def sitemap(entries):
    """entries: (address, last change or None, [image addresses])"""
    xml = "".join(
        f"<url><loc>{u}</loc>" + (f"<lastmod>{d}</lastmod>" if d else "")
        + "".join(f"<image:image><image:loc>{i}</image:loc></image:image>" for i in images) + "</url>\n"
        for u, d, images in entries)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
            f'xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n{xml}</urlset>\n')


def robots(base):
    return (f"# Everyone is welcome to read this site, search engines and AI tools included.\nUser-agent: *\nAllow: /\n\n"
            f"Sitemap: {base}sitemap.xml\nSitemap: {base}essencial-geo/sitemap.xml\n")


def llms(site, base, maps, atlas):
    """A plain index of the site (llmstxt.org). Few tools read it today; it costs nothing to keep."""
    line = lambda name, url, text: f"- [{name}]({url}): {text}"
    return "\n".join([
        f"# {site['name']}", "", f"> {site['description']}", "",
        f"Maps and data are under CC BY 4.0 unless a page says otherwise. Each map has a DOI and a citation. ORCID: {orcid(site)}", "",
        "## Pages", "",
        line("Maps", f"{base}maps/", "Weekly Map 2027, and the way into the Essencial collection"),
        line("Essencial collection", f"{base}atlas/", f"{len(atlas)} maps of Brazil with a DOI, searchable"),
        line("Publications", f"{base}publications/", "articles, chapter, talks and theses"),
        line("Data and code", f"{base}data/", "data sets, software and the full catalogue"),
        line("CV", f"{base}cv/", "positions, education, service and skills"), "",
        "## Catalogue files", "",
        line("catalogue.json", f"{base}catalogue.json", "every data set as schema.org Dataset"),
        line("catalogue.csv", f"{base}catalogue.csv", "the same list as a table"),
        line("references.bib", f"{base}references.bib", "a BibTeX entry for every map"), "",
        "## Weekly maps", "", *[line(m["title"], f"{base}maps/{m['slug']}/", f"{m['sentence']} DOI {m['doi']}") for m in maps], "",
        "## Essencial maps", "", *[line(m["title"], m["page"], f"{m['subtitle']}. {m['area']}. DOI {m['doi']}") for m in atlas], ""])


def write(out, site, base, maps, atlas, datasets, pages):
    out.joinpath("catalogue.json").write_text(json.dumps(catalogue(site, base, datasets), ensure_ascii=False, indent=1))
    rows = [{"title": m["title"], "area": m["place_name"], "theme": m["theme"], "published": m["published"], "doi": m["doi"],
             "licence": "CC BY 4.0", "page": f"{base}maps/{m['slug']}/", "citation": m["citation"]} for m in maps]
    rows += [{"title": f"{m['title']}: {m['subtitle']}", "area": m["area"], "theme": m["theme"], "published": m["date"], "doi": m["doi"],
              "licence": "CC BY 4.0", "page": m["page"], "citation": m["citation"]} for m in atlas]
    out.joinpath("catalogue.csv").write_text(table(rows))
    out.joinpath("references.bib").write_text("\n\n".join(m["bibtex"] for m in [*maps, *atlas]) + "\n")
    out.joinpath("sitemap.xml").write_text(sitemap(pages))
    out.joinpath("robots.txt").write_text(robots(base))
    out.joinpath("llms.txt").write_text(llms(site, base, maps, atlas))
