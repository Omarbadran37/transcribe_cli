"""
Google Cloud Storage implementation for dual-file transcript storage.

Drop-in replacement for storage.py that uses GCS instead of local filesystem.
Maintains identical interface for seamless migration.

Bucket structure:
- transcripts/raw/{show_name}-{title}-{YYYY-MM-DD}-raw.json
- transcripts/formatted/{show_name}-{title}-{YYYY-MM-DD}.md
"""

import json
import re
from typing import Optional, Tuple
from datetime import datetime
from google.cloud import storage
import os

# GCS Configuration
BUCKET_NAME = os.environ.get('GCS_BUCKET_NAME', 'transcripts-mcp-storage-prod')
RAW_PREFIX = 'transcripts/raw/'
FORMATTED_PREFIX = 'transcripts/formatted/'

# Initialize GCS client (lazy loaded)
_storage_client = None


def get_storage_client():
    """Get or create GCS client instance."""
    global _storage_client
    if _storage_client is None:
        _storage_client = storage.Client()
    return _storage_client


def get_bucket():
    """Get the GCS bucket for transcript storage."""
    client = get_storage_client()
    return client.bucket(BUCKET_NAME)


def sanitize_filename(text: str, max_length: int = 100) -> str:
    """
    Sanitize text for safe use in filenames.

    Rules:
    - Remove special characters (keep alphanumeric, spaces, hyphens)
    - Replace spaces with underscores
    - Truncate to max_length
    - Strip leading/trailing underscores

    Args:
        text: Text to sanitize
        max_length: Maximum length of output (default 100)

    Returns:
        Sanitized filename-safe string

    Examples:
        >>> sanitize_filename("How I Built This")
        'How_I_Built_This'
        >>> sanitize_filename("Episode #123: The Story!")
        'Episode_123_The_Story'
    """
    # Remove special chars, keep alphanumeric + spaces + hyphens
    safe = re.sub(r'[^\w\s-]', '', text)
    # Replace spaces with underscores
    safe = safe.replace(' ', '_')
    # Replace multiple underscores with single
    safe = re.sub(r'_+', '_', safe)
    # Truncate to max length
    safe = safe[:max_length]
    # Strip leading/trailing underscores
    return safe.strip('_')


def get_transcript_paths(
    show_name: str,
    title: str,
    date: str
) -> Tuple[str, str]:
    """
    Generate GCS object keys for raw and formatted transcript files.

    Args:
        show_name: Show/channel name
        title: Episode/video title
        date: Publication date (YYYY-MM-DD format)

    Returns:
        Tuple of (raw_key, formatted_key)

    Examples:
        >>> get_transcript_paths("How I Built This", "Gymshark Episode", "2025-11-17")
        ('transcripts/raw/How_I_Built_This-Gymshark_Episode-2025-11-17-raw.json',
         'transcripts/formatted/How_I_Built_This-Gymshark_Episode-2025-11-17.md')
    """
    # Sanitize components
    safe_show = sanitize_filename(show_name, max_length=50)
    safe_title = sanitize_filename(title, max_length=100)

    # Build base filename: {show}-{title}-{date}
    base_filename = f"{safe_show}-{safe_title}-{date}"

    # Generate GCS keys
    raw_key = f"{RAW_PREFIX}{base_filename}-raw.json"
    formatted_key = f"{FORMATTED_PREFIX}{base_filename}.md"

    return raw_key, formatted_key


def check_transcript_exists(
    show_name: str,
    title: str,
    date: str
) -> Tuple[bool, Optional[str], Optional[str]]:
    """
    Check if transcript files already exist in GCS.

    Args:
        show_name: Show/channel name
        title: Episode/video title
        date: Publication date (YYYY-MM-DD format)

    Returns:
        Tuple of (exists, raw_key, formatted_key)
        - exists: True if BOTH files exist
        - raw_key: GCS key to raw file (or None if doesn't exist)
        - formatted_key: GCS key to formatted file (or None if doesn't exist)
    """
    bucket = get_bucket()
    raw_key, formatted_key = get_transcript_paths(show_name, title, date)

    # Check if blobs exist
    raw_blob = bucket.blob(raw_key)
    formatted_blob = bucket.blob(formatted_key)

    raw_exists = raw_blob.exists()
    formatted_exists = formatted_blob.exists()

    both_exist = raw_exists and formatted_exists

    return both_exist, raw_key if raw_exists else None, formatted_key if formatted_exists else None


def save_transcript_dual(
    raw_transcript: str,
    formatted_transcript: str,
    show_name: str,
    title: str,
    date: str,
    metadata: Optional[dict] = None
) -> Tuple[str, str]:
    """
    Save transcript as dual files in GCS (raw JSON + formatted MD).

    Args:
        raw_transcript: Raw transcript text (Speaker A/B/C labels)
        formatted_transcript: Formatted transcript (markdown)
        show_name: Show/channel name
        title: Episode/video title
        date: Publication date (YYYY-MM-DD format)
        metadata: Optional metadata dict to include in raw JSON

    Returns:
        Tuple of (raw_key, formatted_key) where files were saved

    Raises:
        Exception: If upload fails
    """
    bucket = get_bucket()
    raw_key, formatted_key = get_transcript_paths(show_name, title, date)

    # Prepare raw JSON data
    raw_data = {
        "raw_transcript": raw_transcript,
        "metadata": metadata or {},
        "show_name": show_name,
        "title": title,
        "date": date,
        "saved_at": datetime.now().isoformat()
    }

    try:
        # Save raw JSON file to GCS
        raw_blob = bucket.blob(raw_key)
        raw_blob.upload_from_string(
            json.dumps(raw_data, indent=2, ensure_ascii=False),
            content_type='application/json'
        )

        # Save formatted MD file to GCS
        formatted_blob = bucket.blob(formatted_key)
        formatted_blob.upload_from_string(
            formatted_transcript,
            content_type='text/markdown'
        )

        return raw_key, formatted_key

    except Exception as e:
        raise Exception(f"Failed to save transcript to GCS: {str(e)}")


def load_transcript(
    show_name: str,
    title: str,
    date: str,
    load_raw: bool = False
) -> Optional[str]:
    """
    Load transcript from GCS.

    Args:
        show_name: Show/channel name
        title: Episode/video title
        date: Publication date (YYYY-MM-DD format)
        load_raw: If True, load raw transcript; if False, load formatted (default)

    Returns:
        Transcript text, or None if file doesn't exist
    """
    bucket = get_bucket()
    raw_key, formatted_key = get_transcript_paths(show_name, title, date)

    try:
        if load_raw:
            raw_blob = bucket.blob(raw_key)
            if not raw_blob.exists():
                return None
            content = raw_blob.download_as_text()
            data = json.loads(content)
            return data.get('raw_transcript')
        else:
            formatted_blob = bucket.blob(formatted_key)
            if not formatted_blob.exists():
                return None
            return formatted_blob.download_as_text()
    except Exception:
        return None


def list_transcripts(directory: str = "all") -> list[dict]:
    """
    List all transcript files in GCS.

    Args:
        directory: Which directory to list ("raw", "formatted", or "all")

    Returns:
        List of transcript metadata dicts with keys: show_name, title, date, raw_key, formatted_key
    """
    bucket = get_bucket()
    transcripts = []

    if directory in ("raw", "all"):
        # List blobs in raw prefix
        blobs = bucket.list_blobs(prefix=RAW_PREFIX)

        for blob in blobs:
            if blob.name.endswith('-raw.json'):
                # Extract filename from key
                filename = blob.name.replace(RAW_PREFIX, '')
                # Parse filename: {show}-{title}-{date}-raw.json
                stem = filename[:-9]  # Remove "-raw.json"
                parts = stem.rsplit('-', 1)  # Split on last hyphen (date)

                if len(parts) == 2:
                    name_and_title = parts[0]
                    date = parts[1]

                    # Split show and title (first hyphen)
                    name_parts = name_and_title.split('-', 1)
                    if len(name_parts) == 2:
                        show_name, title = name_parts

                        raw_key = blob.name
                        formatted_key = f"{FORMATTED_PREFIX}{stem}.md"

                        # Check if formatted exists
                        formatted_blob = bucket.blob(formatted_key)
                        formatted_exists = formatted_blob.exists()

                        transcripts.append({
                            "show_name": show_name.replace('_', ' '),
                            "title": title.replace('_', ' '),
                            "date": date,
                            "raw_key": raw_key,
                            "formatted_key": formatted_key if formatted_exists else None,
                            "size_bytes": blob.size,
                            "updated": blob.updated.isoformat() if blob.updated else None
                        })

    return transcripts


def get_fallback_date() -> str:
    """
    Get current date as fallback when publication date is unavailable.

    Returns:
        Current date in YYYY-MM-DD format
    """
    return datetime.now().strftime("%Y-%m-%d")


def delete_transcript(
    show_name: str,
    title: str,
    date: str
) -> bool:
    """
    Delete transcript files from GCS (both raw and formatted).

    Args:
        show_name: Show/channel name
        title: Episode/video title
        date: Publication date (YYYY-MM-DD format)

    Returns:
        True if deletion succeeded
    """
    bucket = get_bucket()
    raw_key, formatted_key = get_transcript_paths(show_name, title, date)

    try:
        # Delete both blobs
        raw_blob = bucket.blob(raw_key)
        formatted_blob = bucket.blob(formatted_key)

        if raw_blob.exists():
            raw_blob.delete()
        if formatted_blob.exists():
            formatted_blob.delete()

        return True
    except Exception:
        return False
