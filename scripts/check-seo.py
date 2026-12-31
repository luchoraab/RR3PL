"""Validate canonical URLs, search/social descriptions, and connected public entities."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree
import json

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://rr-raab.com"
PATHS = ("", "motors/", "logistica/", "digital/", "luciano-raab/")
ORG = BASE + "/#organizacion"
PERSON = BASE + "/luciano-raab/#luciano"
BUSINESS_IG = "https://www.instagram.com/gruporaab/"
PERSON_IG = "https://www.instagram.com/raabluciano/"


def no_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON-LD property: {key}")
        result[key] = value
    return result


class Page(HTMLParser):
    def __init__(self, file):
        super().__init__(convert_charrefs=True)
        self.meta = {}
        self.canonical = []
        self.title = ""
        self.in_title = False
        self.in_h1 = False
        self.h1 = ""
        self.script = None
        self.graph = []
        self.links = []
        self.feed(file.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "meta" and (key := attrs.get("property") or attrs.get("name")):
            assert key not in self.meta, f"Duplicate meta key: {key}"
            self.meta[key] = attrs.get("content")
        if tag == "link" and attrs.get("rel") == "canonical":
            self.canonical.append(attrs["href"])
        if tag == "title":
            self.in_title = True
        if tag == "h1":
            self.in_h1 = True
        if tag == "img" and self.in_h1:
            self.h1 += attrs.get("alt", "") + " "
        if tag == "script" and attrs.get("type") == "application/ld+json":
            self.script = ""
        if tag == "a":
            self.links.append(attrs.get("href"))

    def handle_data(self, data):
        if self.script is not None:
            self.script += data
        if self.in_title:
            self.title += data
        if self.in_h1:
            self.h1 += data

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        if tag == "h1":
            self.in_h1 = False
        if tag == "script" and self.script is not None:
            self.graph.extend(json.loads(self.script, object_pairs_hook=no_duplicate_keys)["@graph"])
            self.script = None


def local_asset(url):
    parts = urlsplit(url)
    assert parts.scheme == "https" and parts.netloc == "rr-raab.com"
    assert (ROOT / parts.path.lstrip("/")).is_file(), f"Missing asset: {url}"


pages = {}
entities = {}
titles = set()
descriptions = set()
for route in PATHS:
    expected = BASE + "/" + route
    page = Page(ROOT / route / "index.html")
    pages[route] = page
    assert page.canonical == [expected]
    assert page.meta["og:url"] == expected
    assert page.title and page.title not in titles
    assert page.h1.strip(), f"No H1 content: {route}"
    titles.add(page.title)
    desc = page.meta["description"]
    assert 70 <= len(desc) <= 180 and desc not in descriptions
    descriptions.add(desc)
    assert "index,follow" in page.meta["robots"]
    assert page.meta["og:title"] == page.title == page.meta["twitter:title"]
    assert page.meta["og:description"] == desc == page.meta["twitter:description"]
    assert page.meta["og:image:alt"] and page.meta["twitter:image:alt"]
    assert int(page.meta["og:image:width"]) > 0 and int(page.meta["og:image:height"]) > 0
    local_asset(page.meta["og:image"])
    local_asset(page.meta["twitter:image"])
    for node in page.graph:
        assert node["@id"] not in entities, f"Duplicate entity ID: {node['@id']}"
        entities[node["@id"]] = node
    assert entities[expected + "#pagina"]["url"] == expected
print("Unique titles, descriptions, canonical URLs and social cards: 5/5")
organization = entities[ORG]
individual = entities[PERSON]
assert organization["founder"]["@id"] == PERSON
assert individual["worksFor"]["@id"] == ORG
assert organization["sameAs"] == [BUSINESS_IG] and BUSINESS_IG in pages[""].links
assert individual["sameAs"] == [PERSON_IG] and PERSON_IG in pages["luciano-raab/"].links
assert "luciano-raab/" in pages[""].links and not any(
    link and link.startswith("luciano-raab/?") for link in pages[""].links
)
assert len({x["@id"] for x in organization["subOrganization"]}) == 3
for unit in organization["subOrganization"]:
    assert entities[unit["@id"]]["parentOrganization"]["@id"] == ORG
    assert entities[unit["@id"]]["name"] == unit["name"]
for image in individual["image"]:
    local_asset(image["url"])
assert entities[BASE + "/luciano-raab/#pagina"]["mainEntity"]["@id"] == PERSON
print("Organization, three units and Luciano Raab correctly linked; verified social profiles and portrait")
ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9", "i": "http://www.google.com/schemas/sitemap-image/1.1"}
sitemap = ElementTree.parse(ROOT / "sitemap.xml")
assert {x.text for x in sitemap.findall(".//s:url/s:loc", ns)} == {BASE + "/" + path for path in PATHS}
for image in sitemap.findall(".//i:image/i:loc", ns):
    local_asset(image.text)
assert any("luciano-raab-presidente.webp" in x.text for x in sitemap.findall(".//i:image/i:loc", ns))
assert f"Sitemap: {BASE}/sitemap.xml" in (ROOT / "robots.txt").read_text()
print("Public sitemap: all five canonical URLs and indexable portrait; internal app excluded")
