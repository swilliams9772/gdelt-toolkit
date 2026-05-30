"""
GDELT Analysis Dashboard
========================

A Streamlit interface for the GDELT MCP toolkit providing easy access to:
- Multi-step orchestrated analysis pipelines
- Document search and timeline analysis  
- Geographic aggregations and visualizations
- Data export and visualization tools

Usage: streamlit run streamlit_app.py
"""

import streamlit as st
import streamlit.components.v1 as components  # noqa: F401
import pandas as pd
import json
import plotly.express as px
import plotly.graph_objects as go  # noqa: F401
from pathlib import Path
import sys
import os  # noqa: F401
from datetime import datetime, timedelta  # noqa: F401
import re
from collections import Counter
from urllib.parse import urlparse

# Add project root to path for imports
PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT))

try:
    from gdelt_api import doc_query, geo_query, tv_query, GdeltApiError, save_json  # noqa: F401
    from parse_doc_outputs import normalize_artlist, normalize_timeline
except ImportError as e:
    st.error(f"Failed to import GDELT modules: {e}")
    st.stop()

# Page config
st.set_page_config(
    page_title="GDELT Analysis Dashboard",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
.main-header {
    font-size: 2.5rem;
    font-weight: bold;
    color: #1f77b4;
    text-align: center;
    margin-bottom: 2rem;
}
.section-header {
    font-size: 1.5rem;
    font-weight: bold;
    color: #ff7f0e;
    margin-top: 2rem;
    margin-bottom: 1rem;
}
.metric-container {
    background-color: #f0f2f6;
    padding: 1rem;
    border-radius: 10px;
    margin: 0.5rem 0;
}
</style>
""", unsafe_allow_html=True)

@st.cache_data(ttl=300)
def cached_doc_query(query: str, mode: str = "artlist", timespan: str | None = None,
                     startdatetime: str | None = None, enddatetime: str | None = None,
                     maxrecords: int | None = None, sort: str | None = None, format: str = "json"):
    return doc_query(
        query=query,
        mode=mode,
        timespan=timespan,
        startdatetime=startdatetime,
        enddatetime=enddatetime,
        maxrecords=maxrecords,
        sort=sort,
        format=format,
    )


@st.cache_data(ttl=300)
def cached_geo_query(query: str, mode: str = "point", format: str = "geojson", extra_params: dict | None = None):
    return geo_query(query=query, mode=mode, format=format, extra_params=extra_params)


def build_gdelt_query(base_query: str, domain: str | None, sourcecountry: str | None,
                      site: str | None = None, near_num: int | None = None, near_phrase: str | None = None) -> str:
    """Build a robust GDELT query string.

    - Auto-parenthesize OR groups in base query
    - Normalize sourcecountry to 2-letter uppercase when possible
    - Append filters in the correct order
    """
    cleaned = (base_query or "").strip()
    # If the query contains an OR but isn't wrapped, wrap only the base terms
    has_or = bool(re.search(r"\bOR\b", cleaned, flags=re.IGNORECASE))
    if has_or and not (cleaned.startswith("(") and cleaned.endswith(")")):
        cleaned = f"({cleaned})"

    filters: list[str] = []
    if domain:
        domain = domain.strip()
        if domain:
            filters.append(f"domain:{domain}")

    if sourcecountry:
        sc = sourcecountry.strip()
        # Lightweight normalization for common entries
        alias_map = {
            "united states": "US",
            "u.s.": "US",
            "usa": "US",
            "great britain": "UK",
            "united kingdom": "UK",
        }
        sc_key = sc.lower()
        sc = alias_map.get(sc_key, sc)
        if len(sc) == 2:
            sc = sc.upper()
        filters.append(f"sourcecountry:{sc}")

    if site:
        s = site.strip()
        if s:
            filters.append(f"site:{s}")

    if near_num and near_phrase:
        try:
            n = max(1, int(near_num))
            filters.append(f"near{n}:\"{near_phrase.strip()}\"")
        except Exception:
            pass

    return " ".join([s for s in [cleaned] + filters if s])

def create_title_terms_chart(articles_df: pd.DataFrame, top_n: int = 15):
    """Create a simple bar chart of most common title terms.

    Uses a minimal stopword list and keeps terms with length >= 3.
    """
    if "title" not in articles_df.columns:
        return None
    titles = articles_df["title"].dropna().astype(str).tolist()
    if not titles:
        return None

    stopwords = {
        "the", "and", "for", "with", "that", "this", "from", "into", "over",
        "are", "was", "were", "will", "have", "has", "had", "not", "you",
        "your", "his", "her", "its", "their", "our", "but", "out", "into",
        "after", "more", "most", "new", "news", "update", "video", "live",
        "as", "on", "at", "by", "in", "of", "to", "a", "an"
    }

    token_pattern = re.compile(r"[A-Za-z][A-Za-z\-']+")
    tokens: list[str] = []
    for t in titles:
        for token in token_pattern.findall(t.lower()):
            if len(token) >= 3 and token not in stopwords:
                tokens.append(token)

    if not tokens:
        return None

    counts = Counter(tokens).most_common(top_n)
    terms_df = pd.DataFrame(counts, columns=["term", "count"]) if counts else None
    if terms_df is None or terms_df.empty:
        return None

    fig = px.bar(
        terms_df.sort_values("count", ascending=True),
        x="count",
        y="term",
        orientation="h",
        title="Top Title Terms",
        labels={"count": "Frequency", "term": "Term"}
    )
    fig.update_layout(height=500)
    return fig

def main():
    """Main Streamlit application"""
    
    # Header
    st.markdown('<div class="main-header">🌍 GDELT Analysis Dashboard</div>', unsafe_allow_html=True)
    
    # Sidebar navigation
    st.sidebar.title("📊 Analysis Tools")
    # Global settings
    with st.sidebar.expander("⚙️ Settings", expanded=True):
        theme = st.selectbox("Plot Theme", ["plotly_dark", "plotly_white"], index=0)
        px.defaults.template = theme
        if st.button("🧹 Clear Cache"):
            try:
                cached_doc_query.clear()
                cached_geo_query.clear()
                st.success("Cache cleared")
            except Exception:
                st.info("Cache already clear")

    tool = st.sidebar.selectbox(
        "Choose Analysis Tool",
        [
            "🚀 Orchestrate Pipeline",
            "🔍 Document Search", 
            "📈 Timeline Analysis",
            "🗺️ Geographic Aggregations",
            "📋 Data Browser",
            "📊 Visualizations",
            "ℹ️ Documentation"
        ]
    )
    
    # Route to appropriate tool
    if tool == "🚀 Orchestrate Pipeline":
        orchestrate_page()
    elif tool == "🔍 Document Search":
        doc_search_page()
    elif tool == "📈 Timeline Analysis":
        timeline_page()
    elif tool == "🗺️ Geographic Aggregations":
        geo_page()
    elif tool == "📋 Data Browser":
        data_browser_page()
    elif tool == "📊 Visualizations":
        visualization_page()
    elif tool == "ℹ️ Documentation":
        documentation_page()

def orchestrate_page():
    """One-shot pipeline orchestration interface"""
    st.markdown('<div class="section-header">🚀 Orchestrate Multi-Step Analysis</div>', unsafe_allow_html=True)
    
    st.info("Run a complete analysis pipeline: fetch data → normalize → export → visualize")
    
    # Input form
    with st.form("orchestrate_form"):
        col1, col2 = st.columns(2)
        
        with col1:
            base_query = st.text_input(
                "Base Query",
                value="climate change",
                help="Main search terms (use quotes for exact phrases)"
            )
            
            timespan = st.selectbox(
                "Time Span",
                ["1d", "3d", "1w", "2w", "1m", "3m"],
                index=2
            )
            
            maxrecords = st.slider("Max Records", 10, 250, 50)
            
            sort = st.selectbox(
                "Sort Order",
                ["datedesc", "dateasc", "relevance"],
                index=0
            )
        
        with col2:
            st.subheader("Optional Filters")
            
            domain = st.text_input(
                "Domain Filter",
                placeholder="e.g., bbc.com, cnn.com",
                help="Limit to specific news domains"
            )
            
            sourcecountry = st.text_input(
                "Source Country",
                placeholder="e.g., US, UK, FR",
                help="Filter by article source country"
            )
            
            out_prefix = st.text_input(
                "Output Prefix",
                value="streamlit_analysis",
                help="Prefix for generated files"
            )
            
            include_points = st.checkbox(
                "Include Point Geo Data",
                value=True,
                help="Generate point-level geographic data"
            )

            include_images = st.checkbox(
                "Include Images",
                value=True,
                help="Fetch image collage metadata and show an image gallery"
            )

            site = st.text_input(
                "Site Filter",
                placeholder="Optional: site:example.com",
                help="Limit to a specific site within a domain"
            )

            with st.expander("Proximity search (near)"):
                near_phrase = st.text_input("Phrase", placeholder="e.g., climate emergency")
                near_num = st.slider("Distance", 1, 25, 5)
        
        submitted = st.form_submit_button("🚀 Run Analysis", type="primary")
    
    if submitted:
        run_orchestrate_analysis(
            base_query=base_query,
            timespan=timespan,
            maxrecords=maxrecords,
            sort=sort,
            domain=domain or None,
            sourcecountry=sourcecountry or None,
            out_prefix=out_prefix,
            include_points=include_points,
            include_images=include_images,
            site=site or None,
            near_phrase=(near_phrase or None),
            near_num=near_num if (near_phrase or None) else None
        )

def run_orchestrate_analysis(base_query, timespan, maxrecords, sort, domain, sourcecountry, out_prefix, include_points, include_images, site=None, near_phrase=None, near_num=None):
    """Execute the orchestrated analysis pipeline"""
    
    with st.spinner("🔄 Running multi-step analysis..."):
        try:
            # Build query with normalization and correct OR grouping
            full_query = build_gdelt_query(base_query, domain, sourcecountry, site=site, near_num=near_num, near_phrase=near_phrase)
            
            # Progress tracking
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            # Step 1: Fetch artlist
            status_text.text("📰 Fetching articles...")
            progress_bar.progress(20)
            
            artlist_result = cached_doc_query(
                query=full_query,
                mode="artlist",
                timespan=timespan,
                maxrecords=maxrecords,
                sort=sort
            )
            
            artlist_path = f"data/api/{out_prefix}_artlist.json"
            save_json(artlist_result, artlist_path)
            
            # Step 2: Fetch timeline
            status_text.text("📈 Fetching timeline...")
            progress_bar.progress(40)
            
            timeline_result = cached_doc_query(
                query=full_query,
                mode="timelinevol",
                timespan=timespan
            )
            
            timeline_path = f"data/api/{out_prefix}_timeline.json"
            save_json(timeline_result, timeline_path)
            
            # Step 2b: Wordcloud and tonechart
            status_text.text("🧠 Fetching wordcloud & tone...")
            wc_path = f"data/api/{out_prefix}_wordcloud.json"
            try:
                wc_result = cached_doc_query(
                    query=full_query,
                    mode="wordcloud",
                    timespan=timespan
                )
            except Exception:
                # Fallback: build a simple wordcloud from article titles
                wc_result = build_local_wordcloud_from_artlist(artlist_result)
            save_json(wc_result or {}, wc_path)
            
            tone_path = f"data/api/{out_prefix}_tonechart.json"
            try:
                tone_result = cached_doc_query(
                    query=full_query,
                    mode="tonechart",
                    timespan=timespan
                )
            except Exception:
                tone_result = {"tonechart": []}
            save_json(tone_result or {}, tone_path)
            
            # Step 3: Fetch geo data
            status_text.text("🗺️ Fetching geographic data...")
            progress_bar.progress(60)
            
            # Determine geo level based on filters
            geo_level = "adm1" if domain or sourcecountry else "country"
            
            geo_result = cached_geo_query(
                query=full_query,
                mode=geo_level,
                format="geojson",
                extra_params={"timespan": timespan} if timespan else None
            )
            
            geo_path = f"data/api/{out_prefix}_geo_{geo_level}.geojson"
            save_json(geo_result, geo_path)

            # Optional: Fetch images
            images_path = None
            images_result = None
            if include_images:
                status_text.text("🖼️ Fetching images...")
                images_result = cached_doc_query(
                    query=full_query,
                    mode="imagecollageinfo",
                    timespan=timespan
                )
                images_path = f"data/api/{out_prefix}_images.json"
                save_json(images_result, images_path)
            
            # Step 4: Normalize data
            status_text.text("🔄 Normalizing data...")
            progress_bar.progress(80)
            
            # Normalize artlist
            if artlist_result and "articles" in artlist_result:
                articles_df = normalize_artlist(artlist_result)
                articles_csv = f"data/api/normalized/{out_prefix}_artlist__articles.csv"
                articles_df.to_csv(articles_csv, index=False)
            
            # Normalize timeline
            if timeline_result and "timeline" in timeline_result:
                timeline_df = normalize_timeline(timeline_result)
                timeline_csv = f"data/api/normalized/{out_prefix}_timeline__timeline.csv"
                timeline_df.to_csv(timeline_csv, index=False)
            
            # Step 5: Generate visualizations
            status_text.text("📊 Creating visualizations...")
            progress_bar.progress(100)
            
            st.success("✅ Analysis complete!")
            
            # Display results
            display_orchestrate_results(
                artlist_path=artlist_path,
                timeline_path=timeline_path,
                geo_path=geo_path,
                out_prefix=out_prefix,
                images_path=images_path,
                wc_path=wc_path,
                tone_path=tone_path,
                full_query=full_query
            )
            
        except Exception as e:
            st.error(f"❌ Analysis failed: {str(e)}")
            st.exception(e)

def display_orchestrate_results(artlist_path, timeline_path, geo_path, out_prefix, images_path=None, wc_path=None, tone_path=None, full_query: str | None = None):
    """Display results from orchestrated analysis"""
    
    st.markdown('<div class="section-header">📊 Analysis Results</div>', unsafe_allow_html=True)
    
    # Metrics overview
    col1, col2, col3 = st.columns(3)
    
    try:
        # Article count
        with open(artlist_path, 'r') as f:
            artlist_data = json.load(f)
        article_count = len(artlist_data.get("articles", []))
        
        # Timeline points
        with open(timeline_path, 'r') as f:
            timeline_data = json.load(f)
        timeline_count = len(timeline_data.get("timeline", []))
        
        # Geo features
        with open(geo_path, 'r') as f:
            geo_data = json.load(f)
        geo_count = len(geo_data.get("features", []))
        
        col1.metric("📰 Articles", article_count)
        col2.metric("📈 Timeline Points", timeline_count)
        col3.metric("🗺️ Geographic Regions", geo_count)
        
        # Tabs for visualizations
        t_articles, t_timeline, t_geo, t_images, t_wordcloud, t_tone = st.tabs(["📰 Articles", "📈 Timeline", "🗺️ Choropleth", "🖼️ Images", "🧩 Wordcloud", "🎚️ Tone"])        
        
        with t_articles:
            if article_count > 0:
                st.subheader("📰 Recent Articles")
                articles_df = pd.DataFrame(artlist_data["articles"])
                st.dataframe(articles_df[["title", "domain", "sourcecountry", "seendate"]].head(20))
                st.subheader("🔎 Title Term Insights")
                fig = create_title_terms_chart(articles_df)
                if fig is not None:
                    st.plotly_chart(fig, use_container_width=True)
                # Downloads
                colA, colB = st.columns(2)
                with colA:
                    try:
                        csv_bytes = articles_df.to_csv(index=False).encode("utf-8")
                        st.download_button("⬇️ Download Articles CSV", data=csv_bytes, file_name=f"{out_prefix}_articles.csv")
                    except Exception:
                        pass
                with colB:
                    if full_query:
                        st.code(full_query, language="text")
            else:
                st.info("No articles available")
        
        with t_timeline:
            if timeline_count > 0:
                create_timeline_chart(timeline_data)
            else:
                st.info("No timeline data available")
        
        with t_geo:
            if geo_count > 0:
                normalize_share = st.checkbox("Normalize by share", value=False, help="Show share instead of counts")
                create_geo_chart(geo_data, normalize_share=normalize_share)
            else:
                st.info("No geographic data available")
        
        with t_images:
            if article_count > 0:
                articles_df = pd.DataFrame(artlist_data["articles"])
                cards: list[dict] = []
                for _, row in articles_df.iterrows():
                    img = str(row.get("socialimage") or "").strip()
                    if not img:
                        continue
                    cards.append({
                        "image": img,
                        "title": str(row.get("title") or "Untitled"),
                        "domain": str(row.get("domain") or ""),
                        "seendate": str(row.get("seendate") or ""),
                        "url": str(row.get("url") or row.get("url_mobile") or ""),
                    })
                if images_path:
                    try:
                        with open(images_path, 'r') as f:
                            images_obj = json.load(f)
                        cards.extend(extract_image_cards_from_imagecollage(images_obj))
                    except Exception:
                        pass
                seen_imgs = set()
                deduped_cards = []
                for c in cards:
                    u = c.get("image")
                    if u and u not in seen_imgs:
                        seen_imgs.add(u)
                        deduped_cards.append(c)
                if deduped_cards:
                    render_flip_card_gallery(deduped_cards[:36])
                else:
                    st.info("No images found")
            else:
                st.info("No articles for images")
        
        with t_wordcloud:
            wc_obj = None
            if wc_path and Path(wc_path).exists():
                try:
                    with open(wc_path, 'r') as f:
                        wc_obj = json.load(f)
                except Exception:
                    wc_obj = None
            if wc_obj:
                create_wordcloud_chart(wc_obj)
                # Download as CSV
                try:
                    terms = wc_obj.get("wordcloud", []) or wc_obj.get("cloud", [])
                    rows = []
                    for t in terms:
                        term = t.get("word") or t.get("label") or t.get("text")
                        weight = t.get("size") or t.get("weight") or t.get("count")
                        if term:
                            rows.append({"term": term, "weight": weight})
                    if rows:
                        df_wc = pd.DataFrame(rows)
                        st.download_button("⬇️ Download Wordcloud CSV", df_wc.to_csv(index=False).encode("utf-8"), file_name=f"{out_prefix}_wordcloud.csv")
                except Exception:
                    pass
            else:
                st.info("No wordcloud data available")
        
        with t_tone:
            tone_obj = None
            if tone_path and Path(tone_path).exists():
                try:
                    with open(tone_path, 'r') as f:
                        tone_obj = json.load(f)
                except Exception:
                    tone_obj = None
            if tone_obj:
                create_tone_chart(tone_obj)
            else:
                st.info("No tone data available")
            
    except Exception as e:
        st.error(f"Error displaying results: {str(e)}")

def extract_image_urls_from_imagecollage(obj: dict) -> list[str]:
    """Extract image URLs from a DOC imagecollageinfo response, robust to structure variations."""
    urls: list[str] = []
    if not isinstance(obj, dict):
        return urls
    candidates = []
    # common keys that may contain image items
    for key in ["imagecollage", "images", "imagegallery", "cards", "results"]:
        val = obj.get(key)
        if isinstance(val, list):
            candidates.extend(val)
    # sometimes nested under data or similar
    if not candidates and isinstance(obj.get("data"), list):
        candidates.extend(obj.get("data") or [])
    # Extract URL-like fields
    for item in candidates:
        if not isinstance(item, dict):
            continue
        for k in ["imgurl", "imageurl", "image", "thumb", "thumbnail", "src", "url"]:
            v = item.get(k)
            if isinstance(v, str) and v.startswith("http"):
                urls.append(v)
                break
    return urls

def render_image_grid(image_urls: list[str], columns: int = 5):
    """Render a simple image grid in Streamlit given a list of URLs."""
    if not image_urls:
        st.info("No images found for this selection.")
        return
    rows = [image_urls[i:i+columns] for i in range(0, len(image_urls), columns)]
    for row in rows:
        cols = st.columns(len(row))
        for idx, url in enumerate(row):
            with cols[idx]:
                try:
                    st.image(url, use_container_width=True)
                except Exception:
                    continue

def extract_image_cards_from_imagecollage(obj: dict) -> list[dict]:
    """Extract image cards with metadata from imagecollageinfo response when available."""
    cards: list[dict] = []
    if not isinstance(obj, dict):
        return cards
    pools: list = []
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
        domain = urlparse(link).netloc if link else ""
        cards.append({"image": img, "title": str(title), "url": str(link), "domain": domain, "seendate": ""})
    return cards

def render_flip_card_gallery(cards: list[dict], min_col_px: int = 220):
    """Render a responsive image gallery with article details (full-width, no iframe)."""
    if not cards:
        st.info("No images found for this selection.")
        return
    # Build flat HTML (no indentation) so Markdown doesn't treat as code
    items: list[str] = []
    for c in cards:
        img = c.get("image") or ""
        title = c.get("title") or ""
        domain = c.get("domain") or ""
        seendate = c.get("seendate") or ""
        link = c.get("url") or ""
        safe_title = (title[:140] + ("…" if len(title) > 140 else "")) if title else ""
        meta = " • ".join([p for p in [domain, seendate] if p])
        favicon = f"https://www.google.com/s2/favicons?sz=16&domain={domain}" if domain else ""
        open_tag = f'<a class="card-wrap" href="{link}" target="_blank" rel="noopener noreferrer">' if link else '<div class="card-wrap">'
        close_tag = '</a>' if link else '</div>'
        items.append(
            open_tag +
            '<div class="gg-card"><div class="gg-img"><img src="{}" alt="image" loading="lazy" decoding="async"/></div>'.format(img) +
            '<div class="gg-overlay"><div class="gg-title">{}</div>'.format(safe_title) +
            ('<div class="gg-meta"><img class="gg-ico" src="{}" alt=""/>{}</div>'.format(favicon, meta) if meta else '') +
            '</div></div>' +
            close_tag
        )
    css = f"""
    <style>
    .gg-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax({min_col_px}px, 1fr)); gap: 14px; }}
    .card-wrap {{ text-decoration: none; }}
    .gg-card {{ position: relative; background: #0f0f0f; border-radius: 12px; overflow: hidden; box-shadow: 0 3px 12px rgba(0,0,0,0.18); transition: transform .2s ease-in-out, box-shadow .2s ease-in-out; }}
    .gg-img {{ width: 100%; aspect-ratio: 4 / 3; background: #000; }}
    .gg-img img {{ width: 100%; height: 100%; object-fit: cover; display: block; }}
    .gg-overlay {{ position: absolute; left: 0; right: 0; bottom: 0; padding: 10px 12px; background: linear-gradient(180deg, rgba(0,0,0,0) 0%, rgba(0,0,0,0.7) 65%); color: #fff; display: flex; flex-direction: column; gap: 6px; }}
    .gg-title {{ font-size: 0.95rem; font-weight: 700; line-height: 1.25; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }}
    .gg-meta {{ font-size: 0.8rem; opacity: 0.9; display: flex; align-items: center; gap: 6px; }}
    .gg-ico {{ width: 14px; height: 14px; display: inline-block; }}
    .card-wrap:hover .gg-card {{ transform: translateY(-2px); box-shadow: 0 6px 18px rgba(0,0,0,0.22); }}
    @media (max-width: 900px) {{ .gg-grid {{ grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); }} }}
    </style>
    """
    html = css + '<div class="gg-grid">' + ''.join(items) + '</div>'
    st.markdown(html, unsafe_allow_html=True)

def doc_search_page():
    """Document search interface"""
    st.markdown('<div class="section-header">🔍 Document Search</div>', unsafe_allow_html=True)
    
    with st.form("doc_search_form"):
        query = st.text_input("Search Query", placeholder="Enter search terms...")
        
        col1, col2 = st.columns(2)
        with col1:
            timespan = st.selectbox("Time Span", ["1d", "3d", "1w", "2w", "1m"], index=2)
            maxrecords = st.slider("Max Results", 10, 250, 50)
        
        with col2:
            sort = st.selectbox("Sort", ["datedesc", "dateasc", "relevance"])
            st.text_input("Domain Filter", placeholder="Optional: bbc.com")
            show_images = st.checkbox("Show Images", value=True)
        
        submitted = st.form_submit_button("🔍 Search")
    
    if submitted and query:
        with st.spinner("Searching articles..."):
            try:
                result = doc_query(
                    query=query,
                    mode="artlist",
                    timespan=timespan,
                    maxrecords=maxrecords,
                    sort=sort
                )
                
                if result and "articles" in result:
                    articles_df = pd.DataFrame(result["articles"])
                    st.success(f"Found {len(articles_df)} articles")
                    st.dataframe(articles_df)
                    if show_images and "socialimage" in articles_df.columns:
                        st.subheader("🖼️ Image Gallery")
                        doc_cards: list[dict] = []
                        for _, row in articles_df.iterrows():
                            img = str(row.get("socialimage") or "").strip()
                            if not img:
                                continue
                            doc_cards.append({
                                "image": img,
                                "title": str(row.get("title") or "Untitled"),
                                "domain": str(row.get("domain") or ""),
                                "seendate": str(row.get("seendate") or ""),
                                "url": str(row.get("url") or row.get("url_mobile") or ""),
                            })
                        # Deduplicate by image URL
                        seen_img = set()
                        unique_cards = []
                        for c in doc_cards:
                            u = c.get("image")
                            if u and u not in seen_img:
                                seen_img.add(u)
                                unique_cards.append(c)
                        render_flip_card_gallery(unique_cards[:24])
                else:
                    st.warning("No articles found")
                    
            except Exception as e:
                st.error(f"Search failed: {str(e)}")

def timeline_page():
    """Timeline analysis interface"""
    st.markdown('<div class="section-header">📈 Timeline Analysis</div>', unsafe_allow_html=True)
    
    with st.form("timeline_form"):
        query = st.text_input("Query", placeholder="Enter search terms...")
        timespan = st.selectbox("Time Span", ["1d", "3d", "1w", "2w", "1m"], index=2)
        resolution = st.selectbox("Resolution", ["hour", "day", "week"], index=1, help="Timeline aggregation granularity")
        submitted = st.form_submit_button("📈 Generate Timeline")
    
    if submitted and query:
        with st.spinner("Generating timeline..."):
            try:
                result = doc_query(
                    query=query,
                    mode="timelinevol",
                    timespan=timespan,
                    resolution=resolution
                )
                
                if result and "timeline" in result:
                    create_timeline_chart(result)
                else:
                    st.warning("No timeline data found")
                    
            except Exception as e:
                st.error(f"Timeline generation failed: {str(e)}")

def geo_page():
    """Geographic aggregations interface"""
    st.markdown('<div class="section-header">🗺️ Geographic Aggregations</div>', unsafe_allow_html=True)
    
    with st.form("geo_form"):
        query = st.text_input("Query", placeholder="Enter search terms...")
        
        col1, col2 = st.columns(2)
        with col1:
            geo_level = st.selectbox("Aggregation Level", ["country", "adm1", "adm2", "sourcecountry"])
            timespan = st.selectbox("Time Span", ["1d", "3d", "1w", "2w", "1m"], index=2)
        
        with col2:
            format_type = st.selectbox("Output Format", ["geojson", "json"])
        
        submitted = st.form_submit_button("🗺️ Generate Map Data")
    
    if submitted and query:
        with st.spinner("Generating geographic data..."):
            try:
                result = geo_query(
                    query=query,
                    mode=geo_level,
                    format=format_type,
                    extra_params={"timespan": timespan} if timespan else None
                )
                
                if result:
                    if format_type == "geojson":
                        create_geo_chart(result)
                    else:
                        st.json(result)
                else:
                    st.warning("No geographic data found")
                    
            except Exception as e:
                st.error(f"Geographic analysis failed: {str(e)}")

def data_browser_page():
    """File browser for generated data"""
    st.markdown('<div class="section-header">📋 Data Browser</div>', unsafe_allow_html=True)
    
    # List available files
    data_dir = Path("data/api")
    normalized_dir = Path("data/api/normalized")
    
    if data_dir.exists():
        st.subheader("📁 Raw Data Files")
        for file_path in sorted(data_dir.glob("*.json")) + sorted(data_dir.glob("*.geojson")):
            col1, col2, col3 = st.columns([3, 1, 1])
            with col1:
                st.text(file_path.name)
            with col2:
                if st.button("👀 View", key=f"view_{file_path.name}"):
                    display_file_contents(file_path)
            with col3:
                with open(file_path, 'rb') as f:
                    st.download_button(
                        "⬇️ Download",
                        data=f.read(),
                        file_name=file_path.name,
                        key=f"dl_{file_path.name}"
                    )
    
    if normalized_dir.exists():
        st.subheader("📊 Processed CSV Files")
        for file_path in sorted(normalized_dir.glob("*.csv")):
            col1, col2, col3 = st.columns([3, 1, 1])
            with col1:
                st.text(file_path.name)
            with col2:
                if st.button("👀 View", key=f"view_{file_path.name}"):
                    df = pd.read_csv(file_path)
                    st.dataframe(df)
            with col3:
                with open(file_path, 'rb') as f:
                    st.download_button(
                        "⬇️ Download",
                        data=f.read(),
                        file_name=file_path.name,
                        key=f"dl_{file_path.name}"
                    )

def visualization_page():
    """Data visualization tools"""
    st.markdown('<div class="section-header">📊 Data Visualizations</div>', unsafe_allow_html=True)
    
    # File selector
    normalized_dir = Path("data/api/normalized")
    if not normalized_dir.exists():
        st.warning("No processed data found. Run some analyses first!")
        return
    
    csv_files = list(normalized_dir.glob("*.csv"))
    if not csv_files:
        st.warning("No CSV files found for visualization!")
        return
    
    selected_file = st.selectbox(
        "Select Data File",
        [f.name for f in csv_files]
    )
    
    if selected_file:
        file_path = normalized_dir / selected_file
        df = pd.read_csv(file_path)
        
        st.subheader(f"📊 {selected_file}")
        st.dataframe(df.head(10))
        
        # Auto-generate appropriate visualizations
        if "choropleth" in selected_file.lower():
            create_choropleth_viz(df)
        elif "timeline" in selected_file.lower():
            create_timeline_viz(df)
        elif "articles" in selected_file.lower():
            create_articles_viz(df)

def documentation_page():
    """Documentation and help"""
    st.markdown('<div class="section-header">ℹ️ GDELT Analysis Documentation</div>', unsafe_allow_html=True)
    
    st.markdown("""
    ## 🌍 About GDELT
    
    The Global Database of Events, Language, and Tone (GDELT) Project monitors global news media 
    in real-time, processing and analyzing news coverage worldwide.
    
    ## 🚀 Quick Start
    
    1. **Orchestrate Pipeline**: Run complete multi-step analyses
    2. **Document Search**: Find specific articles and news coverage
    3. **Timeline Analysis**: Track events over time
    4. **Geographic Aggregations**: Analyze global and regional patterns
    5. **Data Browser**: Explore generated data files
    6. **Visualizations**: Create charts and maps from your data
    
    ## 🔍 Query Tips
    
    - Use quotes for exact phrases: `"climate change"`
    - Combine terms with OR: `wildfire OR heatwave`
    - Use proximity search: `near5:"global warming"`
    - Filter by domain: `domain:bbc.com`
    - Filter by country: `sourcecountry:US`
    
    ## 📊 Available Data
    
    - **Articles**: News articles with metadata
    - **Timeline**: Volume intensity over time
    - **Geographic**: Country/region aggregations
    - **Knowledge Graphs**: Domain-to-country networks
    
    ## 🛠️ Technical Details
    
    This dashboard interfaces with the GDELT 2.0 APIs:
    - **DOC 2.0**: Document search and analysis
    - **GEO 2.0**: Geographic aggregations
    - **TV 2.0**: Television news monitoring
    
    Built with Streamlit, Plotly, and the GDELT MCP toolkit.
    """)

    st.markdown("""
    ### 🧠 Additional Analyses
    - Use the Wordcloud tab to see top terms for a query
    - Use the Tone tab to view positive/negative tone distribution
    """)

def create_timeline_chart(timeline_data):
    """Create timeline visualization"""
    if "timeline" not in timeline_data:
        return
    
    raw = timeline_data["timeline"] or []
    if not raw:
        return

    # Flatten into rows with columns: series, date, value
    rows: list[dict] = []
    # Case 1: Already flat objects with date/value
    if isinstance(raw, list) and raw and isinstance(raw[0], dict) and ("date" in raw[0] or "datetime" in raw[0]):
        for p in raw:
            rows.append({
                "series": p.get("series"),
                "date": p.get("date") or p.get("datetime"),
                "value": p.get("value"),
            })
    else:
        # Case 2: GDELT series objects with nested data
        for series in raw:
            series_name = series.get("series") or series.get("label")
            for p in (series.get("data") or []):
                rows.append({
                    "series": series_name,
                    "date": p.get("date") or p.get("datetime"),
                    "value": p.get("value"),
                })

    if not rows:
        return

    df = pd.DataFrame(rows)
    if "date" not in df.columns:
        return
    df = df.dropna(subset=["date"]).copy()
    if df.empty:
        return
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date"])  # ensure valid datetimes

    # Plot with series differentiation when present
    if "series" in df.columns and df["series"].notna().any():
        fig = px.line(
            df,
            x="date",
            y="value",
            color="series",
            title="Timeline Volume Intensity",
            labels={"value": "Volume Intensity", "date": "Date/Time"},
        )
    else:
        fig = px.line(
            df,
            x="date",
            y="value",
            title="Timeline Volume Intensity",
            labels={"value": "Volume Intensity", "date": "Date/Time"},
        )
    
    fig.update_layout(
        xaxis_title="Date/Time",
        yaxis_title="Volume Intensity",
        hovermode='x unified'
    )
    
    st.plotly_chart(fig, use_container_width=True)

def create_geo_chart(geo_data, normalize_share: bool = False):
    """Create a choropleth map from GEO 2.0 output (country/adm1/adm2/sourcecountry)."""
    try:
        features = (geo_data or {}).get("features", [])
        if not features:
            return

        id_candidates = ["countrycode", "adm1code", "adm2code", "code", "id", "geo"]
        name_candidates = ["name", "country", "adm1", "adm2", "label", "title"]
        count_candidates = ["count", "value", "sum", "size"]

        sample_props = (features[0] or {}).get("properties", {})
        id_prop = next((k for k in id_candidates if k in sample_props), None)
        name_prop = next((k for k in name_candidates if k in sample_props), None)
        count_prop = next((k for k in count_candidates if k in sample_props), None)

        rows: list[dict] = []
        for feat in features:
            props = (feat or {}).get("properties", {})
            region_id = props.get(id_prop) if id_prop else None
            region_name = props.get(name_prop) if name_prop else None
            cnt = props.get(count_prop) if count_prop else props.get("count")
            try:
                cnt_val = float(cnt) if cnt is not None else 0.0
            except Exception:
                cnt_val = 0.0
            if region_id is None and region_name is not None:
                region_id = region_name
            if region_id is None:
                continue
            rows.append({"id": str(region_id), "name": region_name, "count": cnt_val})

        if not rows:
            return

        df = pd.DataFrame(rows)
        if normalize_share:
            total = df["count"].sum() or 1.0
            df["share"] = df["count"] / total
        featureidkey = f"properties.{id_prop}" if id_prop else None

        if featureidkey is not None:
            color_col = "share" if normalize_share else "count"
            title = "Geographic Distribution (Share)" if normalize_share else "Geographic Distribution (Count)"
            fig = px.choropleth(df, geojson=geo_data, locations="id", featureidkey=featureidkey, color=color_col, color_continuous_scale="YlOrRd", title=title, labels={color_col: color_col.title()})
            fig.update_geos(fitbounds="locations", visible=False)
            fig.update_layout(height=600, margin={"r":0, "t":50, "l":0, "b":0})
            st.plotly_chart(fig, use_container_width=True)
        else:
            value_col = "share" if normalize_share else "count"
            df_bar = df.sort_values(value_col, ascending=True).head(30)
            fig = px.bar(df_bar, x=value_col, y="name", orientation="h", title=("Top Regions by Share" if normalize_share else "Top Regions by Activity"), labels={value_col: value_col.title(), "name": "Region"})
            fig.update_layout(height=600)
            st.plotly_chart(fig, use_container_width=True)
    except Exception as exc:
        st.error(f"Failed to render choropleth: {exc}")

def create_choropleth_viz(df):
    """Create choropleth visualization"""
    if "count" in df.columns and "name" in df.columns:
        fig = px.bar(
            df.head(20),
            x="count",
            y="name",
            orientation="h",
            title="Geographic Distribution",
            labels={"count": "Count", "name": "Region"}
        )
        fig.update_layout(height=600)
        st.plotly_chart(fig, use_container_width=True)

def create_wordcloud_chart(obj):
    """Render a simple wordcloud as a bar chart from DOC wordcloud JSON."""
    terms = obj.get("wordcloud", []) or obj.get("cloud", []) or []
    simplified = []
    for t in terms[:50]:
        term = t.get("word") or t.get("label") or t.get("text")
        weight = t.get("size") or t.get("weight") or t.get("count")
        if term:
            simplified.append({"term": term, "weight": weight})
    if not simplified:
        st.info("No terms found")
        return
    df = pd.DataFrame(simplified).dropna()
    df = df.sort_values("weight", ascending=True).head(50)
    fig = px.bar(df, x="weight", y="term", orientation="h", title="Top Terms")
    st.plotly_chart(fig, use_container_width=True)

def build_local_wordcloud_from_artlist(artlist_obj: dict) -> dict:
    """Fallback: build word frequencies from article titles when DOC wordcloud is unavailable."""
    try:
        arts = (artlist_obj or {}).get("articles", []) or []
        titles = [str(a.get("title") or "") for a in arts if a.get("title")]
        if not titles:
            return {"wordcloud": []}
        token_pattern = re.compile(r"[A-Za-z][A-Za-z\-']+")
        stop = {
            "the","and","for","with","that","this","from","into","over","are","was","were","will","have","has","had","not","you","your","his","her","its","their","our","but","out","after","more","most","new","news","update","video","live","as","on","at","by","in","of","to","a","an"
        }
        counts: dict[str,int] = {}
        for t in titles:
            for tok in token_pattern.findall(t.lower()):
                if len(tok) >= 3 and tok not in stop:
                    counts[tok] = counts.get(tok, 0) + 1
        terms = sorted(counts.items(), key=lambda x: x[1], reverse=True)[:100]
        return {"wordcloud": [{"word": w, "size": c} for w, c in terms]}
    except Exception:
        return {"wordcloud": []}

def create_tone_chart(obj):
    """Render tonechart bins as a bar chart with simple positive/negative summary."""
    tone = obj.get("tonechart", [])
    bins = tone.get("bins", []) if isinstance(tone, dict) else (tone or [])
    if not bins:
        st.info("No tone bins found")
        return
    rows = []
    pos = neg = 0
    for b in bins:
        label = b.get("bin")
        cnt = b.get("count") or 0
        rows.append({"bin": label, "count": cnt})
        if isinstance(label, str):
            if label.lower().startswith("pos"):
                pos += cnt
            elif label.lower().startswith("neg"):
                neg += cnt
    df = pd.DataFrame(rows)
    col1, col2 = st.columns(2)
    with col1:
        fig = px.bar(df.sort_values("count", ascending=True), x="count", y="bin", orientation="h", title="Tone Distribution")
        st.plotly_chart(fig, use_container_width=True)
    with col2:
        total = pos + neg
        if total > 0:
            st.metric("Positive Share", f"{pos/total:.0%}")
            st.metric("Negative Share", f"{neg/total:.0%}")
        else:
            st.write("No positive/negative split available")

def create_timeline_viz(df):
    """Create timeline visualization"""
    if "date" in df.columns and "value" in df.columns:
        df['date'] = pd.to_datetime(df['date'])
        fig = px.line(
            df,
            x="date",
            y="value",
            title="Timeline Analysis"
        )
        st.plotly_chart(fig, use_container_width=True)

def create_articles_viz(df):
    """Create articles visualization"""
    if "domain" in df.columns:
        domain_counts = df["domain"].value_counts().head(10)
        fig = px.bar(
            x=domain_counts.values,
            y=domain_counts.index,
            orientation="h",
            title="Top News Domains",
            labels={"x": "Article Count", "y": "Domain"}
        )
        st.plotly_chart(fig, use_container_width=True)
    
    if "sourcecountry" in df.columns:
        country_counts = df["sourcecountry"].value_counts().head(10)
        fig = px.pie(
            values=country_counts.values,
            names=country_counts.index,
            title="Articles by Source Country"
        )
        st.plotly_chart(fig, use_container_width=True)

def display_file_contents(file_path):
    """Display file contents in streamlit"""
    try:
        if file_path.suffix == ".json" or file_path.suffix == ".geojson":
            with open(file_path, 'r') as f:
                data = json.load(f)
            st.json(data)
        elif file_path.suffix == ".csv":
            df = pd.read_csv(file_path)
            st.dataframe(df)
        else:
            with open(file_path, 'r') as f:
                content = f.read()
            st.text(content)
    except Exception as e:
        st.error(f"Error reading file: {str(e)}")

if __name__ == "__main__":
    main()

