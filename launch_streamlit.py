"""
Simple Streamlit launcher with fallback for missing dependencies
"""

import subprocess
import sys
import os
from pathlib import Path

def check_streamlit():
    """Check if streamlit is available"""
    try:
        import streamlit
        return True
    except ImportError:
        return False

def install_minimal_deps():
    """Install just the essential dependencies"""
    print("Installing minimal Streamlit dependencies...")
    try:
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", 
            "streamlit==1.48.0", "--no-deps"
        ])
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", 
            "pandas>=1.3.0", "plotly>=5.0.0", "--no-deps"
        ])
        return True
    except subprocess.CalledProcessError:
        return False

def launch_streamlit():
    """Launch the Streamlit app"""
    if not check_streamlit():
        print("Streamlit not found. Attempting minimal installation...")
        if not install_minimal_deps():
            print("❌ Could not install Streamlit. Please free up disk space and run:")
            print("pip install streamlit plotly pandas")
            return False
    
    print("🚀 Launching GDELT Streamlit Dashboard...")
    print("📱 The app will open in your browser at http://localhost:8501")
    print("🛑 Press Ctrl+C to stop the server")
    
    try:
        subprocess.run([
            sys.executable, "-m", "streamlit", "run", "streamlit_app.py",
            "--server.port", "8501",
            "--browser.gatherUsageStats", "false"
        ])
    except KeyboardInterrupt:
        print("\n👋 Streamlit app stopped.")
    except FileNotFoundError:
        print("❌ streamlit_app.py not found!")

if __name__ == "__main__":
    launch_streamlit()

