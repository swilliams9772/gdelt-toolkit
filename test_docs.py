import json
import os
import re
from urllib.parse import urlparse


MD_PATH = os.path.join("data", "gdelt_documentation.md")
JSON_PATH = os.path.join("data", "gdelt_documentation.json")


def analyze_markdown(md_text: str):
    chars = len(md_text)
    lines = md_text.count("\n") + (0 if not md_text else 1)
    heading_matches = re.findall(r"^\s*#{1,6}\s+", md_text, flags=re.M)
    link_matches = re.findall(r"\[[^\]]+\]\(([^)]+)\)", md_text)
    domains = set()
    for url in link_matches:
        try:
            dom = urlparse(url).netloc
            if dom:
                domains.add(dom.lower())
        except Exception:
            pass
    # Extract first 10 headings for preview
    headings_preview = re.findall(r"^\s*(#{1,6})\s+(.+)$", md_text, flags=re.M)[:10]
    return {
        "chars": chars,
        "lines": lines,
        "heading_count": len(heading_matches),
        "link_count": len(link_matches),
        "unique_domains": sorted(list(domains))[:10],
        "headings_preview": [f"{h[0]} {h[1][:80]}" for h in headings_preview],
    }


def traverse(node, depth=1):
    count = 1
    max_depth = depth
    for child in node.get("children", []) or []:
        c_count, c_depth = traverse(child, depth + 1)
        count += c_count
        max_depth = max(max_depth, c_depth)
    return count, max_depth


def analyze_json(json_obj):
    total_nodes, max_depth = traverse(json_obj)
    top_title = json_obj.get("title")
    top_children = len(json_obj.get("children", []) or [])
    return {
        "total_nodes": total_nodes,
        "max_depth": max_depth,
        "top_title": top_title,
        "top_children": top_children,
    }


def main():
    if not os.path.exists(MD_PATH) or not os.path.exists(JSON_PATH):
        raise SystemExit("Output files not found. Run the scraper first.")

    with open(MD_PATH, "r", encoding="utf-8") as f:
        md_text = f.read()
    with open(JSON_PATH, "r", encoding="utf-8") as f:
        json_obj = json.load(f)

    md_metrics = analyze_markdown(md_text)
    json_metrics = analyze_json(json_obj)

    print("Markdown metrics:")
    print(md_metrics)
    print("\nJSON metrics:")
    print(json_metrics)

    # Simple efficacy checks
    ok = True
    if md_metrics["chars"] < 500:
        print("FAIL: Markdown too small")
        ok = False
    if md_metrics["heading_count"] < 2:
        print("FAIL: Too few headings detected")
        ok = False
    if md_metrics["link_count"] < 2:
        print("FAIL: Too few links detected")
        ok = False
    if json_metrics["total_nodes"] < 2:
        print("FAIL: JSON structure too shallow")
        ok = False

    print("\nPreview headings:")
    for h in md_metrics["headings_preview"]:
        print("- ", h)

    if ok:
        print("\nRESULT: PASS")
    else:
        print("\nRESULT: FAIL")


if __name__ == "__main__":
    main()


