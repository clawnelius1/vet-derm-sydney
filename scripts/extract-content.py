"""Extract clean page bodies from the archive-real/ WCVD9 scrape.

Output:
  src/data/pages.json
  src/data/navigation.json
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.parse import urlparse

from bs4 import BeautifulSoup, NavigableString, Tag

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "archive-real"
OUT = ROOT / "src" / "data"

PAGES: dict[str, tuple[str, str, str]] = {
    "welcome.php": ("welcome", "Welcome", "home"),
    "host.php": ("host", "Host", "home"),
    "committee.php": ("committee", "Committee", "home"),
    "contact.php": ("contact", "Contact Us", "home"),
    "photo-competition.php": ("photo-competition", "Photo Competition", "delegate"),
    "registration.php": ("registration", "Registration", "delegate"),
    "accommodation.php": ("accommodation", "Accommodation", "delegate"),
    "social-program.php": ("social-program", "Social Program", "delegate"),
    "visa-information.php": ("visa-information", "Visa Information", "delegate"),
    "privacy-policy.php": ("privacy-policy", "Privacy Policy", "delegate"),
    "cancellation.php": ("cancellation", "Cancellation Terms and Conditions", "delegate"),
    "call-for-abstracts.php": ("call-for-abstracts", "Call for Abstracts", "scientific"),
    "full-program-wednesday.php": ("program", "Program", "scientific"),
    "program-overview.php": ("program-overview", "Program Overview", "scientific"),
    "themes.php": ("themes", "Themes", "scientific"),
    "speakers.php": ("speakers", "Speakers", "scientific"),
    "faqs.php": ("faqs", "FAQs", "scientific"),
    "workshops.php": ("workshops", "Workshops", "scientific"),
    "wetlabs.php": ("wetlabs", "Wetlabs", "scientific"),
    "feline-program.php": ("feline-program", "Feline Program", "scientific"),
    "equine-program.php": ("equine-program", "Equine Program", "scientific"),
    "wildlife-program.php": ("wildlife-program", "Wildlife Program", "scientific"),
    "information.php": ("information", "General Information", "information"),
    "travel-tips.php": ("travel-tips", "Travel Tips", "information"),
    "icc-sydney.php": ("icc-sydney", "ICC Sydney", "information"),
    "transport-options.php": ("transport-options", "Getting to the Venue", "information"),
    "venue.php": ("venue", "Venue", "information"),
    "destination.php": ("destination", "Destination", "information"),
    "related-meetings.php": ("related-meetings", "Related Meetings", "information"),
    "must-do-sydney.php": ("must-do-sydney", "Must Do in Sydney", "information"),
    "must-do-outside-sydney.php": ("must-do-outside-sydney", "Must Do Outside Sydney", "information"),
    "dining-on-a-budget.php": ("dining-on-a-budget", "Dining on a Budget", "information"),
    "newsletters.php": ("newsletters", "Newsletters", "news"),
    "updates.php": ("updates", "Updates from the Publicity Committee", "news"),
    "accompanying-persons.php": ("accompanying-persons", "Accompanying Persons Program", "scientific"),
}

EXCLUDED = {
    "sponsors.php",
    "sponsorship.php",
    "exhibition.php",
    "wavd-member-organisations.php",
}

NAVIGATION = [
    {
        "label": "Home",
        "href": "/",
        "children": [
            {"label": "Welcome", "href": "/welcome"},
            {"label": "Host", "href": "/host"},
            {"label": "Committee", "href": "/committee"},
            {"label": "Contact Us", "href": "/contact"},
            {"label": "Site Map", "href": "/site-map"},
        ],
    },
    {
        "label": "Delegate Information",
        "href": "/registration",
        "children": [
            {"label": "Photo Competition", "href": "/photo-competition"},
            {"label": "Registration", "href": "/registration"},
            {"label": "Accommodation", "href": "/accommodation"},
            {"label": "Social Program", "href": "/social-program"},
            {"label": "Visa Information", "href": "/visa-information"},
            {"label": "Privacy Policy", "href": "/privacy-policy"},
            {"label": "Cancellation Terms and Conditions", "href": "/cancellation"},
        ],
    },
    {
        "label": "Scientific Program",
        "href": "/program",
        "children": [
            {"label": "Call for Abstracts", "href": "/call-for-abstracts"},
            {"label": "Program", "href": "/program"},
            {"label": "Program Overview", "href": "/program-overview"},
            {"label": "Themes", "href": "/themes"},
            {"label": "Speakers", "href": "/speakers"},
            {"label": "FAQs", "href": "/faqs"},
            {"label": "Workshops", "href": "/workshops"},
            {"label": "Wetlabs", "href": "/wetlabs"},
            {"label": "Feline Program", "href": "/feline-program"},
            {"label": "Equine Program", "href": "/equine-program"},
            {"label": "Wildlife Program", "href": "/wildlife-program"},
            {"label": "Accompanying Persons Program", "href": "/accompanying-persons"},
        ],
    },
    {
        "label": "Information",
        "href": "/information",
        "children": [
            {"label": "General Information", "href": "/information"},
            {"label": "Travel Tips", "href": "/travel-tips"},
            {"label": "ICC Sydney", "href": "/icc-sydney"},
            {"label": "Getting to the Venue", "href": "/transport-options"},
            {"label": "Venue", "href": "/venue"},
            {"label": "Destination", "href": "/destination"},
            {"label": "Related Meetings", "href": "/related-meetings"},
            {"label": "Must Do in Sydney", "href": "/must-do-sydney"},
            {"label": "Must Do Outside Sydney", "href": "/must-do-outside-sydney"},
            {"label": "Dining on a Budget", "href": "/dining-on-a-budget"},
        ],
    },
    {
        "label": "News",
        "href": "/newsletters",
        "children": [
            {"label": "Newsletters", "href": "/newsletters"},
            {"label": "Updates from the Publicity Committee", "href": "/updates"},
        ],
    },
]

FILE_TO_SLUG = {name: slug for name, (slug, _, _) in PAGES.items()}
FILE_TO_SLUG["index.php"] = ""


def strip_wavd_mentions(text: str) -> str:
    org = r"World\s+Association\s+(?:for|of)\s+Veterinary\s+Dermatology"
    text = re.sub(rf"\b(?:the\s+)?{org}\s*\(\s*WAVD\s*\)", "", text, flags=re.I)
    text = re.sub(rf"\b(?:the\s+)?{org}\b", "", text, flags=re.I)
    text = re.sub(r"\bthe\s+WAVD\b", "", text)
    text = re.sub(r"\bWAVD\b", "", text)
    text = re.sub(r"\s+,", ",", text)
    text = re.sub(r"\(\s*\)", "", text)
    text = re.sub(r" {2,}", " ", text)
    return text


def rewrite_href(href: str) -> str | None:
    href = href.strip()
    if not href or href.startswith(("mailto:", "tel:", "javascript:")):
        return None
    if href.startswith("#"):
        return href
    parsed = urlparse(href)
    path = Path(parsed.path).name
    if path in FILE_TO_SLUG:
        slug = FILE_TO_SLUG[path]
        return f"/{slug}" if slug else "/"
    if href.startswith("./"):
        href = href[2:]
    if href in FILE_TO_SLUG:
        slug = FILE_TO_SLUG[href]
        return f"/{slug}" if slug else "/"
    if parsed.netloc and "vetdermsydney.com" in parsed.netloc and path in FILE_TO_SLUG:
        slug = FILE_TO_SLUG[path]
        return f"/{slug}" if slug else "/"
    return href


def clean_tree(root: Tag) -> None:
    for tag in list(root.find_all(["script", "style", "img", "object", "embed", "iframe", "form", "button"])):
        tag.decompose()

    for tag in list(root.select(".footer, .dark-bg, .dates, .list-group")):
        tag.decompose()

    for tag in list(root.find_all(True)):
        if tag.attrs is None:
            continue
        text = tag.get_text(" ", strip=True)
        classes = set(tag.get("class", []))
        if ("sponsor" in text.lower() or "principal sponsors" in text.lower()) and tag.name in {
            "tr",
            "li",
            "p",
            "h1",
            "h2",
            "h3",
            "h4",
            "a",
        }:
            tag.decompose()
            continue
        if "WAVD" in text or "World Association" in text:
            if tag.name in {"tr", "li", "p"}:
                tag.decompose()
                continue
        if classes.intersection({"button", "carousel", "carousel-inner", "carousel-item", "navbar", "dropdown-menu"}):
            tag.decompose()

    for a in list(root.find_all("a")):
        href = a.get("href", "")
        new_href = rewrite_href(href)
        if new_href:
            a["href"] = new_href
            a.attrs.pop("target", None)
            a.attrs.pop("rel", None)
        else:
            a.unwrap()

    for tag in root.find_all(True):
        allowed = {}
        if tag.name == "a" and tag.get("href"):
            allowed["href"] = tag["href"]
        if tag.name in {"td", "th"}:
            for attr in ("colspan", "rowspan"):
                if tag.get(attr):
                    allowed[attr] = tag[attr]
        tag.attrs = allowed

    for text in list(root.find_all(string=True)):
        if isinstance(text, NavigableString):
            cleaned = strip_wavd_mentions(str(text))
            cleaned = re.sub(r"[\w.+-]+@[\w.-]+\.\w+", "", cleaned)
            if cleaned.strip().lower() == "footer" or "Optional JavaScript" in cleaned:
                cleaned = ""
            text.replace_with(cleaned)

    for tag in list(root.find_all(True)):
        if tag.name not in {"br", "td", "th"} and not tag.get_text(strip=True) and not tag.find(True):
            tag.decompose()

    for tag in reversed(list(root.find_all(True))):
        if tag.name not in {"br", "td", "th"} and not tag.get_text(strip=True) and not tag.find(True):
            tag.decompose()


def extract_home() -> str:
    soup = BeautifulSoup((ARCHIVE / "index.html").read_text(errors="ignore"), "html.parser")
    blocks = []
    hero = soup.find("div", class_="carousel-inner")
    if hero:
        captions = [h.get_text(" ", strip=True) for h in hero.find_all("h1")]
        if captions:
            blocks.append("<p><strong>" + "</strong></p><p><strong>".join(captions) + "</strong></p>")
    for block in soup.select(".container.block"):
        copy = BeautifulSoup(str(block), "html.parser")
        clean_tree(copy)
        blocks.append(copy.decode_contents())
    return "\n".join(blocks)


def extract_page(path: Path) -> tuple[str, str]:
    source = path.name
    slug, fallback_title, _section = PAGES[source]
    soup = BeautifulSoup(path.read_text(errors="ignore"), "html.parser")
    title_tag = soup.find("h1")
    title = title_tag.get_text(" ", strip=True) if title_tag else fallback_title
    content = soup.select_one("div.content")
    if not content:
        content = soup.body or soup
    clean_tree(content)
    html = content.decode_contents()
    html = re.sub(r"<!--.*?-->", "", html, flags=re.S)
    html = re.sub(r"\s*footer\s*<div>.*$", "", html, flags=re.S | re.I)
    html = re.sub(r"\s*jQuery first, then Popper\.js, then Bootstrap JS.*$", "", html, flags=re.S)
    html = re.sub(r"&lt;a[^&]*href=&quot;mailto:[^&]*&gt;&lt;/a&gt;", "", html, flags=re.I)
    html = re.sub(r'&lt;a[^&]*href="mailto:[^&]*&gt;&lt;/a&gt;', "", html, flags=re.I)
    html = re.sub(r"\s{2,}", " ", html)
    return title, html.strip()


def main() -> None:
    pages: dict[str, dict[str, str]] = {
        "": {
            "slug": "",
            "title": "Home",
            "section": "home",
            "body_html": extract_home(),
            "original": "index.html",
        }
    }

    for source, (slug, fallback_title, section) in sorted(PAGES.items(), key=lambda item: item[1][0]):
        path = ARCHIVE / source
        if not path.exists():
            print(f"missing {source}")
            continue
        title, body_html = extract_page(path)
        pages[slug] = {
            "slug": slug,
            "title": title or fallback_title,
            "section": section,
            "body_html": body_html,
            "original": source,
        }

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "pages.json").write_text(json.dumps(pages, indent=2, sort_keys=True) + "\n")
    (OUT / "navigation.json").write_text(json.dumps(NAVIGATION, indent=2) + "\n")
    print(f"Wrote {len(pages)} pages")


if __name__ == "__main__":
    main()
