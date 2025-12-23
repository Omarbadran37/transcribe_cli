"""
Configuration constants for transcribe MCP server.
"""

from pathlib import Path

# Directory constants
CACHE_DIR = Path.home() / ".cache" / "transcribe_mcp"
OUTPUT_DIR = CACHE_DIR / "transcripts"  # Save transcripts in cache directory (user-writable)
CHARACTER_LIMIT = 25000

# Gemini constants
GEMINI_FILE_SIZE_THRESHOLD = 20 * 1024 * 1024  # 20MB


def ensure_directories():
    """
    Ensure cache directories exist (lazy initialization).

    Call this before any file operations that need the directories.
    Deferred from module level to avoid blocking on server startup.
    """
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
