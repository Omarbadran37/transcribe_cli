import json
import os
from pathlib import Path
from typing import Optional, Dict, Any
from datetime import datetime

CACHE_DIR = Path(__file__).parent.parent / "cache"


def _ensure_cache_dir():
    """Ensure cache directory exists (lazy initialization)."""
    CACHE_DIR.mkdir(exist_ok=True)


def get_cache_key(source_id: str, source_type: str) -> str:
    return f"{source_type}_{source_id}"

async def get_cached_transcript(cache_key: str) -> Optional[Dict[str, Any]]:
    cache_file = CACHE_DIR / f"{cache_key}.json"
    if cache_file.exists():
        try:
            with open(cache_file, 'r') as f:
                return json.load(f)
        except Exception:
            return None
    return None

async def save_to_cache(
    cache_key: str,
    raw_transcript: str,
    metadata: Dict[str, Any],
    formatted_transcript: Optional[str] = None,
    format_version: Optional[str] = None
):
    _ensure_cache_dir()
    cache_file = CACHE_DIR / f"{cache_key}.json"
    data = {
        "transcript": raw_transcript,
        "raw_transcript": raw_transcript,
        "metadata": metadata,
        "formatted_transcript": formatted_transcript,
        "format_version": format_version,
        "cached_at": datetime.now().isoformat()
    }
    with open(cache_file, 'w') as f:
        json.dump(data, f, indent=2)

async def update_cached_formatted(cache_key: str, formatted_transcript: str, format_version: str):
    _ensure_cache_dir()
    cache_file = CACHE_DIR / f"{cache_key}.json"
    if cache_file.exists():
        with open(cache_file, 'r') as f:
            data = json.load(f)
        data["formatted_transcript"] = formatted_transcript
        data["format_version"] = format_version
        with open(cache_file, 'w') as f:
            json.dump(data, f, indent=2)
