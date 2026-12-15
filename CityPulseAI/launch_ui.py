#!/usr/bin/env python3
"""
🚀 City Pulse AI - UI Launcher
==============================
This script starts a simple HTTP server to serve the City Pulse AI dashboard.
It automatically opens the dashboard in your default web browser.

Usage:
    python launch_ui.py              # Default port 8000
    python launch_ui.py --port 3000  # Custom port
"""

import os
import sys
import webbrowser
import argparse
from http.server import HTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
import time
import threading

class CustomHTTPRequestHandler(SimpleHTTPRequestHandler):
    """Custom handler for serving UI files"""
    
    def end_headers(self):
        # Cache control for development
        self.send_header('Cache-Control', 'no-store, no-cache, must-revalidate, max-age=0')
        self.send_header('Pragma', 'no-cache')
        super().end_headers()
    
    def log_message(self, format, *args):
        # Better logging
        print(f"[{self.log_date_time_string()}] {format % args}")

def launch_ui(port=8000, auto_open=True):
    """
    Launch HTTP server for UI
    
    Args:
        port: Port number (default: 8000)
        auto_open: Auto-open browser (default: True)
    """
    
    # Determine UI path
    ui_dir = Path(__file__).parent / "ui"
    
    if not ui_dir.exists():
        print(f"❌ Error: UI directory not found: {ui_dir}")
        sys.exit(1)
    
    if not (ui_dir / "index.html").exists():
        print(f"❌ Error: index.html not found in {ui_dir}")
        sys.exit(1)
    
    # Change to UI directory
    os.chdir(ui_dir)
    
    # Create server
    server_address = ("", port)
    httpd = HTTPServer(server_address, CustomHTTPRequestHandler)
    
    url = f"http://localhost:{port}"
    
    print("=" * 70)
    print("🚀 City Pulse AI - Dashboard Launcher")
    print("=" * 70)
    print()
    print(f"✅ Server running at:")
    print(f"   📍 {url}")
    print()
    print(f"📂 Serving files from: {ui_dir}")
    print()
    print("💡 Notes:")
    print("   • dashboard_data.js should serve metrics from metrics.json")
    print("   • To exit: Ctrl+C")
    print()
    
    # Open browser
    if auto_open:
        def open_browser():
            time.sleep(1.5)  # Wait for server to start
            print(f"🌐 Opening browser...")
            webbrowser.open(url)
        
        thread = threading.Thread(target=open_browser, daemon=True)
        thread.start()
    
    print("=" * 70)
    print()
    
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n")
        print("🛑 Server stopped")
        print("👋 Goodbye!")
        sys.exit(0)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="City Pulse AI Dashboard Launcher",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python launch_ui.py              # Use default port 8000
  python launch_ui.py --port 3000  # Use custom port 3000
  python launch_ui.py --no-open    # Don't auto-open browser
        """
    )
    
    parser.add_argument(
        "--port",
        type=int,
        default=8000,
        help="Port number (default: 8000)"
    )
    parser.add_argument(
        "--no-open",
        action="store_true",
        help="Don't auto-open browser"
    )
    
    args = parser.parse_args()
    
    launch_ui(port=args.port, auto_open=not args.no_open)
