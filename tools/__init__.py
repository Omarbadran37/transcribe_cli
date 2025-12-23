"""MCP tools for transcribe server."""

# Tools auto-register via @mcp.tool() decorators
# Import all tools to trigger registration
from . import (
    youtube_transcript,
    podcast_rss,
    podcast_parse,
    podcast_transcribe,
    format_transcript,
)

# Import batch tools (simplified to 3 tools)
from .batch import (
    submit,
    status,
    results,
)
