#!/usr/bin/env python3
"""
Entry point for the Brutalist Transcription UI.

Usage:
    python run_ui.py

Or install UI dependencies first:
    pip install -r requirements-ui.txt
    python run_ui.py
"""

import sys
import os

# Add the parent directory to the path to import from 'ui'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from ui.app import TranscribeApp
except ImportError as e:
    print("ERROR: Failed to import UI dependencies.")
    print(f"Details: {e}")
    print("\nPlease install UI dependencies:")
    print("  pip install -r requirements-ui.txt")
    sys.exit(1)


def main():
    """Run the brutalist UI application"""
    print("Starting Transcribe CLI Brutalist UI...")
    print("Press Ctrl+C to quit\n")

    app = TranscribeApp()
    app.run()


if __name__ == "__main__":
    main()
