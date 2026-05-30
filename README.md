## GDELT Toolkit

[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/) [![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](./LICENSE) [![Data: GDELT](https://img.shields.io/badge/data-GDELT-orange.svg)](https://www.gdeltproject.org/)

A small Python toolkit for exploring the GDELT 2.0 ecosystem:

- **Query APIs**: Lightweight wrappers for the DOC 2.0, GEO 2.0, and TV APIs.
- **Run examples**: Ready-to-run scripts that fetch sample datasets into `data/api`.
- **Normalize outputs**: Convert JSON API responses to CSVs for quick analysis.
- **Scrape docs**: Fetch and structure the official documentation into Markdown and JSON for offline reference.


### Requirements

- Python 3.9+ (3.10+ recommended)
- Install dependencies:

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
```

Dependencies are pinned in `requirements.txt`:

- `requests` — HTTP client
- `beautifulsoup4`, `lxml` — HTML parsing for the docs scraper
- `markdownify` — HTML → Markdown conversion

Optional extras:

- `matplotlib` — for the example visualization below


### Project structure

- `gdelt_api.py` — API helpers: `doc_query`, `geo_query`, `tv_query`, plus `GdeltApiError` and `save_json`.
- `run_api_examples.py` — Example queries against DOC 2.0, saved to `data/api/*.json`.
- `run_geo_tv_examples.py` — Example GEO 2.0 (GeoJSON) and TV API queries.
- `run_doc_cli.py` — Minimal CLI wrapper for DOC 2.0 queries (JSON output).
- `parse_doc_outputs.py` — Normalizes example JSON into CSVs under `data/api/normalized`.
- `scrape_docs.py` — Scrapes official docs into `data/gdelt_documentation.md` and `data/gdelt_documentation.json`, plus subpages under `data/subpages`.
- `test_docs.py` — Quick checks/metrics for the scraped docs outputs.
- `data/` — Cached API responses, normalized CSVs, and scraped documentation artifacts.
 - `mcp/` — MCP server for GDELT (`mcp/gdelt_server.py`) and a sample server config.


### Quickstart

1) Run sample API queries (DOC 2.0)

```bash
python run_api_examples.py
# Outputs JSON files under data/api/, e.g. data/api/trump_tone_chart.json
```

2) Run GEO 2.0 and TV examples

```bash
python run_geo_tv_examples.py
# Writes GeoJSON/JSON into data/api/
```

3) Normalize example outputs to CSV

```bash
python parse_doc_outputs.py
# Writes CSVs to data/api/normalized/
```

4) Scrape the official documentation for offline reference

```bash
python scrape_docs.py
# Produces data/gdelt_documentation.md, data/gdelt_documentation.json
# and a set of structured subpages under data/subpages/
```

5) Inspect scraped docs quality/metrics

```bash
python test_docs.py
```


### Using the CLI for custom DOC 2.0 queries

`run_doc_cli.py` lets you issue ad‑hoc queries and save the JSON:

```bash
python run_doc_cli.py "\"climate change\"" \
  --mode artlist \
  --timespan 1d \
  --maxrecords 50 \
  --sort datedesc \
  --out data/api/doc_cli.json
```

Notes:

- Common DOC modes include `artlist`, `imagecollageinfo`, `timelinevol`, `timelinevolinfo`, `tonechart`, `wordcloud`, etc.
- Some modes are HTML-only. The helper auto-adjusts to JSON-capable equivalents when needed (e.g., `artgallery` → `artlist`, `imagegallery` → `imagecollageinfo`).


### Programmatic usage

```python
from gdelt_api import doc_query, geo_query, tv_query

articles = doc_query(query='"global warming"', mode='artlist', timespan='1d')
geo = geo_query(query='"climate change"', mode='country', format='geojson')
tv = tv_query(query='"climate change"', mode='timelinevol', timespan='3m')
```


### Example: visualize tone chart

Plot a simple bar chart from `data/api/trump_tone_chart.json` using matplotlib.

```bash
pip install matplotlib
```

```python
import json
import matplotlib.pyplot as plt

with open('data/api/trump_tone_chart.json', 'r', encoding='utf-8') as f:
    obj = json.load(f)

tone = obj.get('tonechart', [])
if isinstance(tone, dict):
    bins = tone.get('bins', []) or []
else:
    bins = tone or []

labels = []
counts = []
for b in bins:
    labels.append(str(b.get('bin')))
    counts.append(int(b.get('count') or 0))

# Attempt to sort by numeric bin if possible
try:
    sorted_pairs = sorted(zip(labels, counts), key=lambda x: float(x[0]))
    labels, counts = map(list, zip(*sorted_pairs))
except Exception:
    pass

plt.figure(figsize=(10, 4))
plt.bar(labels, counts, color='#4e79a7')
plt.title('Tone chart bins')
plt.xlabel('Bin')
plt.ylabel('Count')
plt.tight_layout()
plt.show()
```


### Data outputs

- API responses are written under `data/api/`.
- Normalized CSVs are written under `data/api/normalized/` with suffices like `__articles.csv`, `__timeline.csv`, `__tonechart.csv`.
- Scraped docs live in `data/gdelt_documentation.*` and `data/subpages/` (both Markdown and structured JSON).


### Tips and caveats

- Respect GDELT usage guidelines and avoid excessive request rates. The scraper includes a small delay between subpage requests.
- Network calls may fail transiently; rerun commands if you encounter HTTP errors.
- The GEO and TV endpoints may return non-JSON in some modes; helpers aim for JSON where available and return a best-effort wrapper otherwise.


### Troubleshooting

- **HTTP 4xx/5xx**: Check your query parameters, timespan, and try again later.
- **Empty or small outputs**: Reduce filters, expand `timespan`, or increase `maxrecords` for DOC 2.0.
- **Non-JSON responses**: Some modes only render HTML; switch to a JSON-capable mode as above.


### License

This project is licensed under the MIT License — see `LICENSE` for details.


### Attribution

This project is not affiliated with the GDELT Project. GDELT is a separate project; see the official site at `https://www.gdeltproject.org/` for authoritative documentation and terms.


### MCP server (Model Context Protocol)

This repo includes an MCP server exposing tools for DOC/GEO/TV queries, documentation scraping, and normalization.

- Entry point: `mcp/gdelt_server.py`
- Example server config: `mcp/gdelt.server.json`

Install the MCP SDK:

```bash
pip install mcp
```

Run the server (stdio):

```bash
python mcp/gdelt_server.py
```

Key tools (call `gdelt_capabilities` for the full, self-describing list):

- `gdelt_capabilities()` — lists recommended tools, DOC/GEO/TV modes, filters, and examples.
- `doc_articles(base_query, timespan="1d", maxrecords=25, ...)` — compact, deduped article search (preferred for agents; small responses).
- `doc_search(base_query, mode="artlist", ...)` — raw DOC 2.0 search with filters (domain/site/country/near/image).
- `doc_timeline(base_query, resolution="day")` / `doc_compare_timeline(a, b)` — time-series volume.
- `doc_tonechart(base_query)` / `doc_wordcloud(base_query)` / `doc_imagecollageinfo(base_query)`.
- `doc_query(query, mode="artlist", timespan=None, resolution=None, ...)` — low-level DOC 2.0 JSON.
- `geo_query(query, mode="pointdata")`, `geo_country/adm1/sourcecountry(...)` — GEO 2.0 GeoJSON. GEO uses different mode tokens than DOC (`pointdata` not `point`) and has **no adm2** level (finest is adm1); `geo_adm2` is kept for compatibility but returns adm1. GDELT's GEO endpoint is occasionally unavailable (HTTP 404) independent of the DOC API.
- `summarize_choropleth(path)` / `thin_geojson_points(path)` — turn GeoJSON into map-ready data.
- `tv_query(query, mode="timelinevol", station=None, ...)` — TV 2.0 (Internet Archive TV News).
- `orchestrate(...)` / `recipe_fetch_normalize_summarize(...)` — one-shot multi-step pipelines.
- `scrape_docs(max_pages=50)` — saves docs to `data/` and `data/subpages/`.
- `normalize_outputs()` — writes CSVs to `data/api/normalized/`.

Additional high-value tools:

- `doc_timeline(base_query, mode="vol"|"tone"|"volraw"|"lang"|"sourcecountry", resolution="day")` — volume, average tone, raw counts, or per-language / per-country breakdown over time.
- `gdelt_lookup(kind, search=...)` — discover valid codes for `theme:`, `imagetag:`, `imagewebtag:`, and `sourcelang:` (cached on disk; sorted by frequency).

Caveats validated against the live API: `doc_wordcloud` falls back across word-cloud modes because GDELT's plain text word cloud is an HTML image (no JSON); for text word frequencies, analyze `doc_articles` titles client-side.

The MCP layer adds:

- A **client-side rate limiter** (~1 request / 5s) plus a pooled HTTP session with retry/backoff
  (429/5xx, honoring `Retry-After`). GDELT throttles bursts hard, so tools auto-space requests;
  override with the `GDELT_MIN_REQUEST_INTERVAL` env var.
- **Validated query operators.** The filter builder emits only operators confirmed against the
  live API: `domain`/`domainis`, `sourcecountry`, `country`, `sourcelang` (the old `language:`
  was silently rejected by GDELT), `theme`, `tone`/`toneabs`, `near`, `repeat`, image operators,
  and `-` exclusions.
- JSON validation with clear errors (GDELT sometimes returns HTML error pages with HTTP 200).
- All `data/` paths resolved relative to the project root, so tools work regardless of the launch
  working directory. Configure the server with a `cwd` set to the project root (see `mcp/gdelt.server.json`).

Run the live API probe to validate operators/modes end-to-end (note: slow, ~5s/call due to rate limits):

```bash
python tests/probe_doc_api.py
```

Resources (via files saved on disk):

- `data/gdelt_documentation.md` (text/markdown)
- `data/gdelt_documentation.json` (application/json)
- `data/subpages/index.json` (application/json)

## 🌐 Streamlit Web Dashboard

Interactive web interface for GDELT analysis:

```bash
# Install Streamlit dependencies
pip install streamlit plotly pandas

# Launch full-featured dashboard
streamlit run streamlit_app.py

# OR launch minimal dashboard (fewer dependencies)
streamlit run minimal_app.py

# OR use the CLI version (no extra dependencies)
python demo_dashboard.py
```

**Dashboard Features:**
- **🚀 Orchestrated Analysis**: One-click multi-step pipelines
- **🔍 Advanced Search**: Document search with filters and sorting
- **📈 Timeline Visualization**: Interactive time-series charts
- **🗺️ Geographic Maps**: Regional coverage analysis and choropleth data
- **📂 Data Browser**: Explore, preview, and download generated files
- **📊 Live Visualizations**: Charts and maps from your analysis results

**CLI Dashboard Features:**
- Interactive terminal interface with all core GDELT tools
- File browsing and preview capabilities  
- No external dependencies beyond Python standard library
- Perfect for remote/headless environments

