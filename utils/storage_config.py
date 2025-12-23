"""
Storage configuration switcher.

Allows easy toggle between local filesystem and Google Cloud Storage
based on environment variable.

Usage:
    # Set storage backend via environment variable
    export STORAGE_BACKEND=gcs  # or 'local' (default)

    # In your code
    from utils.storage_config import (
        check_transcript_exists,
        save_transcript_dual,
        load_transcript,
        list_transcripts,
        get_transcript_paths,
        sanitize_filename,
        get_fallback_date
    )

    # Use storage functions normally - backend is transparent
    exists, raw, formatted = check_transcript_exists("How I Built This", "Episode 1", "2025-11-17")
"""

import os
import sys

# Determine storage backend from environment
STORAGE_BACKEND = os.environ.get('STORAGE_BACKEND', 'local').lower()

if STORAGE_BACKEND == 'gcs':
    print("📦 Using Google Cloud Storage for transcripts", file=sys.stderr)
    from .storage_gcs import (
        check_transcript_exists,
        save_transcript_dual,
        load_transcript,
        list_transcripts,
        get_transcript_paths,
        sanitize_filename,
        get_fallback_date,
        delete_transcript,
        RAW_PREFIX,
        FORMATTED_PREFIX
    )

    def get_storage_paths():
        """Get storage paths for GCS backend."""
        return {
            'raw': RAW_PREFIX,
            'formatted': FORMATTED_PREFIX,
            'backend': 'gcs'
        }
else:
    print("📁 Using local filesystem for transcripts", file=sys.stderr)
    from .storage import (
        check_transcript_exists,
        save_transcript_dual,
        load_transcript,
        list_transcripts,
        get_transcript_paths,
        sanitize_filename,
        get_fallback_date,
        RAW_DIR,
        FORMATTED_DIR
    )

    def get_storage_paths():
        """Get storage paths for local filesystem backend."""
        return {
            'raw': RAW_DIR,
            'formatted': FORMATTED_DIR,
            'backend': 'local'
        }

    # Add delete_transcript stub for local storage compatibility
    def delete_transcript(show_name: str, title: str, date: str) -> bool:
        """Delete transcript files (local filesystem version)."""
        from pathlib import Path
        raw_path, formatted_path = get_transcript_paths(show_name, title, date)

        deleted = False
        if isinstance(raw_path, Path) and raw_path.exists():
            raw_path.unlink()
            deleted = True
        if isinstance(formatted_path, Path) and formatted_path.exists():
            formatted_path.unlink()
            deleted = True

        return deleted


# Export all storage functions
__all__ = [
    'check_transcript_exists',
    'save_transcript_dual',
    'load_transcript',
    'list_transcripts',
    'get_transcript_paths',
    'get_storage_paths',
    'sanitize_filename',
    'get_fallback_date',
    'delete_transcript',
    'STORAGE_BACKEND'
]
