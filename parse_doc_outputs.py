import csv
import json
import os
from pathlib import Path
from typing import Any, Dict, Iterable
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent
IN_DIR = str(PROJECT_ROOT / "data" / "api")
OUT_DIR = str(PROJECT_ROOT / "data" / "api" / "normalized")


def iter_artlist_articles(obj: Dict[str, Any]) -> Iterable[Dict[str, Any]]:
    for art in obj.get("articles", []) or []:
        yield {
            "title": art.get("title"),
            "url": art.get("url"),
            "url_mobile": art.get("url_mobile"),
            "domain": art.get("domain"),
            "socialimage": art.get("socialimage"),
            "sourcecountry": art.get("sourcecountry"),
            "language": art.get("language"),
            "seendate": art.get("seendate"),
        }


def iter_timeline_points(obj: Dict[str, Any]) -> Iterable[Dict[str, Any]]:
    for series in obj.get("timeline", []) or []:
        for p in series.get("data", []) or []:
            yield {
                "series": series.get("series"),
                "date": p.get("date") or p.get("datetime"),
                "value": p.get("value"),
            }


def iter_tone_bins(obj: Dict[str, Any]) -> Iterable[Dict[str, Any]]:
    tone = obj.get("tonechart", [])
    if isinstance(tone, list):
        for b in tone:
            yield {
                "bin": b.get("bin"),
                "count": b.get("count"),
            }
        return
    bins = tone.get("bins", []) if isinstance(tone, dict) else []
    for b in bins or []:
        yield {
            "bin": b.get("bin"),
            "count": b.get("count"),
        }


def normalize_artlist(obj: Dict[str, Any]) -> pd.DataFrame:
    """Return a DataFrame of articles from a DOC 2.0 artlist JSON response.

    Columns: title, url, url_mobile, domain, socialimage, sourcecountry, language, seendate
    """
    rows = list(iter_artlist_articles(obj))
    return pd.DataFrame(
        rows,
        columns=[
            "title",
            "url",
            "url_mobile",
            "domain",
            "socialimage",
            "sourcecountry",
            "language",
            "seendate",
        ],
    )


def normalize_timeline(obj: Dict[str, Any]) -> pd.DataFrame:
    """Return a DataFrame of timeline points from a DOC 2.0 timeline JSON response.

    Columns: series, date, value
    """
    rows = list(iter_timeline_points(obj))
    return pd.DataFrame(rows, columns=["series", "date", "value"])


def normalize_all() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    if not os.path.isdir(IN_DIR):
        print(f"No input directory at {IN_DIR}; nothing to normalize")
        return
    for name in os.listdir(IN_DIR):
        if not name.endswith(".json"):
            continue
        path = os.path.join(IN_DIR, name)
        with open(path, "r", encoding="utf-8") as f:
            try:
                obj = json.load(f)
            except Exception:
                continue

        stem = name[:-5]
        if "articles" in obj:
            out_csv = os.path.join(OUT_DIR, f"{stem}__articles.csv")
            rows = list(iter_artlist_articles(obj))
            with open(out_csv, "w", encoding="utf-8", newline="") as f:
                w = csv.DictWriter(
                    f,
                    fieldnames=[
                        "title",
                        "url",
                        "url_mobile",
                        "domain",
                        "socialimage",
                        "sourcecountry",
                        "language",
                        "seendate",
                    ],
                )
                w.writeheader()
                w.writerows(rows)
        if "timeline" in obj:
            out_csv = os.path.join(OUT_DIR, f"{stem}__timeline.csv")
            rows = list(iter_timeline_points(obj))
            with open(out_csv, "w", encoding="utf-8", newline="") as f:
                w = csv.DictWriter(f, fieldnames=["series", "date", "value"])
                w.writeheader()
                w.writerows(rows)
        if "tonechart" in obj:
            out_csv = os.path.join(OUT_DIR, f"{stem}__tonechart.csv")
            rows = list(iter_tone_bins(obj))
            with open(out_csv, "w", encoding="utf-8", newline="") as f:
                w = csv.DictWriter(f, fieldnames=["bin", "count"])
                w.writeheader()
                w.writerows(rows)

    print(f"Normalized CSVs written to {OUT_DIR}")


if __name__ == "__main__":
    normalize_all()


