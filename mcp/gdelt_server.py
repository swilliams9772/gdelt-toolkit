from __future__ import annotations

import asyncio
import json
import csv
import os
import sys
from pathlib import Path
from typing import Any, Optional
import random
import re

try:
    # Prefer the high-level FastMCP interface
    from mcp.server.fastmcp import FastMCP
except Exception as exc:  # pragma: no cover - friendly import error
    raise SystemExit("The 'mcp' package is required. Install it with: pip install mcp") from exc


# Ensure project root is on sys.path for local imports when run from mcp/
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Local imports (project modules)
from gdelt_api import doc_query as _doc_query
from gdelt_api import geo_query as _geo_query
from gdelt_api import tv_query as _tv_query
from gdelt_api import save_json as _save_json
from parse_doc_outputs import normalize_all as _normalize_all
import scrape_docs as _scrape_docs


app = FastMCP("gdelt")


@app.tool("doc_query")
async def tool_doc_query(
    query: str,
    mode: str = "artlist",
    timespan: Optional[str] = None,
    startdatetime: Optional[str] = None,
    enddatetime: Optional[str] = None,
    maxrecords: Optional[int] = None,
    sort: Optional[str] = None,
    format: str = "json",
    resolution: Optional[str] = None,
) -> dict[str, Any]:
    """Run a DOC 2.0 query and return JSON.

    modes: artlist, imagecollageinfo, timelinevol, timelinevolinfo, timelinetone,
    timelinelang, timelinesourcecountry, tonechart, wordcloud.
    resolution sets timeline granularity (day/hour/month).
    """
    data = _doc_query(
        query=query,
        mode=mode,
        timespan=timespan,
        startdatetime=startdatetime,
        enddatetime=enddatetime,
        maxrecords=maxrecords,
        sort=sort,
        format=format,
        resolution=resolution,
    )
    return data


@app.tool("geo_query")
async def tool_geo_query(
    query: str,
    mode: str = "point",
    format: str = "geojson",
    extra_params: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    """Run a GEO 2.0 query and return GeoJSON where available."""
    data = _geo_query(query=query, mode=mode, format=format, extra_params=extra_params)
    return data


@app.tool("geo_country")
async def tool_geo_country(
    query: str,
    timespan: Optional[str] = None,
    startdatetime: Optional[str] = None,
    enddatetime: Optional[str] = None,
    format: str = "geojson",
) -> dict[str, Any]:
    """GEO 2.0 country aggregation (FeatureCollection of countries)."""
    extra: dict[str, Any] = {}
    if timespan:
        extra["timespan"] = timespan
    if startdatetime:
        extra["startdatetime"] = startdatetime
    if enddatetime:
        extra["enddatetime"] = enddatetime
    return _geo_query(query=query, mode="country", format=format, extra_params=extra or None)


@app.tool("geo_adm1")
async def tool_geo_adm1(
    query: str,
    timespan: Optional[str] = None,
    startdatetime: Optional[str] = None,
    enddatetime: Optional[str] = None,
    format: str = "geojson",
) -> dict[str, Any]:
    """GEO 2.0 ADM1 aggregation (first-level subdivisions)."""
    extra: dict[str, Any] = {}
    if timespan:
        extra["timespan"] = timespan
    if startdatetime:
        extra["startdatetime"] = startdatetime
    if enddatetime:
        extra["enddatetime"] = enddatetime
    return _geo_query(query=query, mode="adm1", format=format, extra_params=extra or None)


@app.tool("geo_adm2")
async def tool_geo_adm2(
    query: str,
    timespan: Optional[str] = None,
    startdatetime: Optional[str] = None,
    enddatetime: Optional[str] = None,
    format: str = "geojson",
) -> dict[str, Any]:
    """DEPRECATED: GEO 2.0 has no ADM2 level (finest is ADM1). Falls back to ADM1.

    Kept for backward compatibility; use geo_adm1 instead.
    """
    extra: dict[str, Any] = {"_deprecated": None}
    if timespan:
        extra["timespan"] = timespan
    if startdatetime:
        extra["startdatetime"] = startdatetime
    if enddatetime:
        extra["enddatetime"] = enddatetime
    extra.pop("_deprecated", None)
    result = _geo_query(query=query, mode="adm1", format=format, extra_params=extra or None)
    if isinstance(result, dict):
        result.setdefault("_note", "GEO 2.0 has no ADM2 level; returned ADM1 aggregation instead.")
    return result


@app.tool("geo_sourcecountry")
async def tool_geo_sourcecountry(
    query: str,
    timespan: Optional[str] = None,
    startdatetime: Optional[str] = None,
    enddatetime: Optional[str] = None,
    format: str = "geojson",
) -> dict[str, Any]:
    """GEO 2.0 sourcecountry aggregation (by article source country)."""
    extra: dict[str, Any] = {}
    if timespan:
        extra["timespan"] = timespan
    if startdatetime:
        extra["startdatetime"] = startdatetime
    if enddatetime:
        extra["enddatetime"] = enddatetime
    return _geo_query(query=query, mode="sourcecountry", format=format, extra_params=extra or None)


@app.tool("geo_imagecountry")
async def tool_geo_imagecountry(
    query: str,
    timespan: Optional[str] = None,
    startdatetime: Optional[str] = None,
    enddatetime: Optional[str] = None,
    format: str = "geojson",
) -> dict[str, Any]:
    """GEO 2.0 imagecountry aggregation."""
    extra: dict[str, Any] = {}
    if timespan:
        extra["timespan"] = timespan
    if startdatetime:
        extra["startdatetime"] = startdatetime
    if enddatetime:
        extra["enddatetime"] = enddatetime
    return _geo_query(query=query, mode="imagecountry", format=format, extra_params=extra or None)


@app.tool("geo_imagesourcecountry")
async def tool_geo_imagesourcecountry(
    query: str,
    timespan: Optional[str] = None,
    startdatetime: Optional[str] = None,
    enddatetime: Optional[str] = None,
    format: str = "geojson",
) -> dict[str, Any]:
    """GEO 2.0 imagesourcecountry aggregation."""
    extra: dict[str, Any] = {}
    if timespan:
        extra["timespan"] = timespan
    if startdatetime:
        extra["startdatetime"] = startdatetime
    if enddatetime:
        extra["enddatetime"] = enddatetime
    return _geo_query(query=query, mode="imagesourcecountry", format=format, extra_params=extra or None)


@app.tool("tv_query")
async def tool_tv_query(
    query: str,
    mode: str = "timelinevol",
    timespan: Optional[str] = None,
    startdatetime: Optional[str] = None,
    enddatetime: Optional[str] = None,
    station: Optional[str] = None,
    format: str = "json",
    last24: Optional[bool] = None,
    datanorm: Optional[str] = None,
) -> dict[str, Any]:
    """Run a TV 2.0 query (Internet Archive TV News) and return JSON when available.

    modes: timelinevol, timelinevolnorm, clipgallery, stationchart, wordcloud.
    station filters to a network (e.g. CNN, FOXNEWS, MSNBC, BBCNEWS).
    """
    data = _tv_query(
        query=query,
        mode=mode,
        timespan=timespan,
        startdatetime=startdatetime,
        enddatetime=enddatetime,
        station=station,
        format=format,
        last24=last24,
        datanorm=datanorm,
    )
    return data


@app.tool("scrape_docs")
async def tool_scrape_docs(max_pages: int = 50, delay_sec: float = 0.75) -> dict[str, Any]:
    """Scrape official docs into data/ and data/subpages/."""
    html = _scrape_docs.fetch_html(_scrape_docs.DOCS_URL)
    soup = _scrape_docs.BeautifulSoup(html, "lxml")
    section = _scrape_docs.extract_documentation_section(soup)
    if section is None:
        return {"status": "error", "error": "docs-section-not-found"}

    markdown = _scrape_docs.html_to_markdown(str(section))
    structured = _scrape_docs.section_to_structured_json(section)

    out_dir = _scrape_docs.ensure_dirs()
    md_path = os.path.join(out_dir, "gdelt_documentation.md")
    json_path = os.path.join(out_dir, "gdelt_documentation.json")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(markdown)
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(structured, f, ensure_ascii=False, indent=2)

    sub_results = _scrape_docs.scrape_subpages(
        "https://www.gdeltproject.org/data.html", section, out_dir, max_pages=max_pages, delay_sec=delay_sec
    )

    ok_pages = sum(1 for r in sub_results if r.get("status") == "ok")
    return {
        "status": "ok",
        "markdown_path": md_path,
        "json_path": json_path,
        "subpages_ok": ok_pages,
        "out_dir": out_dir,
    }


@app.tool("normalize_outputs")
async def tool_normalize_outputs() -> dict[str, Any]:
    """Normalize JSON outputs under data/api/ into CSVs under data/api/normalized/."""
    _normalize_all()
    out_dir = os.path.join(str(PROJECT_ROOT), "data", "api", "normalized")
    try:
        files = sorted(os.listdir(out_dir))
    except Exception:
        files = []
    return {"status": "ok", "out_dir": out_dir, "files": files}


# Convenience tools for agents

@app.tool("list_data_files")
async def tool_list_data_files(subdir: str = "api") -> dict[str, Any]:
    base = os.path.join(str(PROJECT_ROOT), "data", subdir)
    try:
        files = [os.path.join(base, f) for f in sorted(os.listdir(base))]
    except Exception:
        files = []
    return {"base": base, "files": files}


@app.tool("summarize_doc_artlist")
async def tool_summarize_doc_artlist(path: str) -> dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        obj = json.load(f)
    arts = obj.get("articles", []) or []
    domains = {}
    for a in arts:
        d = (a.get("domain") or "").lower()
        if d:
            domains[d] = domains.get(d, 0) + 1
    top_domains = sorted(domains.items(), key=lambda x: x[1], reverse=True)[:10]
    return {"articles": len(arts), "top_domains": top_domains}


@app.tool("extract_tone_bins")
async def tool_extract_tone_bins(path: str) -> dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        obj = json.load(f)
    tone = obj.get("tonechart", [])
    if isinstance(tone, dict):
        bins = tone.get("bins", []) or []
    else:
        bins = tone or []
    simplified = [{"bin": b.get("bin"), "count": b.get("count") or 0} for b in bins]
    return {"bins": simplified, "count": len(simplified)}


@app.tool("extract_timeline_points")
async def tool_extract_timeline_points(path: str) -> dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        obj = json.load(f)
    rows = []
    for series in obj.get("timeline", []) or []:
        for p in series.get("data", []) or []:
            rows.append({
                "series": series.get("series"),
                "date": p.get("date") or p.get("datetime"),
                "value": p.get("value"),
            })
    return {"rows": rows, "count": len(rows)}


@app.tool("thin_geojson_points")
async def tool_thin_geojson_points(
    path: str,
    precision: int = 2,
    max_per_cell: int = 50,
    max_total: Optional[int] = None,
) -> dict[str, Any]:
    """Thin a GeoJSON FeatureCollection of Point features by grid cell.

    - precision: number of decimal places to round lon/lat for cell ID
    - max_per_cell: cap of points retained per grid cell
    - max_total: optional global cap on total points retained (non-point features always retained)
    """
    obj = json.load(open(path, "r", encoding="utf-8"))
    features = obj.get("features", []) or []
    cells: dict[tuple[float, float], list[dict[str, Any]]] = {}
    non_points: list[dict[str, Any]] = []
    for feat in features:
        geom = (feat or {}).get("geometry") or {}
        if (geom.get("type") == "Point") and isinstance(geom.get("coordinates"), (list, tuple)):
            try:
                lon, lat = geom["coordinates"][:2]
                cell = (round(float(lon), precision), round(float(lat), precision))
                bucket = cells.setdefault(cell, [])
                if len(bucket) < max_per_cell:
                    bucket.append(feat)
            except Exception:
                continue
        else:
            non_points.append(feat)

    kept_points: list[dict[str, Any]] = []
    for bucket in cells.values():
        kept_points.extend(bucket)

    if max_total is not None and isinstance(max_total, int) and max_total > 0:
        if len(kept_points) > max_total:
            kept_points = random.sample(kept_points, max_total)

    thinned = {
        "type": "FeatureCollection",
        "features": non_points + kept_points,
    }

    original_points = sum(1 for f in features if (f.get("geometry") or {}).get("type") == "Point")
    return {
        "feature_collection": thinned,
        "summary": {
            "original_features": len(features),
            "original_points": original_points,
            "kept_features": len(thinned["features"]),
            "kept_points": len(kept_points),
            "precision": precision,
            "max_per_cell": max_per_cell,
            "max_total": max_total,
        },
    }


@app.tool("summarize_choropleth")
async def tool_summarize_choropleth(
    path: str,
    id_property: Optional[str] = None,
    name_property: Optional[str] = None,
    count_property: Optional[str] = None,
    top_n: Optional[int] = None,
    normalize: bool = False,
) -> dict[str, Any]:
    """Summarize a GeoJSON FeatureCollection into choropleth-ready rows.

    Heuristics choose ID/Name/Count properties if not specified. Outputs rows ordered by count desc.
    If normalize=True, adds share = count / total_count.
    """
    obj = json.load(open(path, "r", encoding="utf-8"))
    features = obj.get("features", []) or []
    id_keys = [k for k in [id_property, "countrycode", "adm1code", "adm2code", "code", "id", "geo"] if k]
    name_keys = [k for k in [name_property, "name", "country", "adm1", "adm2", "label", "title"] if k]
    count_keys = [k for k in [count_property, "count", "value", "sum", "size"] if k]

    agg: dict[str, dict[str, Any]] = {}
    total_count = 0.0

    def pick(props: dict[str, Any], keys: list[str]) -> Any:
        for k in keys:
            if k in props and props[k] not in (None, ""):
                return props[k]
        return None

    for feat in features:
        props = (feat or {}).get("properties") or {}
        id_val = pick(props, id_keys)
        name_val = pick(props, name_keys)
        cnt = pick(props, count_keys)
        try:
            cnt_f = float(cnt) if cnt is not None else 1.0
        except Exception:
            cnt_f = 1.0
        key = str(id_val if id_val is not None else name_val if name_val is not None else "_unknown")
        entry = agg.setdefault(key, {"id": key, "name": name_val, "count": 0.0})
        entry["count"] += cnt_f
        if entry.get("name") is None and name_val is not None:
            entry["name"] = name_val
        total_count += cnt_f

    rows = list(agg.values())
    rows.sort(key=lambda r: r.get("count", 0.0), reverse=True)
    if top_n and isinstance(top_n, int) and top_n > 0:
        rows = rows[:top_n]
    if normalize and total_count > 0:
        for r in rows:
            r["share"] = (r.get("count", 0.0) or 0.0) / total_count

    return {
        "rows": rows,
        "meta": {
            "feature_count": len(features),
            "unique_ids": len(agg),
            "total_count": total_count,
            "id_property": id_property,
            "name_property": name_property,
            "count_property": count_property,
        },
    }


@app.tool("export_choropleth_csv")
async def tool_export_choropleth_csv(
    path: str,
    out_csv: Optional[str] = None,
    id_property: Optional[str] = None,
    name_property: Optional[str] = None,
    count_property: Optional[str] = None,
    normalize: bool = False,
) -> dict[str, Any]:
    """Export a choropleth summary CSV from a GeoJSON FeatureCollection."""
    summary = await tool_summarize_choropleth(
        path=path,
        id_property=id_property,
        name_property=name_property,
        count_property=count_property,
        normalize=normalize,
    )
    rows = summary.get("rows", [])
    base_dir = os.path.join(str(PROJECT_ROOT), "data", "api", "normalized")
    os.makedirs(base_dir, exist_ok=True)
    target = out_csv or os.path.join(base_dir, f"{Path(path).stem}__choropleth.csv")
    fieldnames = ["id", "name", "count"] + (["share"] if rows and "share" in rows[0] else [])
    with open(target, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k) for k in fieldnames})
    return {"status": "ok", "out_csv": target, "rows": len(rows)}


@app.tool("export_timeline_csv_from_file")
async def tool_export_timeline_csv_from_file(json_path: str, out_csv: Optional[str] = None) -> dict[str, Any]:
    """Export timeline rows from a saved JSON file to CSV."""
    extracted = await tool_extract_timeline_points(json_path)
    rows = extracted.get("rows", [])
    base_dir = os.path.join(str(PROJECT_ROOT), "data", "api", "normalized")
    os.makedirs(base_dir, exist_ok=True)
    target = out_csv or os.path.join(base_dir, f"{Path(json_path).stem}__timeline.csv")
    with open(target, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["series", "date", "value"])
        w.writeheader()
        w.writerows(rows)
    return {"status": "ok", "out_csv": target, "rows": len(rows)}


@app.tool("export_timeline_csv_from_query")
async def tool_export_timeline_csv_from_query(
    base_query: str,
    timespan: Optional[str] = None,
    resolution: Optional[str] = None,
    out_csv: Optional[str] = None,
) -> dict[str, Any]:
    """Run a timeline query and export its rows to CSV."""
    tl = await tool_doc_timeline(base_query=base_query, timespan=timespan, resolution=resolution)
    rows = tl.get("timeline", [])
    base_dir = os.path.join(str(PROJECT_ROOT), "data", "api", "normalized")
    os.makedirs(base_dir, exist_ok=True)
    safe_stem = "recipe_timeline"
    target = out_csv or os.path.join(base_dir, f"{safe_stem}__timeline.csv")
    with open(target, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["series", "date", "value"])
        w.writeheader()
        w.writerows(rows)
    return {"status": "ok", "out_csv": target, "rows": len(rows)}


@app.tool("recipe_fetch_normalize_summarize")
async def tool_recipe_fetch_normalize_summarize(
    base_query: str,
    timespan: str = "1w",
    maxrecords: int = 50,
    sort: Optional[str] = None,
    geo_level: str = "country",
    out_prefix: str = "recipe",
) -> dict[str, Any]:
    """Opinionated pipeline: fetch artlist/timeline and geo aggregation, normalize and export summaries.

    Outputs:
      - data/api/{out_prefix}_artlist.json
      - data/api/{out_prefix}_timeline.json
      - data/api/{out_prefix}_geo_{geo_level}.geojson
      - data/api/normalized/* CSVs including a choropleth for the geo output
    """
    # Ensure output dir
    api_dir = os.path.join(str(PROJECT_ROOT), "data", "api")
    os.makedirs(api_dir, exist_ok=True)

    # DOC artlist
    artlist = _doc_query(query=base_query, mode="artlist", timespan=timespan, maxrecords=maxrecords, sort=sort, format="json")
    artlist_path = os.path.join(api_dir, f"{out_prefix}_artlist.json")
    _save_json(artlist, artlist_path)

    # DOC timeline
    timeline = _doc_query(query=base_query, mode="timelinevol", timespan=timespan, format="json")
    timeline_path = os.path.join(api_dir, f"{out_prefix}_timeline.json")
    _save_json(timeline, timeline_path)

    # GEO aggregation
    if geo_level not in {"country", "adm1", "sourcecountry"}:
        geo_level = "country"
    geo = _geo_query(query=base_query, mode=geo_level, format="geojson")
    geo_path = os.path.join(api_dir, f"{out_prefix}_geo_{geo_level}.geojson")
    _save_json(geo, geo_path)

    # Normalize all present JSON files
    _normalize_all()

    # Export choropleth CSV from geo output
    choropleth = await tool_export_choropleth_csv(geo_path)

    # Export timeline CSV from timeline JSON
    tl_csv = await tool_export_timeline_csv_from_file(timeline_path)

    return {
        "status": "ok",
        "artlist_path": artlist_path,
        "timeline_path": timeline_path,
        "geo_path": geo_path,
        "choropleth_csv": choropleth.get("out_csv"),
        "timeline_csv": tl_csv.get("out_csv"),
    }


@app.tool("orchestrate")
async def tool_orchestrate(
    base_query: str,
    timespan: str = "3d",
    maxrecords: int = 25,
    sort: Optional[str] = "datedesc",
    domain: Optional[str] = None,
    sourcecountry: Optional[str] = None,
    geo_level: str = "auto",
    out_prefix: str = "orchestrated",
    include_points: bool = False,
    thin_precision: int = 2,
    thin_max_per_cell: int = 20,
    thin_max_total: Optional[int] = 3000,
) -> dict[str, Any]:
    """Orchestrate multi-step analysis with optional filters and chosen geo level.

    - Accepts domain and/or sourcecountry filters (applied to DOC artlist query)
    - Chooses geo level automatically if geo_level="auto" (domain→adm1, sourcecountry→country, else country)
    - Returns file paths for JSON/CSV artifacts and optional thinned point GeoJSON
    """
    api_dir = os.path.join(str(PROJECT_ROOT), "data", "api")
    os.makedirs(api_dir, exist_ok=True)

    # Build filtered query for DOC
    q = _build_filter_query(
        base_query,
        domain=domain,
        sourcecountry=sourcecountry,
    )

    # Decide geo level
    chosen_geo = geo_level
    if chosen_geo == "auto":
        if domain:
            chosen_geo = "adm1"
        elif sourcecountry:
            chosen_geo = "country"
        else:
            chosen_geo = "country"
    if chosen_geo not in {"country", "adm1", "sourcecountry"}:
        chosen_geo = "country"

    # DOC artlist with filters
    artlist = _doc_query(query=q, mode="artlist", timespan=timespan, maxrecords=maxrecords, sort=sort, format="json")
    artlist_path = os.path.join(api_dir, f"{out_prefix}_artlist.json")
    _save_json(artlist, artlist_path)

    # DOC timeline for the same base query (unfiltered timeline for broader trend)
    timeline = _doc_query(query=base_query, mode="timelinevol", timespan=timespan, format="json")
    timeline_path = os.path.join(api_dir, f"{out_prefix}_timeline.json")
    _save_json(timeline, timeline_path)

    # GEO aggregation on chosen level
    geo = _geo_query(query=base_query, mode=chosen_geo, format="geojson")
    geo_path = os.path.join(api_dir, f"{out_prefix}_geo_{chosen_geo}.geojson")
    _save_json(geo, geo_path)

    # Normalize any JSONs present
    _normalize_all()

    # Exports
    choropleth = await tool_export_choropleth_csv(geo_path)
    tl_csv = await tool_export_timeline_csv_from_file(timeline_path)

    # Optionally fetch point Geo and thin
    point_geo_path = None
    point_geo_thin_path = None
    thin_summary: Optional[dict[str, Any]] = None
    if include_points:
        point = _geo_query(query=base_query, mode="pointdata", format="geojson")
        point_geo_path = os.path.join(api_dir, f"{out_prefix}_geo_point.geojson")
        _save_json(point, point_geo_path)
        th = await tool_thin_geojson_points(point_geo_path, precision=thin_precision, max_per_cell=thin_max_per_cell, max_total=thin_max_total)
        point_geo_thin_path = os.path.join(api_dir, f"{out_prefix}_geo_point_thin.geojson")
        with open(point_geo_thin_path, "w", encoding="utf-8") as f:
            json.dump(th["feature_collection"], f)
        thin_summary = th.get("summary")

    return {
        "status": "ok",
        "artlist_path": artlist_path,
        "timeline_path": timeline_path,
        "geo_path": geo_path,
        "choropleth_csv": choropleth.get("out_csv"),
        "timeline_csv": tl_csv.get("out_csv"),
        "geo_level": chosen_geo,
        "point_geo_path": point_geo_path,
        "point_geo_thin_path": point_geo_thin_path,
        "point_thin_summary": thin_summary,
    }

@app.tool("read_scraped_docs")
async def tool_read_scraped_docs(kind: str = "markdown") -> dict[str, Any]:
    base = os.path.join(str(PROJECT_ROOT), "data")
    if kind == "markdown":
        path = os.path.join(base, "gdelt_documentation.md")
        try:
            text = open(path, "r", encoding="utf-8").read()
        except Exception:
            text = ""
        return {"path": path, "chars": len(text), "text": text[:20000]}
    if kind == "json":
        path = os.path.join(base, "gdelt_documentation.json")
        try:
            obj = json.load(open(path, "r", encoding="utf-8"))
        except Exception:
            obj = {}
        return {"path": path, "keys": list(obj.keys()), "root_children": len(obj.get("children", []) or [])}
    if kind == "subpages_index":
        path = os.path.join(base, "subpages", "index.json")
        try:
            obj = json.load(open(path, "r", encoding="utf-8"))
        except Exception:
            obj = []
        return {"path": path, "entries": len(obj)}
    return {"error": "unknown-kind"}


@app.resource(
    uri="gdelt://docs/markdown",
    name="GDELT Documentation (Markdown)",
    title="GDELT Docs Markdown",
    description="Top-level scraped documentation markdown",
    mime_type="text/markdown",
)
def resource_docs_markdown():
    path = os.path.join(str(PROJECT_ROOT), "data", "gdelt_documentation.md")
    try:
        text = open(path, "r", encoding="utf-8").read()
    except Exception:
        text = ""
    return text


@app.resource(
    uri="gdelt://docs/json",
    name="GDELT Documentation (JSON)",
    title="GDELT Docs JSON",
    description="Top-level scraped documentation as structured JSON",
    mime_type="application/json",
)
def resource_docs_json():
    path = os.path.join(str(PROJECT_ROOT), "data", "gdelt_documentation.json")
    try:
        obj = json.load(open(path, "r", encoding="utf-8"))
    except Exception:
        obj = {}
    return json.dumps(obj)


@app.resource(
    uri="gdelt://docs/subpages-index",
    name="GDELT Docs Subpages Index",
    title="GDELT Docs Subpages Index",
    description="List of scraped documentation subpages",
    mime_type="application/json",
)
def resource_docs_subpages_index():
    path = os.path.join(str(PROJECT_ROOT), "data", "subpages", "index.json")
    try:
        items = json.load(open(path, "r", encoding="utf-8"))
    except Exception:
        items = []
    return json.dumps(items)


# -----------------------------
# Additional tools informed by scraped GDELT DOC 2.0 capabilities
# -----------------------------

def _norm_tone_cmp(value: Any) -> str | None:
    """Normalize a tone threshold into GDELT comparator form, e.g. '>5', '<-5'.

    Accepts ">5", "<-5", "5" (assumed >), or numbers (assumed >).
    """
    if value is None:
        return None
    s = str(value).strip()
    if not s:
        return None
    if s[0] in "<>=":
        return s
    return f">{s}"


def _build_filter_query(
    base_query: str,
    *,
    domain: str | None = None,
    domainis: str | None = None,
    site: str | None = None,  # back-compat alias; GDELT has no site: operator -> exact domain
    sourcecountry: str | None = None,
    country: str | None = None,
    sourcelang: str | None = None,
    language: str | None = None,  # back-compat alias; correct operator is sourcelang:
    theme: str | None = None,
    tone: str | None = None,
    toneabs: str | None = None,
    imagetag: str | None = None,
    imagewebtag: str | None = None,
    imageocrmeta: str | None = None,
    imagetopic: str | None = None,  # back-compat alias -> imagewebtag
    repeat: tuple[int, str] | None = None,
    near: tuple[int, str] | None = None,
    exclude: list[str] | None = None,
) -> str:
    """Compose a valid GDELT DOC 2.0 query string from structured filters.

    Only emits operators that the DOC 2.0 API actually supports (validated against
    the live API): domain, domainis, sourcecountry, country, sourcelang, theme,
    tone, toneabs, imagetag, imagewebtag, imageocrmeta, repeatN, nearN, and '-'
    exclusions. The legacy ``language``/``site``/``imagetopic`` kwargs are mapped to
    their correct operators (``sourcelang``/``domainis``/``imagewebtag``).
    """
    parts: list[str] = []
    if base_query:
        bq = base_query.strip()
        if " OR " in bq.upper() and not (bq.startswith("(") and bq.endswith(")")):
            parts.append(f"({bq})")
        elif bq:
            parts.append(bq)
    if domain:
        parts.append(f"domain:{domain}")
    if domainis or site:
        parts.append(f"domainis:{domainis or site}")
    if sourcecountry:
        parts.append(f"sourcecountry:{sourcecountry}")
    if country:
        parts.append(f"country:{country}")
    lang = sourcelang or language
    if lang:
        parts.append(f"sourcelang:{lang}")
    if theme:
        parts.append(f"theme:{theme}")
    tone_cmp = _norm_tone_cmp(tone)
    if tone_cmp:
        parts.append(f"tone{tone_cmp}")
    toneabs_cmp = _norm_tone_cmp(toneabs)
    if toneabs_cmp:
        parts.append(f"toneabs{toneabs_cmp}")
    if imagetag:
        parts.append(f'imagetag:"{imagetag}"')
    iwt = imagewebtag or imagetopic
    if iwt:
        parts.append(f'imagewebtag:"{iwt}"')
    if imageocrmeta:
        parts.append(f'imageocrmeta:"{imageocrmeta}"')
    if repeat and isinstance(repeat, tuple) and len(repeat) == 2:
        n, word = repeat
        parts.append(f'repeat{max(1, int(n))}:"{word}"')
    if near and isinstance(near, tuple) and len(near) == 2:
        n, phrase = near
        parts.append(f'near{max(1, int(n))}:"{phrase}"')
    for ex in exclude or []:
        ex = str(ex).strip()
        if ex:
            parts.append(ex if ex.startswith("-") else f"-{ex}")
    return " ".join(parts)


@app.tool("doc_search")
async def tool_doc_search(
    base_query: str,
    mode: str = "artlist",
    timespan: str | None = None,
    startdatetime: str | None = None,
    enddatetime: str | None = None,
    maxrecords: int | None = 50,
    sort: str | None = None,
    domain: str | None = None,
    domainis: str | None = None,
    sourcecountry: str | None = None,
    country: str | None = None,
    sourcelang: str | None = None,
    theme: str | None = None,
    tone: str | None = None,
    toneabs: str | None = None,
    imagetag: str | None = None,
    imagewebtag: str | None = None,
    imageocrmeta: str | None = None,
    repeat_num: int | None = None,
    repeat_word: str | None = None,
    near_num: int | None = None,
    near_phrase: str | None = None,
    exclude: list[str] | None = None,
) -> dict[str, Any]:
    """Enhanced DOC 2.0 search with the full set of validated GDELT operators.

    Filters: domain/domainis, sourcecountry (FIPS), country, sourcelang, theme
    (GKG theme code), tone (">5"/"<-5"), toneabs, imagetag/imagewebtag/imageocrmeta
    (image modes only), repeat (word repeated N+ times), near (words within N), and
    exclude (list of operators/words to negate, e.g. ["sourcelang:spanish"]).
    """
    near = (near_num, near_phrase) if near_num and near_phrase else None
    repeat = (repeat_num, repeat_word) if repeat_num and repeat_word else None
    q = _build_filter_query(
        base_query,
        domain=domain,
        domainis=domainis,
        sourcecountry=sourcecountry,
        country=country,
        sourcelang=sourcelang,
        theme=theme,
        tone=tone,
        toneabs=toneabs,
        imagetag=imagetag,
        imagewebtag=imagewebtag,
        imageocrmeta=imageocrmeta,
        repeat=repeat,
        near=near,
        exclude=exclude,
    )
    return _doc_query(
        query=q,
        mode=mode,
        timespan=timespan,
        startdatetime=startdatetime,
        enddatetime=enddatetime,
        maxrecords=maxrecords,
        sort=sort,
        format="json",
    )


def _compact_article(a: dict[str, Any]) -> dict[str, Any]:
    return {
        "title": a.get("title"),
        "url": a.get("url"),
        "domain": a.get("domain"),
        "sourcecountry": a.get("sourcecountry"),
        "language": a.get("language"),
        "seendate": a.get("seendate"),
        "socialimage": a.get("socialimage"),
    }


@app.tool("doc_articles")
async def tool_doc_articles(
    base_query: str,
    timespan: str | None = "1d",
    maxrecords: int | None = 25,
    sort: str | None = "datedesc",
    domain: str | None = None,
    domainis: str | None = None,
    sourcecountry: str | None = None,
    country: str | None = None,
    sourcelang: str | None = None,
    theme: str | None = None,
    tone: str | None = None,
    near_num: int | None = None,
    near_phrase: str | None = None,
    exclude: list[str] | None = None,
    dedupe: bool = True,
) -> dict[str, Any]:
    """Agent-friendly article search: returns a compact, deduped list of articles.

    Far cheaper on context than raw doc_query/doc_search because it strips the
    response down to title/url/domain/country/language/date and (optionally)
    removes duplicate URLs. Use this instead of doc_query for "find me articles".
    Supports domain/domainis, sourcecountry (FIPS), country, sourcelang, theme
    (GKG code), tone (">5"/"<-5"), near, and exclude (list of negated operators).
    """
    near = (near_num, near_phrase) if near_num and near_phrase else None
    q = _build_filter_query(
        base_query,
        domain=domain,
        domainis=domainis,
        sourcecountry=sourcecountry,
        country=country,
        sourcelang=sourcelang,
        theme=theme,
        tone=tone,
        near=near,
        exclude=exclude,
    )
    try:
        obj = _doc_query(
            query=q, mode="artlist", timespan=timespan, maxrecords=maxrecords, sort=sort, format="json"
        )
    except Exception as e:
        return {"query": q, "articles": [], "count": 0, "error": str(e)}

    arts = obj.get("articles", []) or []
    seen: set[str] = set()
    rows: list[dict[str, Any]] = []
    for a in arts:
        if dedupe:
            url = (a.get("url") or "").strip()
            if url and url in seen:
                continue
            if url:
                seen.add(url)
        rows.append(_compact_article(a))
    return {"query": q, "count": len(rows), "articles": rows}


@app.tool("gdelt_capabilities")
async def tool_gdelt_capabilities() -> dict[str, Any]:
    """Self-describing help: lists the most useful tools, DOC/GEO/TV modes, filters and examples.

    Call this first if you're unsure which tool to use or how to phrase a GDELT query.
    """
    return {
        "summary": "GDELT 2.0 toolkit (DOC article/image/timeline, GEO mapping, TV news).",
        "recommended_tools": {
            "find_articles": "doc_articles (compact) or doc_search (raw)",
            "trend_over_time": "doc_timeline (mode=vol/tone/volraw/lang/sourcecountry, resolution=day/hour)",
            "compare_trends": "doc_compare_timeline",
            "average_sentiment_over_time": "doc_timeline (mode=tone)",
            "emotional_tone_distribution": "doc_tonechart",
            "top_terms": "doc_wordcloud",
            "images": "doc_imagecollageinfo",
            "map_by_country": "geo_country (GeoJSON) then summarize_choropleth",
            "map_points": "geo_query(mode=point) then thin_geojson_points",
            "tv_news": "tv_query (modes timelinevol/clipgallery/stationchart)",
            "one_shot_pipeline": "orchestrate / recipe_fetch_normalize_summarize",
            "discover_valid_codes": "gdelt_lookup (gkgthemes/imagetags/imagewebtags/languages)",
            "build_safe_query": "suggest_doc_query",
        },
        "doc_modes": [
            "artlist", "imagecollageinfo", "timelinevol", "timelinevolraw", "timelinevolinfo",
            "timelinetone", "timelinelang", "timelinesourcecountry", "tonechart", "wordcloud",
            "wordcloudimagetags", "wordcloudimagewebtags",
        ],
        "geo_modes": ["pointdata", "pointheatmap", "country", "adm1", "sourcecountry", "imagepointdata", "imagecountry", "imagesourcecountry"],
        "geo_note": "GEO modes differ from DOC and there is NO adm2 (finest is adm1). GDELT's GEO endpoint can be intermittently unavailable (404); DOC is unaffected.",
        "tv_modes": ["timelinevol", "timelinevolnorm", "clipgallery", "stationchart", "wordcloud"],
        "filters": {
            "domain": "domain:nytimes.com (substring match)",
            "domainis": "domainis:un.org (exact domain match)",
            "sourcecountry": "sourcecountry:france or FIPS code (e.g. US)",
            "country": "country:US (location mentioned in the article)",
            "sourcelang": "sourcelang:spanish or 3-letter code (NOT 'language:')",
            "theme": "theme:TERROR (GKG theme code; discover via gdelt_lookup gkgthemes)",
            "tone": 'tone>5 (positive) / tone<-5 (negative)',
            "toneabs": "toneabs>10 (emotional) / toneabs<1 (neutral)",
            "near": 'near20:"climate summit" (all words within N tokens)',
            "repeat": 'repeat3:"climate" (word must appear >=N times)',
            "image": 'imagetag:"flood" / imagewebtag:"drone" / imageocrmeta:"text" (image modes only)',
            "exclude": 'prefix with - to negate, e.g. -sourcelang:spanish',
            "phrase": 'wrap exact phrases in double quotes',
        },
        "invalid_operators_avoid": ["language: (use sourcelang:)", "site: (use domainis:)", "imagetopic: (use imagewebtag:)"],
        "timespan_examples": ["15min", "12h", "1d", "3d", "1w", "1m", "1y"],
        "sort_options": ["datedesc", "dateasc", "tonedesc", "toneasc", "hybridrel"],
        "constraints": {
            "rate_limit": "GDELT allows ~1 request / 5s; this server auto-throttles so calls may pause a few seconds.",
            "coverage_window": "DOC API covers a rolling ~3 months (back to Jan 2017 for some history).",
            "maxrecords": "capped at 250 by the DOC API.",
        },
        "tips": [
            "Prefer doc_articles for article discovery to keep responses small.",
            "Use sourcelang (not language) and domainis (not site) - those operators were validated against the live API.",
            "Discover valid theme/tag/language codes with gdelt_lookup before filtering.",
            "Use FIPS country codes for sourcecountry/country (get_lookup kind=fips_country).",
            "For OR queries wrap the group in parentheses, e.g. (drought OR wildfire).",
        ],
    }


@app.tool("doc_wordcloud")
async def tool_doc_wordcloud(
    base_query: str,
    timespan: str | None = None,
    maxterms: int | None = 100,
) -> dict[str, Any]:
    """Return top terms from DOC 2.0 wordcloud mode.

    GDELT's plain text word cloud is rendered as an HTML image and does not emit
    JSON; this tries the JSON-capable image-tag word cloud modes instead. For
    text word frequencies, prefer analyzing doc_articles titles client-side.
    """
    q = _build_filter_query(base_query)
    obj = None
    last_err = None
    for m in ("wordcloudimagetags", "wordcloudimagewebtags", "wordcloudenglish", "wordcloud"):
        try:
            obj = _doc_query(query=q, mode=m, timespan=timespan, format="json")
            break
        except Exception as e:  # noqa: BLE001
            last_err = e
            continue
    if obj is None:
        return {"terms": [], "error": f"wordcloud-unavailable (HTML-only modes): {last_err}"}
    terms = obj.get("wordcloud", []) or obj.get("cloud", []) or obj.get("tags", []) or []
    simplified: list[dict[str, Any]] = []
    for t in terms[: maxterms or 100]:
        word = t.get("word") or t.get("label") or t.get("text")
        weight = t.get("size") or t.get("weight") or t.get("count")
        simplified.append({"term": word, "weight": weight})
    return {"terms": simplified}


@app.tool("doc_tonechart")
async def tool_doc_tonechart(
    base_query: str,
    timespan: str | None = None,
) -> dict[str, Any]:
    """Return tonechart data for a query, normalized to simple bins."""
    q = _build_filter_query(base_query)
    try:
        obj = _doc_query(query=q, mode="tonechart", timespan=timespan, format="json")
    except Exception as e:
        return {"bins": [], "error": f"tonechart-unavailable: {e}"}
    # tonechart may be either dict with bins or array
    tone = obj.get("tonechart", [])
    bins = tone.get("bins", []) if isinstance(tone, dict) else (tone or [])
    simplified = [{"bin": b.get("bin"), "count": b.get("count") or 0} for b in bins if isinstance(b, dict)]
    total = sum(x.get("count", 0) for x in simplified)
    return {"bins": simplified, "total": total}


# -----------------------------
# Additional helper tools
# -----------------------------

def _extract_image_cards_from_imagecollage(obj: dict[str, Any]) -> list[dict[str, Any]]:
    cards: list[dict[str, Any]] = []
    if not isinstance(obj, dict):
        return cards
    pools: list[Any] = []
    for key in ["imagecollage", "images", "imagegallery", "cards", "results", "data"]:
        val = obj.get(key)
        if isinstance(val, list):
            pools.extend(val)
    for item in pools:
        if not isinstance(item, dict):
            continue
        img = None
        for k in ["imgurl", "imageurl", "image", "thumb", "thumbnail", "src", "url"]:
            v = item.get(k)
            if isinstance(v, str) and v.startswith("http"):
                img = v
                break
        if not img:
            continue
        title = item.get("title") or item.get("label") or item.get("headline") or item.get("caption") or ""
        link = item.get("articleurl") or item.get("url") or item.get("link") or ""
        domain = ""
        try:
            from urllib.parse import urlparse as _urlparse
            domain = _urlparse(link).netloc if link else ""
        except Exception:
            domain = ""
        cards.append({"image": img, "title": str(title), "url": str(link), "domain": domain})
    return cards


@app.tool("doc_imagecollageinfo")
async def tool_doc_imagecollageinfo(base_query: str, timespan: Optional[str] = None, maxitems: Optional[int] = 50) -> dict[str, Any]:
    """Fetch imagecollageinfo and return simplified image cards (image/title/url/domain)."""
    q = _build_filter_query(base_query)
    obj = _doc_query(query=q, mode="imagecollageinfo", timespan=timespan, format="json")
    cards = _extract_image_cards_from_imagecollage(obj)
    if isinstance(maxitems, int) and maxitems > 0:
        cards = cards[: maxitems]
    return {"cards": cards, "count": len(cards)}


@app.tool("validate_timespan")
async def tool_validate_timespan(timespan: str) -> dict[str, Any]:
    """Validate and normalize GDELT timespan like 1d, 3w, 2m, 1y, 12h."""
    s = (timespan or "").strip().lower()
    if not re.fullmatch(r"\d+\s*[hdwmy]", s):
        return {"ok": False, "normalized": None, "error": "invalid-timespan"}
    s = re.sub(r"\s+", "", s)
    return {"ok": True, "normalized": s}


@app.tool("geo_summarize_share")
async def tool_geo_summarize_share(path: str, top_n: Optional[int] = None) -> dict[str, Any]:
    """Summarize a GeoJSON FeatureCollection into normalized shares suitable for choropleth."""
    summary = await tool_summarize_choropleth(path, top_n=top_n, normalize=True)
    return summary


@app.tool("doc_compare_timeline")
async def tool_doc_compare_timeline(
    base_query_a: str,
    base_query_b: str,
    timespan: Optional[str] = None,
    resolution: Optional[str] = None,
) -> dict[str, Any]:
    """Compare timelinevol outputs for two queries and return aligned rows."""
    ta = await tool_doc_timeline(base_query=base_query_a, timespan=timespan, resolution=resolution)
    tb = await tool_doc_timeline(base_query=base_query_b, timespan=timespan, resolution=resolution)
    return {"a": ta.get("timeline", []), "b": tb.get("timeline", [])}


@app.tool("export_wordcloud_csv")
async def tool_export_wordcloud_csv(base_query: str, timespan: Optional[str] = None, out_csv: Optional[str] = None) -> dict[str, Any]:
    """Run wordcloud and export rows to CSV under data/api/normalized/."""
    wc = await tool_doc_wordcloud(base_query=base_query, timespan=timespan, maxterms=200)
    rows = wc.get("terms", [])
    base_dir = os.path.join(str(PROJECT_ROOT), "data", "api", "normalized")
    os.makedirs(base_dir, exist_ok=True)
    def _slug(s: str) -> str:
        return re.sub(r"[^a-zA-Z0-9_]+", "_", (s or "wordcloud").strip())[:60]
    target = out_csv or os.path.join(base_dir, f"{_slug(base_query)}__wordcloud.csv")
    with open(target, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["term", "weight"])
        w.writeheader()
        for r in rows:
            w.writerow({"term": r.get("term"), "weight": r.get("weight")})
    return {"status": "ok", "out_csv": target, "rows": len(rows)}


_TIMELINE_MODES = {
    "vol": "timelinevol",
    "volraw": "timelinevolraw",
    "raw": "timelinevolraw",
    "tone": "timelinetone",
    "lang": "timelinelang",
    "language": "timelinelang",
    "sourcecountry": "timelinesourcecountry",
    "country": "timelinesourcecountry",
}


@app.tool("doc_timeline")
async def tool_doc_timeline(
    base_query: str,
    timespan: str | None = None,
    resolution: str | None = None,
    mode: str = "vol",
    domain: str | None = None,
    sourcecountry: str | None = None,
    sourcelang: str | None = None,
    theme: str | None = None,
    tone: str | None = None,
    include_raw: bool = False,
) -> dict[str, Any]:
    """Return timeline points for a query as flat rows.

    mode: vol (% of coverage), volraw (raw counts + norm), tone (avg sentiment),
    lang (volume broken out by language), sourcecountry (volume by publishing
    country). Multi-series modes (lang/sourcecountry) return one row per series
    per timestep. resolution controls granularity. Set include_raw=True only if
    you need the full untrimmed API payload (large).
    """
    api_mode = _TIMELINE_MODES.get(mode.lower(), mode)
    q = _build_filter_query(
        base_query,
        domain=domain,
        sourcecountry=sourcecountry,
        sourcelang=sourcelang,
        theme=theme,
        tone=tone,
    )
    obj = _doc_query(query=q, mode=api_mode, timespan=timespan, format="json", resolution=resolution)
    rows: list[dict[str, Any]] = []
    for series in obj.get("timeline", []) or []:
        sname = series.get("series")
        for p in series.get("data", []) or []:
            rows.append(
                {
                    "series": sname,
                    "date": p.get("date") or p.get("datetime"),
                    "value": p.get("value"),
                    "norm": p.get("norm"),
                }
            )
    out: dict[str, Any] = {"mode": api_mode, "query": q, "count": len(rows), "timeline": rows}
    if include_raw:
        out["raw"] = obj
    return out


@app.tool("build_article_graph")
async def tool_build_article_graph(path: str) -> dict[str, Any]:
    """Build a simple knowledge graph (domains -> sourcecountries) from an artlist JSON file."""
    obj = json.load(open(path, "r", encoding="utf-8"))
    arts = obj.get("articles", []) or []
    nodes: dict[str, dict[str, Any]] = {}
    edges: dict[tuple[str, str], int] = {}
    for a in arts:
        domain = (a.get("domain") or "").lower()
        country = (a.get("sourcecountry") or "").upper()
        if domain:
            nodes.setdefault(domain, {"id": domain, "type": "domain", "count": 0})
            nodes[domain]["count"] += 1
        if country:
            nodes.setdefault(country, {"id": country, "type": "country", "count": 0})
            nodes[country]["count"] += 1
        if domain and country:
            edges[(domain, country)] = edges.get((domain, country), 0) + 1
    edge_list = [{"source": s, "target": t, "weight": w} for (s, t), w in edges.items()]
    return {"nodes": list(nodes.values()), "edges": edge_list}


# -----------------------------
# Subpages-powered documentation helpers
# -----------------------------

SUBPAGES_DIR = os.path.join(str(PROJECT_ROOT), "data", "subpages")


@app.tool("list_subpages")
async def tool_list_subpages() -> dict[str, Any]:
    """List scraped documentation subpages from data/subpages/index.json."""
    index_path = os.path.join(SUBPAGES_DIR, "index.json")
    try:
        items = json.load(open(index_path, "r", encoding="utf-8"))
    except Exception:
        items = []
    return {"path": index_path, "count": len(items), "items": items[:100]}


def _find_subpage_paths(identifier: str) -> tuple[str | None, str | None]:
    """Resolve a subpage by URL substring or filename stem; return (md_path, json_path)."""
    index_path = os.path.join(SUBPAGES_DIR, "index.json")
    try:
        items = json.load(open(index_path, "r", encoding="utf-8"))
    except Exception:
        items = []
    ident_lower = identifier.lower()
    for it in items:
        url = (it.get("url") or "").lower()
        md = it.get("markdown_path")
        jj = it.get("json_path")
        if ident_lower in url or (md and ident_lower in os.path.basename(md).lower()) or (jj and ident_lower in os.path.basename(jj).lower()):
            return md, jj
    return None, None


@app.tool("read_subpage")
async def tool_read_subpage(identifier: str) -> dict[str, Any]:
    """Read a scraped subpage by URL substring or local filename stem; returns markdown and JSON (if present)."""
    md_path, json_path = _find_subpage_paths(identifier)
    md_text = None
    json_obj = None
    if md_path and os.path.exists(md_path):
        try:
            md_text = open(md_path, "r", encoding="utf-8").read()
        except Exception:
            md_text = None
    if json_path and os.path.exists(json_path):
        try:
            json_obj = json.load(open(json_path, "r", encoding="utf-8"))
        except Exception:
            json_obj = None
    return {"markdown_path": md_path, "json_path": json_path, "markdown": md_text, "json": json_obj}


@app.tool("search_subpages")
async def tool_search_subpages(query: str, max_results: int = 10) -> dict[str, Any]:
    """Naive full-text search across scraped markdown subpages; returns file paths and matched snippets."""
    results: list[dict[str, Any]] = []
    ql = query.lower()
    try:
        for root, _, files in os.walk(SUBPAGES_DIR):
            for fn in files:
                if not fn.endswith(".md"):
                    continue
                path = os.path.join(root, fn)
                try:
                    text = open(path, "r", encoding="utf-8").read()
                except Exception:
                    continue
                tl = text.lower()
                pos = tl.find(ql)
                if pos != -1:
                    start = max(0, pos - 80)
                    end = min(len(text), pos + len(query) + 80)
                    snippet = text[start:end].replace("\n", " ")
                    results.append({"path": path, "snippet": snippet})
                    if len(results) >= max_results:
                        raise StopIteration
    except StopIteration:
        pass
    return {"query": query, "results": results}


@app.tool("get_lookup")
async def tool_get_lookup(kind: str) -> dict[str, Any]:
    """Return the raw content of a GDELT lookup (from scraped docs) and a naive parsed mapping when possible.

    kind in {cameo_country, fips_country, cameo_eventcodes, cameo_goldsteinscale, cameo_type, cameo_ethnic, cameo_religion}
    """
    mapping_files = {
        "cameo_country": "www.gdeltproject.org__data__lookups__cameo.country.txt.md",
        "fips_country": "www.gdeltproject.org__data__lookups__fips.country.txt.md",
        "cameo_eventcodes": "www.gdeltproject.org__data__lookups__cameo.eventcodes.txt.md",
        "cameo_goldsteinscale": "www.gdeltproject.org__data__lookups__cameo.goldsteinscale.txt.md",
        "cameo_type": "www.gdeltproject.org__data__lookups__cameo.type.txt.md",
        "cameo_ethnic": "www.gdeltproject.org__data__lookups__cameo.ethnic.txt.md",
        "cameo_religion": "www.gdeltproject.org__data__lookups__cameo.religion.txt.md",
    }
    fn = mapping_files.get(kind)
    if not fn:
        return {"error": "unknown-kind"}
    path = os.path.join(SUBPAGES_DIR, fn)
    try:
        raw = open(path, "r", encoding="utf-8").read()
    except Exception:
        raw = ""
    # naive parse: lines like "USA United States" or "1.0 Something" – produce key/value tokens
    parsed: list[dict[str, str]] = []
    for line in raw.splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        parts = s.split()
        if len(parts) >= 2:
            key = parts[0]
            value = " ".join(parts[1:])
            parsed.append({"key": key, "value": value})
    return {"path": path, "raw_chars": len(raw), "items": parsed[:500]}


_LOOKUP_URLS = {
    "gkgthemes": "http://data.gdeltproject.org/api/v2/guides/LOOKUP-GKGTHEMES.TXT",
    "imagetags": "http://data.gdeltproject.org/api/v2/guides/LOOKUP-IMAGETAGS.TXT",
    "imagewebtags": "http://data.gdeltproject.org/api/v2/guides/LOOKUP-IMAGEWEBTAGS.TXT",
    "languages": "http://data.gdeltproject.org/api/v2/guides/LOOKUP-LANGUAGES.TXT",
}


def _lookup_cache_path(kind: str) -> str:
    d = os.path.join(str(PROJECT_ROOT), "data", "lookups")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, f"{kind}.txt")


@app.tool("gdelt_lookup")
async def tool_gdelt_lookup(
    kind: str,
    search: Optional[str] = None,
    limit: int = 50,
    refresh: bool = False,
) -> dict[str, Any]:
    """Look up valid GDELT codes for use in queries (cached on disk after first fetch).

    kind: gkgthemes (theme: codes), imagetags (imagetag:), imagewebtags
    (imagewebtag:), languages (sourcelang: codes/names). Always pass `search` for
    gkgthemes/imagetags (tens of thousands of entries) to filter; results are
    sorted by GDELT frequency so the most common codes come first.
    """
    kind = kind.lower().strip()
    url = _LOOKUP_URLS.get(kind)
    if not url:
        return {"error": "unknown-kind", "valid_kinds": sorted(_LOOKUP_URLS.keys())}
    path = _lookup_cache_path(kind)
    if refresh or not os.path.exists(path):
        try:
            import requests as _rq
            resp = _rq.get(url, timeout=60, headers={"User-Agent": "gdelt-mcp-client/2.0"})
            resp.raise_for_status()
            with open(path, "w", encoding="utf-8") as f:
                f.write(resp.text)
        except Exception as e:
            return {"error": f"fetch-failed: {e}", "url": url}
    items: list[dict[str, Any]] = []
    s = (search or "").lower()
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.rstrip("\n")
                if not line:
                    continue
                parts = line.split("\t")
                code = parts[0]
                val = parts[1] if len(parts) > 1 else None
                if s and s not in code.lower() and not (val and s in str(val).lower()):
                    continue
                count = None
                if val is not None and str(val).isdigit():
                    count = int(val)
                    items.append({"code": code, "count": count})
                else:
                    items.append({"code": code, "name": val})
    except Exception as e:
        return {"error": f"parse-failed: {e}", "path": path}
    if items and "count" in items[0]:
        items.sort(key=lambda x: x.get("count") or 0, reverse=True)
    total = len(items)
    return {"kind": kind, "search": search, "total_matches": total, "items": items[: max(1, limit)]}


@app.tool("suggest_doc_query")
async def tool_suggest_doc_query(
    base_query: str,
    domain: Optional[str] = None,
    domainis: Optional[str] = None,
    sourcecountry: Optional[str] = None,
    country: Optional[str] = None,
    sourcelang: Optional[str] = None,
    theme: Optional[str] = None,
    tone: Optional[str] = None,
    toneabs: Optional[str] = None,
    imagetag: Optional[str] = None,
    imagewebtag: Optional[str] = None,
    repeat_num: Optional[int] = None,
    repeat_word: Optional[str] = None,
    near_num: Optional[int] = None,
    near_phrase: Optional[str] = None,
    exclude: Optional[list[str]] = None,
) -> dict[str, Any]:
    """Build a validated DOC 2.0 query string from structured filters.

    Uses only operators confirmed valid against the live API and maps the
    correct ones (e.g. language -> sourcelang). Returns the final query plus notes.
    """
    notes: list[str] = []
    if tone and not str(tone).strip()[:1] in "<>=":
        notes.append("tone interpreted as a '>' threshold; pass '<-5' or '>5' explicitly to control direction")
    if (imagetag or imagewebtag) and "image" not in base_query.lower():
        notes.append("image operators only apply in image modes (imagecollageinfo / wordcloudimagetags)")
    q = _build_filter_query(
        base_query,
        domain=domain,
        domainis=domainis,
        sourcecountry=sourcecountry,
        country=country,
        sourcelang=sourcelang,
        theme=theme,
        tone=tone,
        toneabs=toneabs,
        imagetag=imagetag,
        imagewebtag=imagewebtag,
        repeat=(repeat_num, repeat_word) if repeat_num and repeat_word else None,
        near=(near_num, near_phrase) if near_num and near_phrase else None,
        exclude=exclude,
    )
    return {"query": q, "notes": notes}

@app.prompt("gdelt_helper")
def prompt_gdelt_helper():
    return (
        "You are connected to the GDELT 2.0 MCP server. Call gdelt_capabilities first if unsure which "
        "tool to use. For article discovery prefer doc_articles (compact, deduped) over raw doc_query. "
        "For time series use doc_timeline (mode=vol/tone/volraw/lang/sourcecountry, resolution=day/hour); "
        "compare two queries with doc_compare_timeline. For tone distribution use doc_tonechart; for top "
        "terms use doc_wordcloud; for images use doc_imagecollageinfo. For maps use geo_country/geo_adm1 then "
        "summarize_choropleth, or geo_query(mode=point) then thin_geojson_points. For TV news use tv_query. "
        "Discover valid theme/tag/language codes with gdelt_lookup. Use suggest_doc_query to build a query. "
        "VALID filters: domain:, domainis:, sourcecountry: (FIPS), country:, sourcelang: (NOT language:), "
        "theme:, tone>5/tone<-5, toneabs, near20:\"phrase\", repeat3:\"word\", and -prefix to exclude. "
        "Note: GDELT rate-limits to ~1 request/5s, so calls may pause briefly. Wrap OR groups in parentheses "
        "and exact phrases in double quotes."
    )

if __name__ == "__main__":
    asyncio.run(app.run_stdio_async())


