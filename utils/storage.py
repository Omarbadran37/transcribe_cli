"""
Dual-file transcript storage utilities.

Manages storage of transcripts as dual files:
- Raw transcripts: JSON format in transcripts/raw/
- Formatted transcripts: Markdown format in transcripts/formatted/

Filename pattern: {show_name}-{title}-{YYYY-MM-DD}-raw.json and {show_name}-{title}-{YYYY-MM-DD}.md
"""

import json
import re
from pathlib import Path
from typing import Optional, Tuple
from datetime import datetime

# Base directories
TRANSCRIPTS_BASE = Path(__file__).parent.parent / "transcripts"
RAW_DIR = TRANSCRIPTS_BASE / "raw"
FORMATTED_DIR = TRANSCRIPTS_BASE / "formatted"

# Ensure directories exist
RAW_DIR.mkdir(parents=True, exist_ok=True)
FORMATTED_DIR.mkdir(parents=True, exist_ok=True)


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
    # Handle None or empty string
    if not text:
        return "Unknown"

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
) -> Tuple[Path, Path]:
    """
    Generate file paths for raw and formatted transcript files.

    Args:
        show_name: Show/channel name
        title: Episode/video title
        date: Publication date (YYYY-MM-DD format)

    Returns:
        Tuple of (raw_path, formatted_path)

    Examples:
        >>> get_transcript_paths("How I Built This", "Gymshark Episode", "2025-11-17")
        (Path('.../raw/How_I_Built_This-Gymshark_Episode-2025-11-17-raw.json'),
         Path('.../formatted/How_I_Built_This-Gymshark_Episode-2025-11-17.md'))
    """
    # Sanitize components
    safe_show = sanitize_filename(show_name, max_length=50)
    safe_title = sanitize_filename(title, max_length=100)

    # Build base filename: {show}-{title}-{date}
    base_filename = f"{safe_show}-{safe_title}-{date}"

    # Generate paths
    raw_path = RAW_DIR / f"{base_filename}-raw.json"
    formatted_path = FORMATTED_DIR / f"{base_filename}.md"

    return raw_path, formatted_path


def check_transcript_exists(
    show_name: str,
    title: str,
    date: str
) -> Tuple[bool, Optional[Path], Optional[Path]]:
    """
    Check if transcript files already exist on disk.

    Args:
        show_name: Show/channel name
        title: Episode/video title
        date: Publication date (YYYY-MM-DD format)

    Returns:
        Tuple of (exists, raw_path, formatted_path)
        - exists: True if BOTH files exist
        - raw_path: Path to raw file (or None if doesn't exist)
        - formatted_path: Path to formatted file (or None if doesn't exist)
    """
    raw_path, formatted_path = get_transcript_paths(show_name, title, date)

    raw_exists = raw_path.exists()
    formatted_exists = formatted_path.exists()

    both_exist = raw_exists and formatted_exists

    return both_exist, raw_path if raw_exists else None, formatted_path if formatted_exists else None


def save_transcript_dual(
    raw_transcript: str,
    formatted_transcript: str,
    show_name: str,
    title: str,
    date: str,
    metadata: Optional[dict] = None
) -> Tuple[Path, Path]:
    """
    Save transcript as dual files (raw JSON + formatted MD).

    Args:
        raw_transcript: Raw transcript text (Speaker A/B/C labels)
        formatted_transcript: Formatted transcript (markdown)
        show_name: Show/channel name
        title: Episode/video title
        date: Publication date (YYYY-MM-DD format)
        metadata: Optional metadata dict to include in raw JSON

    Returns:
        Tuple of (raw_path, formatted_path) where files were saved

    Raises:
        IOError: If file write fails
    """
    raw_path, formatted_path = get_transcript_paths(show_name, title, date)

    # Prepare raw JSON data
    raw_data = {
        "raw_transcript": raw_transcript,
        "metadata": metadata or {},
        "show_name": show_name,
        "title": title,
        "date": date,
        "saved_at": datetime.now().isoformat()
    }

    # Save raw JSON file
    try:
        with open(raw_path, 'w', encoding='utf-8') as f:
            json.dump(raw_data, f, indent=2, ensure_ascii=False)
    except Exception as e:
        raise IOError(f"Failed to save raw transcript to {raw_path}: {str(e)}")

    # Save formatted MD file
    try:
        with open(formatted_path, 'w', encoding='utf-8') as f:
            f.write(formatted_transcript)
    except Exception as e:
        # Clean up raw file if formatted save fails
        if raw_path.exists():
            raw_path.unlink()
        raise IOError(f"Failed to save formatted transcript to {formatted_path}: {str(e)}")

    return raw_path, formatted_path


def load_transcript(
    show_name: str,
    title: str,
    date: str,
    load_raw: bool = False
) -> Optional[str]:
    """
    Load transcript from disk.

    Args:
        show_name: Show/channel name
        title: Episode/video title
        date: Publication date (YYYY-MM-DD format)
        load_raw: If True, load raw transcript; if False, load formatted (default)

    Returns:
        Transcript text, or None if file doesn't exist
    """
    raw_path, formatted_path = get_transcript_paths(show_name, title, date)

    if load_raw:
        if not raw_path.exists():
            return None
        try:
            with open(raw_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return data.get('raw_transcript')
        except Exception:
            return None
    else:
        if not formatted_path.exists():
            return None
        try:
            with open(formatted_path, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception:
            return None


def list_transcripts(directory: str = "all") -> list[dict]:
    """
    List all transcript files.

    Args:
        directory: Which directory to list ("raw", "formatted", or "all")

    Returns:
        List of transcript metadata dicts with keys: show_name, title, date, raw_path, formatted_path
    """
    transcripts = []

    if directory in ("raw", "all"):
        for raw_file in RAW_DIR.glob("*-raw.json"):
            # Parse filename: {show}-{title}-{date}-raw.json
            stem = raw_file.stem[:-4]  # Remove "-raw"
            parts = stem.rsplit('-', 1)  # Split on last hyphen (date)

            if len(parts) == 2:
                name_and_title = parts[0]
                date = parts[1]

                # Split show and title (first hyphen)
                name_parts = name_and_title.split('-', 1)
                if len(name_parts) == 2:
                    show_name, title = name_parts

                    formatted_path = FORMATTED_DIR / f"{stem}.md"

                    transcripts.append({
                        "show_name": show_name.replace('_', ' '),
                        "title": title.replace('_', ' '),
                        "date": date,
                        "raw_path": str(raw_file),
                        "formatted_path": str(formatted_path) if formatted_path.exists() else None
                    })

    return transcripts


def get_fallback_date() -> str:
    """
    Get current date as fallback when publication date is unavailable.

    Returns:
        Current date in YYYY-MM-DD format
    """
    return datetime.now().strftime("%Y-%m-%d")
