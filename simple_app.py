"""
Simplified GDELT Streamlit Dashboard
Works with minimal dependencies
"""

import streamlit as st
import json
import pandas as pd
from pathlib import Path
import sys
from datetime import datetime

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT))

try:
    from gdelt_api import doc_query, geo_query, GdeltApiError, save_json
except ImportError as e:
    st.error(f"Failed to import GDELT modules: {e}")
    st.stop()

st.set_page_config(
    page_title="GDELT Dashboard",
    page_icon="🌍",
    layout="wide"
)

def main():
    st.title("🌍 GDELT Analysis Dashboard")
    st.markdown("Real-time global news analysis with GDELT 2.0")
    
    # Sidebar
    st.sidebar.title("🔧 Tools")
    tool = st.sidebar.selectbox(
        "Select Tool",
        ["📊 Quick Analysis", "🔍 Document Search", "🗺️ Geographic Data", "📂 Data Files"]
    )
    
    if tool == "📊 Quick Analysis":
        quick_analysis()
    elif tool == "🔍 Document Search":
        document_search()
    elif tool == "🗺️ Geographic Data":
        geographic_data()
    elif tool == "📂 Data Files":
        data_files()

def quick_analysis():
    """Quick analysis tool"""
    st.header("📊 Quick Analysis")
    
    with st.form("quick_form"):
        query = st.text_input("Search Query", "climate change")
        timespan = st.selectbox("Time Period", ["1d", "3d", "1w"], index=1)
        submitted = st.form_submit_button("🚀 Analyze")
    
    if submitted and query:
        with st.spinner("Analyzing..."):
            try:
                # Get articles
                result = doc_query(query=query, mode="artlist", timespan=timespan, maxrecords=20)
                
                if result and "articles" in result:
                    articles = result["articles"]
                    st.success(f"Found {len(articles)} articles")
                    
                    # Show basic stats
                    col1, col2, col3 = st.columns(3)
                    
                    domains = [a.get("domain", "") for a in articles]
                    countries = [a.get("sourcecountry", "") for a in articles]
                    
                    col1.metric("📰 Articles", len(articles))
                    col2.metric("📱 Unique Domains", len(set(domains)))
                    col3.metric("🌍 Countries", len(set(countries)))
                    
                    # Articles table
                    st.subheader("📑 Recent Articles")
                    for i, article in enumerate(articles[:10]):
                        with st.expander(f"{i+1}. {article.get('title', 'No title')[:100]}..."):
                            st.write(f"**Domain:** {article.get('domain', 'Unknown')}")
                            st.write(f"**Country:** {article.get('sourcecountry', 'Unknown')}")
                            st.write(f"**Date:** {article.get('seendate', 'Unknown')}")
                            if article.get('url'):
                                st.link_button("🔗 Read Article", article['url'])
                    
                    # Domain breakdown
                    if domains:
                        domain_counts = pd.Series(domains).value_counts().head(10)
                        st.subheader("📊 Top News Sources")
                        st.bar_chart(domain_counts)
                    
                else:
                    st.warning("No articles found")
                    
            except Exception as e:
                st.error(f"Analysis failed: {str(e)}")

def document_search():
    """Document search interface"""
    st.header("🔍 Document Search")
    
    with st.form("search_form"):
        query = st.text_input("Search Terms")
        timespan = st.selectbox("Time Period", ["1d", "3d", "1w", "2w", "1m"], index=2)
        maxrecords = st.slider("Max Results", 10, 100, 25)
        submitted = st.form_submit_button("🔍 Search")
    
    if submitted and query:
        with st.spinner("Searching..."):
            try:
                result = doc_query(
                    query=query,
                    mode="artlist", 
                    timespan=timespan,
                    maxrecords=maxrecords
                )
                
                if result and "articles" in result:
                    st.success(f"Found {len(result['articles'])} articles")
                    
                    # Convert to DataFrame for better display
                    df = pd.DataFrame(result["articles"])
                    
                    # Select columns to display
                    display_cols = ["title", "domain", "sourcecountry", "seendate"]
                    available_cols = [col for col in display_cols if col in df.columns]
                    
                    if available_cols:
                        st.dataframe(df[available_cols], use_container_width=True)
                    else:
                        st.json(result["articles"][:5])  # Fallback to JSON
                    
                    # Save results
                    filename = f"data/api/search_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
                    save_json(result, filename)
                    st.info(f"💾 Results saved to {filename}")
                    
                else:
                    st.warning("No results found")
                    
            except Exception as e:
                st.error(f"Search failed: {str(e)}")

def geographic_data():
    """Geographic data interface"""
    st.header("🗺️ Geographic Analysis")
    
    with st.form("geo_form"):
        query = st.text_input("Query", "wildfire")
        geo_level = st.selectbox("Level", ["country", "adm1", "adm2"])
        timespan = st.selectbox("Time Period", ["1d", "3d", "1w"], index=1)
        submitted = st.form_submit_button("🗺️ Generate")
    
    if submitted and query:
        with st.spinner("Generating geographic data..."):
            try:
                result = geo_query(
                    query=query,
                    mode=geo_level,
                    timespan=timespan
                )
                
                if result and "features" in result:
                    features = result["features"]
                    st.success(f"Found {len(features)} geographic regions")
                    
                    # Extract region data
                    regions = []
                    for feature in features[:20]:  # Top 20
                        props = feature.get("properties", {})
                        regions.append({
                            "Region": props.get("name", "Unknown"),
                            "Count": props.get("count", 0),
                            "Share": f"{props.get('count', 0) / max(1, sum(f.get('properties', {}).get('count', 0) for f in features)) * 100:.1f}%"
                        })
                    
                    if regions:
                        df = pd.DataFrame(regions)
                        st.dataframe(df, use_container_width=True)
                        
                        # Simple bar chart
                        st.bar_chart(df.set_index("Region")["Count"])
                    
                    # Save results
                    filename = f"data/api/geo_{geo_level}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.geojson"
                    save_json(result, filename)
                    st.info(f"💾 Data saved to {filename}")
                    
                else:
                    st.warning("No geographic data found")
                    
            except Exception as e:
                st.error(f"Geographic analysis failed: {str(e)}")

def data_files():
    """Browse generated data files"""
    st.header("📂 Generated Data Files")
    
    data_dir = Path("data/api")
    if not data_dir.exists():
        st.warning("No data directory found. Run some analyses first!")
        return
    
    # List files
    json_files = list(data_dir.glob("*.json"))
    geojson_files = list(data_dir.glob("*.geojson"))
    
    st.subheader("📄 JSON Files")
    for file_path in sorted(json_files, key=lambda x: x.stat().st_mtime, reverse=True)[:10]:
        col1, col2 = st.columns([3, 1])
        with col1:
            st.text(f"{file_path.name} ({file_path.stat().st_size // 1024} KB)")
        with col2:
            if st.button("👀 View", key=f"view_{file_path.name}"):
                try:
                    with open(file_path, 'r') as f:
                        data = json.load(f)
                    
                    # Show summary
                    if "articles" in data:
                        st.info(f"📰 {len(data['articles'])} articles")
                        st.json(data["articles"][:3])  # Show first 3
                    elif "timeline" in data:
                        st.info(f"📈 {len(data['timeline'])} timeline points")
                        st.json(data["timeline"][:5])  # Show first 5
                    else:
                        st.json({k: v for k, v in list(data.items())[:5]})  # Show first 5 keys
                        
                except Exception as e:
                    st.error(f"Error reading file: {e}")
    
    st.subheader("🗺️ GeoJSON Files")
    for file_path in sorted(geojson_files, key=lambda x: x.stat().st_mtime, reverse=True)[:10]:
        col1, col2 = st.columns([3, 1])
        with col1:
            st.text(f"{file_path.name} ({file_path.stat().st_size // 1024} KB)")
        with col2:
            if st.button("👀 View", key=f"view_{file_path.name}"):
                try:
                    with open(file_path, 'r') as f:
                        data = json.load(f)
                    
                    if "features" in data:
                        st.info(f"🗺️ {len(data['features'])} geographic features")
                        # Show first few features
                        for i, feature in enumerate(data["features"][:5]):
                            props = feature.get("properties", {})
                            st.write(f"**{i+1}.** {props.get('name', 'Unknown')} - Count: {props.get('count', 0)}")
                    else:
                        st.json(data)
                        
                except Exception as e:
                    st.error(f"Error reading file: {e}")

if __name__ == "__main__":
    main()

