import json
import os
import re
import time
from typing import Dict, Any, List, Optional, Tuple
from urllib.parse import urljoin, urlparse, urldefrag

import requests
from bs4 import BeautifulSoup, Tag
from markdownify import markdownify as md


DOCS_URL = "https://www.gdeltproject.org/data.html#documentation"


def fetch_html(url: str) -> str:
    headers = {
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    }
    resp = requests.get(url, headers=headers, timeout=30)
    resp.raise_for_status()
    return resp.text


def extract_documentation_section(soup: BeautifulSoup) -> Optional[Tag]:
    # Prefer selecting the entire section container explicitly
    section = soup.select_one("section.documentation, section#documentation")
    if section:
        return section

    # Fallback: locate a heading named Documentation and return its nearest ancestor section
    start: Optional[Tag] = None
    for hdr in soup.select("h1, h2, h3, h4, h5, h6"):
        text = hdr.get_text(strip=True).lower()
        if hdr.get("id", "").lower() == "documentation" or text.startswith("documentation"):
            start = hdr
            break

    if start is None:
        anchor = soup.select_one("a[name='documentation'], a#documentation")
        if anchor is None:
            return None
        # try to use ancestor section first
        anc_section = anchor.find_parent("section")
        if anc_section:
            return anc_section
        start = anchor if getattr(anchor, "name", None, ) else anchor.find_next(["h1","h2","h3","h4","h5","h6"]) or anchor

    anc_section = start.find_parent("section") if isinstance(start, Tag) else None
    if anc_section:
        return anc_section

    # As last resort, return the heading plus following content until next peer heading
    start_level = int(start.name[1]) if start and start.name and start.name.startswith("h") else 2
    container = soup.new_tag("div")
    container.append(start)
    for sib in start.next_siblings:
        if isinstance(sib, Tag) and sib.name in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            level = int(sib.name[1])
            if level <= start_level:
                break
        container.append(sib)
    return container


def html_to_markdown(html: str) -> str:
    # Convert while preserving links and lists
    markdown = md(html, heading_style="ATX", strip=['span'])
    # Normalize whitespace
    markdown = re.sub(r"\n{3,}", "\n\n", markdown).strip()
    return markdown


def section_to_structured_json(section: Tag) -> Dict[str, Any]:
    # Build hierarchy using only headings within the section
    def get_level(tag: Tag) -> int:
        if tag.name and tag.name.startswith("h") and tag.name[1:].isdigit():
            return int(tag.name[1])
        return 7

    headings: List[Tag] = section.select("h1, h2, h3, h4, h5, h6")
    root: Dict[str, Any] = {"title": "Documentation", "level": 0, "content_markdown": "", "children": []}
    stack: List[Dict[str, Any]] = [root]

    for hdr in headings:
        level = get_level(hdr)
        node: Dict[str, Any] = {
            "title": hdr.get_text(strip=True),
            "level": level,
            "content_markdown": "",
            "children": [],
        }
        while len(stack) > 0 and stack[-1].get("level", 7) >= level:
            stack.pop()
        parent = stack[-1] if stack else root
        parent.setdefault("children", []).append(node)
        stack.append(node)

    # Optionally fill minimal content for each heading: immediate paragraph siblings until next heading sibling
    for hdr, node in zip(headings, [c for c in root["children"]] + [gc for c in root["children"] for gc in c.get("children", [])]):
        # Best-effort: gather next siblings until next heading tag
        parts: List[str] = []
        for sib in hdr.next_siblings:
            if isinstance(sib, Tag) and sib.name in {"h1","h2","h3","h4","h5","h6"}:
                break
            if isinstance(sib, Tag):
                parts.append(html_to_markdown(str(sib)))
        node["content_markdown"] = "\n\n".join(p for p in parts if p).strip()

    # Remove level keys from final output for cleanliness
    def strip_levels(obj: Dict[str, Any]):
        obj.pop("level", None)
        for ch in obj.get("children", []) or []:
            strip_levels(ch)
    strip_levels(root)
    return root


def ensure_dirs() -> str:
    data_dir = os.path.join(os.getcwd(), "data")
    os.makedirs(data_dir, exist_ok=True)
    return data_dir


def slugify_url_to_filename(url: str) -> str:
    parsed = urlparse(url)
    path = parsed.path.strip("/") or "root"
    path = path.replace("/", "__")
    frag = (parsed.fragment or "").strip()
    query = (parsed.query or "").strip()
    suffix = ""
    if frag:
        suffix += f"--{re.sub(r'[^A-Za-z0-9_-]+', '-', frag)[:60]}"
    if query:
        suffix += f"--q{abs(hash(query))}"
    base = f"{parsed.netloc}__{path}{suffix}" if path else f"{parsed.netloc}{suffix}"
    safe = re.sub(r"[^A-Za-z0-9_.-]", "-", base)
    return safe.lower() or "page"


def is_probably_doc_url(url: str) -> bool:
    parsed = urlparse(url)
    if not parsed.scheme.startswith("http"):
        return False
    # Allow gdelt domains; exclude data file host
    host = parsed.netloc.lower()
    if host not in {"www.gdeltproject.org", "blog.gdeltproject.org"}:
        return False
    # Exclude obvious binaries
    if re.search(r"\.(zip|csv|tsv|xlsx?|json|xml|kml|kmz|mp3|mp4|mov|jpg|jpeg|png|gif|pdf)(?:[?#].*)?$", parsed.path, re.I):
        return False
    return True


def collect_subpage_links(section: Tag, base_url: str) -> List[str]:
    urls: List[str] = []
    for a in section.select("a[href]"):
        href = a.get("href", "").strip()
        if not href or href.startswith("javascript:"):
            continue
        abs_url = urljoin(base_url, href)
        abs_url, _ = urldefrag(abs_url)  # normalize by removing fragment for fetch, keep fragment separately elsewhere
        if is_probably_doc_url(abs_url):
            urls.append(href)
    # Preserve original hrefs to include fragments for in-page sections
    # Deduplicate while preserving order
    seen = set()
    unique = []
    for u in urls:
        if u not in seen:
            seen.add(u)
            unique.append(u)
    return unique


def extract_container_for_url(url: str, html: str) -> Optional[Tag]:
    soup = BeautifulSoup(html, "lxml")
    parsed = urlparse(url)
    frag = parsed.fragment
    host = parsed.netloc.lower()
    # Heuristics per host
    if host == "www.gdeltproject.org":
        # For data.html anchors, try to pick the section matching the fragment
        if frag:
            # Look for a heading or anchor matching fragment and return its section ancestor or following content
            anchor = soup.select_one(f"a[name='{frag}'], a#{frag}")
            if anchor is None:
                # try heading id
                anchor = soup.select_one(f"#{frag}")
            if anchor:
                # Prefer ancestor section
                sec = anchor.find_parent("section")
                if sec:
                    return sec
                # else use nearest heading+siblings as fallback
                hdr = anchor if anchor.name in {"h1","h2","h3","h4","h5","h6"} else anchor.find_next(["h1","h2","h3","h4","h5","h6"]) or anchor
                if hdr:
                    container = soup.new_tag("div")
                    container.append(hdr)
                    level = int(hdr.name[1]) if hdr.name and hdr.name.startswith("h") else 2
                    for sib in hdr.next_siblings:
                        if isinstance(sib, Tag) and sib.name in {"h1","h2","h3","h4","h5","h6"}:
                            if int(sib.name[1]) <= level:
                                break
                        container.append(sib)
                    return container
        # If no fragment or no match, try documentation section as a whole
        sec = soup.select_one("section.documentation")
        if sec:
            return sec
        # else use main container
        return soup.select_one("main, section, body")
    if host == "blog.gdeltproject.org":
        # Typical blog structure
        return soup.select_one("article, .post, .entry-content, main, body")
    # default
    return soup.select_one("main, section, body")


def scrape_subpages(base_url: str, docs_section: Tag, out_dir: str, max_pages: int = 50, delay_sec: float = 0.75) -> List[Dict[str, Any]]:
    found = collect_subpage_links(docs_section, base_url)
    results: List[Dict[str, Any]] = []
    seen_fetch: set[str] = set()

    for href in found:
        abs_url = urljoin(base_url, href)
        parsed_href = urlparse(href)
        fetch_url, frag = urldefrag(abs_url)
        if fetch_url in seen_fetch:
            continue
        if not is_probably_doc_url(fetch_url):
            continue
        try:
            time.sleep(delay_sec)
            html = fetch_html(fetch_url)
        except Exception as e:
            results.append({"url": abs_url, "status": "error", "error": str(e)})
            continue

        container = extract_container_for_url(abs_url, html)  # pass full URL with fragment to help selection
        if container is None:
            results.append({"url": abs_url, "status": "skipped", "reason": "no-container"})
            continue

        md_text = html_to_markdown(str(container))
        json_obj = section_to_structured_json(container)

        sub_dir = os.path.join(out_dir, "subpages")
        os.makedirs(sub_dir, exist_ok=True)
        fname = slugify_url_to_filename(abs_url)
        md_path = os.path.join(sub_dir, f"{fname}.md")
        json_path = os.path.join(sub_dir, f"{fname}.json")
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(md_text)
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(json_obj, f, ensure_ascii=False, indent=2)

        results.append({
            "url": abs_url,
            "status": "ok",
            "markdown_path": md_path,
            "json_path": json_path,
            "chars": len(md_text),
            "headings": len(json_obj.get("children", []) or []),
        })

        seen_fetch.add(fetch_url)
        if len(seen_fetch) >= max_pages:
            break

    # Save an index
    with open(os.path.join(out_dir, "subpages", "index.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    return results


def main() -> None:
    html = fetch_html(DOCS_URL)
    soup = BeautifulSoup(html, "lxml")
    section = extract_documentation_section(soup)
    if section is None:
        raise RuntimeError("Could not locate the Documentation section on the page.")

    markdown = html_to_markdown(str(section))
    structured = section_to_structured_json(section)

    out_dir = ensure_dirs()
    with open(os.path.join(out_dir, "gdelt_documentation.md"), "w", encoding="utf-8") as f:
        f.write(markdown)
    with open(os.path.join(out_dir, "gdelt_documentation.json"), "w", encoding="utf-8") as f:
        json.dump(structured, f, ensure_ascii=False, indent=2)

    # Crawl and scrape documentation subpages
    sub_results = scrape_subpages("https://www.gdeltproject.org/data.html", section, out_dir)

    print("Saved:")
    print(os.path.join(out_dir, "gdelt_documentation.md"))
    print(os.path.join(out_dir, "gdelt_documentation.json"))
    print(f"Scraped {sum(1 for r in sub_results if r.get('status')=='ok')} subpages → data/subpages/")


if __name__ == "__main__":
    main()


