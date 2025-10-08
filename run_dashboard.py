#!/usr/bin/env python3
"""
Simple script to run just the fraud detection dashboard
"""
import sys
import os

# Add project root to path
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.append(project_root)

def main():
    """Run the dashboard"""
    try:
        from src.visualization.dashboard import FraudDashboard
        
        print("🔍 Starting Fraud Detection Dashboard...")
        print("📊 Dashboard will open in your browser")
        print("🛑 Press Ctrl+C to stop")
        
        # Create and run dashboard
        dashboard = FraudDashboard()
        dashboard.run()
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("💡 Make sure all dependencies are installed:")
        print("   pip install -r requirements.txt")
    except Exception as e:
        print(f"❌ Error running dashboard: {e}")
        print("💡 Check if Neo4j is running and accessible")

if __name__ == "__main__":
    main()
