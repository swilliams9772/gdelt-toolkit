#!/usr/bin/env python3
"""
GDELT Dashboard Demo - Terminal/CLI Version
==========================================

A command-line interface for the GDELT toolkit that demonstrates
all the key functionality without requiring Streamlit dependencies.

Usage: python demo_dashboard.py
"""

import json
import sys
from pathlib import Path
from datetime import datetime
from collections import Counter

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT))

try:
    from gdelt_api import doc_query, geo_query, tv_query, GdeltApiError, save_json
except ImportError as e:
    print(f"❌ Failed to import GDELT modules: {e}")
    print("Make sure you're running from the project directory with gdelt_api.py")
    sys.exit(1)

def print_header():
    """Print fancy header"""
    print("=" * 70)
    print("🌍 GDELT Real-Time News Analysis Dashboard")
    print("=" * 70)
    print("Global Database of Events, Language, and Tone (GDELT) 2.0")
    print("Real-time analysis of global news coverage")
    print("=" * 70)

def main_menu():
    """Display main menu and handle user input"""
    while True:
        print("\n📊 GDELT Analysis Tools:")
        print("1. 🚀 Quick News Analysis")
        print("2. 🔍 Advanced Document Search") 
        print("3. 📈 Timeline Analysis")
        print("4. 🗺️  Geographic Coverage")
        print("5. 📂 Browse Data Files")
        print("6. ℹ️  Show Documentation")
        print("7. 🚪 Exit")
        
        choice = input("\n👉 Select option (1-7): ").strip()
        
        if choice == "1":
            quick_analysis()
        elif choice == "2":
            advanced_search()
        elif choice == "3":
            timeline_analysis()
        elif choice == "4":
            geographic_analysis()
        elif choice == "5":
            browse_files()
        elif choice == "6":
            show_documentation()
        elif choice == "7":
            print("\n👋 Thank you for using GDELT Dashboard!")
            break
        else:
            print("❌ Invalid choice. Please select 1-7.")

def quick_analysis():
    """Quick news analysis"""
    print("\n" + "="*50)
    print("🚀 QUICK NEWS ANALYSIS")
    print("="*50)
    
    # Get input
    query = input("🔍 Enter search query: ").strip()
    if not query:
        print("❌ Please enter a search query.")
        return
    
    print("\n⏰ Time periods:")
    print("1. Last 24 hours (1d)")
    print("2. Last 3 days (3d)") 
    print("3. Last week (1w)")
    print("4. Last 2 weeks (2w)")
    print("5. Last month (1m)")
    
    time_choice = input("Select time period (1-5): ").strip()
    timespan_map = {"1": "1d", "2": "3d", "3": "1w", "4": "2w", "5": "1m"}
    timespan = timespan_map.get(time_choice, "1w")
    
    print(f"\n🔄 Analyzing '{query}' over {timespan}...")
    
    try:
        # Fetch data
        result = doc_query(
            query=query,
            mode="artlist", 
            timespan=timespan,
            maxrecords=50
        )
        
        if not result or "articles" not in result:
            print("❌ No articles found for this query.")
            return
        
        articles = result["articles"]
        print(f"✅ Found {len(articles)} articles")
        
        # Display analysis
        display_article_analysis(articles)
        
        # Save results
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"data/api/quick_analysis_{timestamp}.json"
        Path("data/api").mkdir(parents=True, exist_ok=True)
        save_json(result, filename)
        print(f"\n💾 Results saved to {filename}")
        
    except GdeltApiError as e:
        print(f"🚨 GDELT API Error: {e}")
        print("💡 Try simplifying your query or using different keywords")
    except Exception as e:
        print(f"❌ Error: {e}")

def display_article_analysis(articles):
    """Display analysis of articles"""
    
    print(f"\n📊 ANALYSIS RESULTS")
    print("-" * 30)
    
    # Basic metrics
    domains = [a.get("domain", "unknown") for a in articles]
    countries = [a.get("sourcecountry", "unknown") for a in articles]
    languages = [a.get("language", "unknown") for a in articles]
    
    print(f"📰 Articles: {len(articles)}")
    print(f"🌐 Unique sources: {len(set(domains))}")
    print(f"🗺️ Countries: {len([c for c in set(countries) if c != 'unknown'])}")
    print(f"🗣️ Languages: {len([l for l in set(languages) if l != 'unknown'])}")
    
    # Top sources
    print(f"\n🥇 TOP NEWS SOURCES:")
    domain_counts = Counter(domains)
    for i, (domain, count) in enumerate(domain_counts.most_common(8), 1):
        percentage = (count / len(articles)) * 100
        print(f"  {i:2d}. {domain:<25} {count:3d} articles ({percentage:4.1f}%)")
    
    # Geographic distribution
    print(f"\n🌍 GEOGRAPHIC DISTRIBUTION:")
    country_counts = Counter([c for c in countries if c != "unknown"])
    for i, (country, count) in enumerate(country_counts.most_common(8), 1):
        percentage = (count / len(articles)) * 100
        print(f"  {i:2d}. {country:<20} {count:3d} articles ({percentage:4.1f}%)")
    
    # Sample articles
    print(f"\n📑 SAMPLE ARTICLES:")
    for i, article in enumerate(articles[:5], 1):
        title = article.get("title", "No title")[:60]
        domain = article.get("domain", "Unknown")
        print(f"  {i}. {title}...")
        print(f"     🌐 {domain}")

def advanced_search():
    """Advanced document search"""
    print("\n" + "="*50)
    print("🔍 ADVANCED DOCUMENT SEARCH")
    print("="*50)
    
    # Get search parameters
    query = input("🔍 Search query: ").strip()
    if not query:
        print("❌ Please enter a search query.")
        return
    
    print("\n⏰ Time period (default: 1w):")
    timespan = input("Enter timespan (1d/3d/1w/2w/1m): ").strip() or "1w"
    
    print("\n📊 Max results (default: 50):")
    try:
        maxrecords = int(input("Enter max results (10-250): ").strip() or "50")
        maxrecords = max(10, min(250, maxrecords))
    except ValueError:
        maxrecords = 50
    
    print("\n📅 Sort order:")
    print("1. Newest first (datedesc)")
    print("2. Oldest first (dateasc)")
    print("3. Most relevant (relevance)")
    sort_choice = input("Select sort (1-3): ").strip()
    sort_map = {"1": "datedesc", "2": "dateasc", "3": "relevance"}
    sort_order = sort_map.get(sort_choice, "datedesc")
    
    print(f"\n🔄 Searching for '{query}'...")
    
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
            print(f"✅ Found {len(articles)} articles")
            
            # Display results
            display_search_results(articles)
            
            # Save results
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"data/api/search_{timestamp}.json"
            Path("data/api").mkdir(parents=True, exist_ok=True)
            save_json(result, filename)
            print(f"\n💾 Search results saved to {filename}")
        else:
            print("❌ No articles found.")
            
    except Exception as e:
        print(f"❌ Search failed: {e}")

def display_search_results(articles):
    """Display search results"""
    print(f"\n📋 SEARCH RESULTS:")
    print("-" * 50)
    
    for i, article in enumerate(articles[:10], 1):
        title = article.get("title", "No title")
        domain = article.get("domain", "Unknown")
        country = article.get("sourcecountry", "Unknown")
        date = article.get("seendate", "Unknown")
        
        print(f"\n{i:2d}. {title}")
        print(f"    🌐 {domain} | 🗺️ {country} | 📅 {date}")
        
        if article.get("url"):
            print(f"    🔗 {article['url']}")

def timeline_analysis():
    """Timeline analysis"""
    print("\n" + "="*50)
    print("📈 TIMELINE ANALYSIS")
    print("="*50)
    
    query = input("🔍 Enter query for timeline: ").strip()
    if not query:
        print("❌ Please enter a search query.")
        return
    
    timespan = input("⏰ Time period (default: 1w): ").strip() or "1w"
    
    print(f"\n🔄 Generating timeline for '{query}' over {timespan}...")
    
    try:
        result = doc_query(
            query=query,
            mode="timelinevol",
            timespan=timespan
        )
        
        if result and "timeline" in result:
            timeline = result["timeline"]
            print(f"✅ Generated timeline with {len(timeline)} data points")
            
            # Display timeline summary
            display_timeline_summary(timeline)
            
            # Save results
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"data/api/timeline_{timestamp}.json"
            Path("data/api").mkdir(parents=True, exist_ok=True)
            save_json(result, filename)
            print(f"\n💾 Timeline saved to {filename}")
        else:
            print("❌ No timeline data found.")
            
    except Exception as e:
        print(f"❌ Timeline generation failed: {e}")

def display_timeline_summary(timeline):
    """Display timeline summary"""
    if not timeline:
        return
    
    values = [point.get("value", 0) for point in timeline]
    
    print(f"\n📈 TIMELINE SUMMARY:")
    print("-" * 30)
    print(f"📊 Data points: {len(timeline)}")
    print(f"📈 Max volume: {max(values):.4f}")
    print(f"📉 Min volume: {min(values):.4f}")
    print(f"📊 Avg volume: {sum(values)/len(values):.4f}")
    
    print(f"\n🕐 RECENT TIME POINTS:")
    for i, point in enumerate(timeline[-10:], 1):
        date = point.get("date", "Unknown")
        value = point.get("value", 0)
        print(f"  {i:2d}. {date} | Volume: {value:.4f}")

def geographic_analysis():
    """Geographic coverage analysis"""
    print("\n" + "="*50)
    print("🗺️ GEOGRAPHIC ANALYSIS")
    print("="*50)
    
    query = input("🔍 Enter query: ").strip()
    if not query:
        print("❌ Please enter a search query.")
        return
    
    print("\n🗺️ Geographic levels:")
    print("1. Country level")
    print("2. State/Province level (adm1)")
    print("3. City/County level (adm2)")
    
    level_choice = input("Select level (1-3): ").strip()
    level_map = {"1": "country", "2": "adm1", "3": "adm2"}
    geo_level = level_map.get(level_choice, "country")
    
    timespan = input("⏰ Time period (default: 1w): ").strip() or "1w"
    
    print(f"\n🔄 Analyzing geographic coverage for '{query}'...")
    
    try:
        result = geo_query(
            query=query,
            mode=geo_level,
            timespan=timespan
        )
        
        if result and "features" in result:
            features = result["features"]
            print(f"✅ Found coverage in {len(features)} regions")
            
            # Display geographic breakdown
            display_geographic_breakdown(features)
            
            # Save results
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"data/api/geo_{geo_level}_{timestamp}.geojson"
            Path("data/api").mkdir(parents=True, exist_ok=True)
            save_json(result, filename)
            print(f"\n💾 Geographic data saved to {filename}")
        else:
            print("❌ No geographic data found.")
            
    except Exception as e:
        print(f"❌ Geographic analysis failed: {e}")

def display_geographic_breakdown(features):
    """Display geographic analysis results"""
    
    # Extract and sort regions by activity
    regions = []
    for feature in features:
        props = feature.get("properties", {})
        regions.append({
            "name": props.get("name", "Unknown"),
            "count": props.get("count", 0)
        })
    
    regions.sort(key=lambda x: x["count"], reverse=True)
    total_count = sum(r["count"] for r in regions)
    
    print(f"\n🌍 GEOGRAPHIC COVERAGE:")
    print("-" * 40)
    print(f"📊 Total mentions: {total_count}")
    print(f"🗺️ Regions covered: {len(regions)}")
    
    print(f"\n🥇 MOST ACTIVE REGIONS:")
    for i, region in enumerate(regions[:15], 1):
        percentage = (region["count"] / total_count * 100) if total_count > 0 else 0
        print(f"  {i:2d}. {region['name']:<30} {region['count']:4d} ({percentage:5.1f}%)")

def browse_files():
    """Browse generated data files"""
    print("\n" + "="*50)
    print("📂 GENERATED DATA FILES")
    print("="*50)
    
    data_dir = Path("data/api")
    if not data_dir.exists():
        print("❌ No data directory found.")
        print("💡 Run some analyses first to generate data files.")
        return
    
    # Get all files
    all_files = list(data_dir.glob("*.json")) + list(data_dir.glob("*.geojson"))
    
    if not all_files:
        print("❌ No data files found.")
        print("💡 Run some analyses to generate data files.")
        return
    
    # Sort by modification time (newest first)
    all_files.sort(key=lambda x: x.stat().st_mtime, reverse=True)
    
    print(f"📄 Found {len(all_files)} data files:")
    print("-" * 40)
    
    for i, file_path in enumerate(all_files, 1):
        size_kb = file_path.stat().st_size // 1024
        mod_time = datetime.fromtimestamp(file_path.stat().st_mtime)
        
        print(f"{i:2d}. {file_path.name}")
        print(f"    📊 Size: {size_kb} KB | 📅 Modified: {mod_time.strftime('%Y-%m-%d %H:%M')}")
    
    # Allow file preview
    while True:
        print(f"\n👀 Enter file number to preview (1-{len(all_files)}) or 'q' to quit:")
        choice = input(">>> ").strip().lower()
        
        if choice == 'q':
            break
        
        try:
            file_idx = int(choice) - 1
            if 0 <= file_idx < len(all_files):
                preview_file(all_files[file_idx])
            else:
                print("❌ Invalid file number.")
        except ValueError:
            print("❌ Please enter a valid number or 'q'.")

def preview_file(file_path):
    """Preview a data file"""
    print(f"\n📄 PREVIEWING: {file_path.name}")
    print("-" * 50)
    
    try:
        with open(file_path, 'r') as f:
            data = json.load(f)
        
        # Show summary based on file type
        if "articles" in data:
            articles = data["articles"]
            print(f"📰 Articles file with {len(articles)} articles")
            
            if articles:
                print(f"\n📑 Sample articles:")
                for i, article in enumerate(articles[:3], 1):
                    title = article.get("title", "No title")[:50]
                    domain = article.get("domain", "Unknown")
                    print(f"  {i}. {title}...")
                    print(f"     🌐 {domain}")
        
        elif "features" in data:
            features = data["features"]
            print(f"🗺️ Geographic file with {len(features)} regions")
            
            if features:
                print(f"\n🌍 Top regions:")
                regions = [(f.get("properties", {}).get("name", "Unknown"), 
                          f.get("properties", {}).get("count", 0)) for f in features]
                regions.sort(key=lambda x: x[1], reverse=True)
                
                for i, (name, count) in enumerate(regions[:5], 1):
                    print(f"  {i}. {name} - {count} mentions")
        
        elif "timeline" in data:
            timeline = data["timeline"]
            print(f"📈 Timeline file with {len(timeline)} data points")
            
            if timeline:
                print(f"\n🕐 Recent points:")
                for point in timeline[-5:]:
                    date = point.get("date", "Unknown")
                    value = point.get("value", 0)
                    print(f"  📅 {date} - Volume: {value:.4f}")
        
        else:
            print("📄 Generic data file")
            print(f"🔑 Keys: {list(data.keys())[:10]}")
            
    except Exception as e:
        print(f"❌ Error reading file: {e}")

def show_documentation():
    """Show documentation and help"""
    print("\n" + "="*70)
    print("ℹ️  GDELT ANALYSIS DOCUMENTATION")
    print("="*70)
    
    print("""
🌍 ABOUT GDELT
--------------
The Global Database of Events, Language, and Tone (GDELT) Project monitors 
global news media in real-time, processing and analyzing news coverage worldwide.

🚀 AVAILABLE TOOLS
-----------------
1. Quick Analysis    - Fast insights on any topic
2. Document Search   - Find specific articles with advanced filters  
3. Timeline Analysis - Track events and coverage over time
4. Geographic Data   - Analyze regional and global coverage patterns
5. File Browser     - Explore and preview generated data

🔍 QUERY TIPS
------------
• Use quotes for exact phrases: "climate change"
• Combine terms with OR: wildfire OR heatwave  
• Use proximity search: near5:"global warming"
• Filter by domain: domain:bbc.com
• Filter by country: sourcecountry:US

📊 DATA FORMATS
--------------
• Articles: JSON files with news articles and metadata
• Timeline: JSON files with time-series volume data
• Geographic: GeoJSON files with regional aggregations

🛠️ TECHNICAL DETAILS
-------------------
This tool interfaces with GDELT 2.0 APIs:
• DOC 2.0: Document search and analysis
• GEO 2.0: Geographic aggregations  
• TV 2.0: Television news monitoring

All data is saved to data/api/ directory for further analysis.
""")

def main():
    """Main application entry point"""
    print_header()
    
    # Check if gdelt_api is available
    try:
        # Test a simple query to verify API access
        print("🔍 Testing GDELT API connection...")
        test_result = doc_query("test", mode="artlist", timespan="1d", maxrecords=1)
        print("✅ GDELT API connection successful!")
    except Exception as e:
        print(f"⚠️ GDELT API test failed: {e}")
        print("💡 You can still browse existing data files.")
    
    # Create data directory if it doesn't exist
    Path("data/api").mkdir(parents=True, exist_ok=True)
    
    try:
        main_menu()
    except KeyboardInterrupt:
        print("\n\n👋 Goodbye! Thanks for using GDELT Dashboard!")
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        print("Please report this issue if it persists.")

if __name__ == "__main__":
    main()

