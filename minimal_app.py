"""
Minimal GDELT Dashboard - No external dependencies beyond streamlit
"""

import streamlit as st
import json
from pathlib import Path
import sys
from datetime import datetime
from collections import Counter

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT))

try:
    from gdelt_api import doc_query, geo_query, GdeltApiError, save_json
except ImportError as e:
    st.error(f"⚠️ Failed to import GDELT modules: {e}")
    st.error("Make sure you're running from the project directory with gdelt_api.py")
    st.stop()

st.set_page_config(
    page_title="GDELT Dashboard",
    page_icon="🌍",
    layout="wide"
)

def main():
    st.title("🌍 GDELT Real-Time News Analysis")
    st.markdown("Analyze global news coverage using GDELT 2.0 APIs")
    
    # Create tabs for different functions
    tab1, tab2, tab3, tab4 = st.tabs(["🚀 Quick Analysis", "🔍 Search", "🗺️ Geography", "📂 Files"])
    
    with tab1:
        quick_analysis_tab()
    
    with tab2:
        search_tab()
    
    with tab3:
        geography_tab()
    
    with tab4:
        files_tab()

def quick_analysis_tab():
    """Quick analysis functionality"""
    st.header("🚀 Quick News Analysis")
    st.markdown("Get instant insights on any topic from global news coverage")
    
    # Input form
    col1, col2 = st.columns([2, 1])
    
    with col1:
        query = st.text_input(
            "🔍 What topic do you want to analyze?",
            value="climate change",
            placeholder="Enter keywords, phrases in quotes, or use domain:site.com"
        )
    
    with col2:
        timespan = st.selectbox(
            "⏰ Time Period",
            options=["1d", "3d", "1w", "2w", "1m"],
            index=1,
            format_func=lambda x: {
                "1d": "Last 24 hours",
                "3d": "Last 3 days", 
                "1w": "Last week",
                "2w": "Last 2 weeks",
                "1m": "Last month"
            }[x]
        )
    
    if st.button("🚀 Analyze News Coverage", type="primary"):
        if not query.strip():
            st.error("Please enter a search query")
            return
            
        analyze_coverage(query, timespan)

def analyze_coverage(query, timespan):
    """Run analysis and display results"""
    
    with st.spinner(f"🔄 Analyzing '{query}' coverage over {timespan}..."):
        try:
            # Fetch articles
            result = doc_query(
                query=query,
                mode="artlist",
                timespan=timespan,
                maxrecords=50
            )
            
            if not result or "articles" not in result:
                st.warning("❌ No articles found for this query")
                return
            
            articles = result["articles"]
            st.success(f"✅ Found {len(articles)} articles")
            
            # Display metrics
            display_metrics(articles)
            
            # Show article samples
            display_articles(articles)
            
            # Save results
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"data/api/quick_analysis_{timestamp}.json"
            Path("data/api").mkdir(parents=True, exist_ok=True)
            save_json(result, filename)
            st.info(f"💾 Results saved to `{filename}`")
            
        except GdeltApiError as e:
            st.error(f"🚨 GDELT API Error: {str(e)}")
            st.info("💡 Try simplifying your query or using different keywords")
        except Exception as e:
            st.error(f"❌ Unexpected error: {str(e)}")

def display_metrics(articles):
    """Display key metrics from articles"""
    
    st.subheader("📊 Coverage Metrics")
    
    # Extract data
    domains = [a.get("domain", "unknown") for a in articles]
    countries = [a.get("sourcecountry", "unknown") for a in articles]
    languages = [a.get("language", "unknown") for a in articles]
    
    # Create columns for metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            label="📰 Total Articles",
            value=len(articles)
        )
    
    with col2:
        unique_domains = len(set(domains))
        st.metric(
            label="🌐 News Sources",
            value=unique_domains
        )
    
    with col3:
        unique_countries = len([c for c in set(countries) if c != "unknown"])
        st.metric(
            label="🗺️ Countries",
            value=unique_countries
        )
    
    with col4:
        unique_languages = len([l for l in set(languages) if l != "unknown"])
        st.metric(
            label="🗣️ Languages", 
            value=unique_languages
        )
    
    # Top sources breakdown
    if domains:
        st.subheader("🥇 Top News Sources")
        domain_counts = Counter(domains)
        top_domains = domain_counts.most_common(10)
        
        for i, (domain, count) in enumerate(top_domains, 1):
            percentage = (count / len(articles)) * 100
            st.write(f"**{i}.** {domain} - {count} articles ({percentage:.1f}%)")
    
    # Geographic breakdown
    if countries:
        st.subheader("🌍 Geographic Distribution")
        country_counts = Counter([c for c in countries if c != "unknown"])
        top_countries = country_counts.most_common(8)
        
        for i, (country, count) in enumerate(top_countries, 1):
            percentage = (count / len(articles)) * 100
            st.write(f"**{i}.** {country} - {count} articles ({percentage:.1f}%)")

def display_articles(articles):
    """Display sample articles"""
    
    st.subheader("📑 Recent Articles")
    
    # Show first 10 articles
    for i, article in enumerate(articles[:10], 1):
        with st.expander(f"📰 {i}. {article.get('title', 'No title available')[:100]}..."):
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.write(f"**🌐 Source:** {article.get('domain', 'Unknown')}")
                st.write(f"**🗺️ Country:** {article.get('sourcecountry', 'Unknown')}")
                st.write(f"**🗣️ Language:** {article.get('language', 'Unknown')}")
            
            with col2:
                st.write(f"**📅 Published:** {article.get('seendate', 'Unknown')}")
                if article.get('url'):
                    st.link_button("🔗 Read Full Article", article['url'])
            
            # Show social image if available
            if article.get('socialimage'):
                try:
                    st.image(article['socialimage'], width=300)
                except:
                    pass  # Skip if image fails to load

def search_tab():
    """Advanced search functionality"""
    st.header("🔍 Advanced Document Search")
    
    with st.form("search_form"):
        st.markdown("### Search Parameters")
        
        query = st.text_area(
            "Search Query",
            placeholder="climate change OR global warming",
            help="Use quotes for exact phrases, OR for alternatives, domain:site.com for specific sources"
        )
        
        col1, col2 = st.columns(2)
        
        with col1:
            timespan = st.selectbox("Time Period", ["1d", "3d", "1w", "2w", "1m"], index=2)
            maxrecords = st.slider("Maximum Results", 10, 250, 50)
        
        with col2:
            sort_order = st.selectbox(
                "Sort By", 
                ["datedesc", "dateasc", "relevance"],
                format_func=lambda x: {
                    "datedesc": "Newest First",
                    "dateasc": "Oldest First", 
                    "relevance": "Most Relevant"
                }[x]
            )
        
        submitted = st.form_submit_button("🔍 Search Articles", type="primary")
    
    if submitted and query:
        with st.spinner("Searching GDELT database..."):
            try:
                result = doc_query(
                    query=query,
                    mode="artlist",
                    timespan=timespan,
                    maxrecords=maxrecords,
                    sort=sort_order
                )
                
                if result and "articles" in result:
                    articles = result["articles"]
                    st.success(f"Found {len(articles)} articles")
                    
                    # Display results
                    display_search_results(articles)
                    
                    # Save results
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    filename = f"data/api/search_{timestamp}.json"
                    Path("data/api").mkdir(parents=True, exist_ok=True)
                    save_json(result, filename)
                    st.info(f"💾 Search results saved to `{filename}`")
                    
                else:
                    st.warning("No articles found for this search")
                    
            except Exception as e:
                st.error(f"Search failed: {str(e)}")

def display_search_results(articles):
    """Display search results in a table format"""
    
    st.subheader("📋 Search Results")
    
    # Create a simple table display
    for i, article in enumerate(articles, 1):
        with st.container():
            col1, col2 = st.columns([3, 1])
            
            with col1:
                title = article.get('title', 'No title')
                domain = article.get('domain', 'Unknown source')
                date = article.get('seendate', 'Unknown date')
                
                st.markdown(f"**{i}.** {title}")
                st.caption(f"📰 {domain} • 📅 {date}")
            
            with col2:
                if article.get('url'):
                    st.link_button("🔗 Read", article['url'], key=f"read_{i}")
            
            st.divider()

def geography_tab():
    """Geographic analysis functionality"""
    st.header("🗺️ Geographic Analysis")
    
    with st.form("geo_form"):
        st.markdown("### Geographic Coverage Analysis")
        
        query = st.text_input("Query Terms", placeholder="wildfire OR heatwave")
        
        col1, col2 = st.columns(2)
        
        with col1:
            geo_level = st.selectbox(
                "Geographic Level",
                ["country", "adm1", "adm2"],
                format_func=lambda x: {
                    "country": "Country Level",
                    "adm1": "State/Province Level",
                    "adm2": "City/County Level"
                }[x]
            )
        
        with col2:
            timespan = st.selectbox("Time Period", ["1d", "3d", "1w", "2w", "1m"], index=2)
        
        submitted = st.form_submit_button("🗺️ Generate Geographic Data", type="primary")
    
    if submitted and query:
        with st.spinner("Generating geographic analysis..."):
            try:
                result = geo_query(
                    query=query,
                    mode=geo_level,
                    timespan=timespan
                )
                
                if result and "features" in result:
                    features = result["features"]
                    st.success(f"Found coverage in {len(features)} regions")
                    
                    # Display geographic breakdown
                    display_geographic_data(features)
                    
                    # Save results
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    filename = f"data/api/geo_{geo_level}_{timestamp}.geojson"
                    Path("data/api").mkdir(parents=True, exist_ok=True)
                    save_json(result, filename)
                    st.info(f"💾 Geographic data saved to `{filename}`")
                    
                else:
                    st.warning("No geographic data found")
                    
            except Exception as e:
                st.error(f"Geographic analysis failed: {str(e)}")

def display_geographic_data(features):
    """Display geographic analysis results"""
    
    st.subheader("🌍 Regional Coverage")
    
    # Extract and sort regions by activity
    regions = []
    for feature in features:
        props = feature.get("properties", {})
        regions.append({
            "name": props.get("name", "Unknown"),
            "count": props.get("count", 0)
        })
    
    # Sort by count descending
    regions.sort(key=lambda x: x["count"], reverse=True)
    
    # Display top regions
    total_count = sum(r["count"] for r in regions)
    
    st.write(f"**Total Coverage:** {total_count} mentions across {len(regions)} regions")
    
    st.subheader("🥇 Most Active Regions")
    for i, region in enumerate(regions[:15], 1):
        percentage = (region["count"] / total_count * 100) if total_count > 0 else 0
        st.write(f"**{i}.** {region['name']} - {region['count']} mentions ({percentage:.1f}%)")

def files_tab():
    """Browse and manage generated files"""
    st.header("📂 Generated Data Files")
    
    data_dir = Path("data/api")
    if not data_dir.exists():
        st.warning("No data directory found. Run some analyses first!")
        st.info("Files will be saved to `data/api/` when you perform analyses.")
        return
    
    # Get all files
    all_files = list(data_dir.glob("*.json")) + list(data_dir.glob("*.geojson"))
    
    if not all_files:
        st.info("No data files found yet. Run some analyses to generate data!")
        return
    
    # Sort by modification time (newest first)
    all_files.sort(key=lambda x: x.stat().st_mtime, reverse=True)
    
    st.write(f"Found {len(all_files)} data files:")
    
    # Display files
    for file_path in all_files:
        with st.expander(f"📄 {file_path.name}"):
            
            # File info
            size_kb = file_path.stat().st_size // 1024
            mod_time = datetime.fromtimestamp(file_path.stat().st_mtime)
            
            col1, col2 = st.columns(2)
            with col1:
                st.write(f"**Size:** {size_kb} KB")
                st.write(f"**Modified:** {mod_time.strftime('%Y-%m-%d %H:%M')}")
            
            with col2:
                if st.button(f"🗑️ Delete", key=f"del_{file_path.name}"):
                    try:
                        file_path.unlink()
                        st.success(f"Deleted {file_path.name}")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Failed to delete: {e}")
            
            # Preview file contents
            if st.button(f"👀 Preview", key=f"preview_{file_path.name}"):
                try:
                    with open(file_path, 'r') as f:
                        data = json.load(f)
                    
                    # Show summary based on file type
                    if "articles" in data:
                        st.info(f"📰 Articles file with {len(data['articles'])} articles")
                        if data["articles"]:
                            st.write("**Sample article:**")
                            sample = data["articles"][0]
                            st.json({
                                "title": sample.get("title", ""),
                                "domain": sample.get("domain", ""),
                                "sourcecountry": sample.get("sourcecountry", ""),
                                "seendate": sample.get("seendate", "")
                            })
                    
                    elif "features" in data:
                        st.info(f"🗺️ Geographic file with {len(data['features'])} regions")
                        if data["features"]:
                            st.write("**Top regions:**")
                            for i, feature in enumerate(data["features"][:5], 1):
                                props = feature.get("properties", {})
                                st.write(f"{i}. {props.get('name', 'Unknown')} - {props.get('count', 0)}")
                    
                    elif "timeline" in data:
                        st.info(f"📈 Timeline file with {len(data['timeline'])} data points")
                        if data["timeline"]:
                            st.write("**Recent timeline points:**")
                            for point in data["timeline"][:5]:
                                st.write(f"📅 {point.get('date', 'Unknown')} - Volume: {point.get('value', 0):.3f}")
                    
                    else:
                        st.write("**File preview:**")
                        # Show first few keys
                        preview = {k: v for k, v in list(data.items())[:5]}
                        st.json(preview)
                        
                except Exception as e:
                    st.error(f"Error reading file: {e}")

if __name__ == "__main__":
    main()

