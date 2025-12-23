"""
Response formatting utilities for MCP tools.
"""

import json
from typing import Any
from enum import Enum

from config.constants import CHARACTER_LIMIT


class ResponseFormat(str, Enum):
    """Output format for tool responses."""
    MARKDOWN = "markdown"
    JSON = "json"


def format_response(data: Any, format_type: ResponseFormat, truncate: bool = True) -> str:
    """
    Format response according to requested format.

    Args:
        data: Data to format
        format_type: ResponseFormat enum
        truncate: Whether to check character limit

    Returns:
        Formatted string response
    """
    if format_type == ResponseFormat.JSON:
        result = json.dumps(data, indent=2, ensure_ascii=False)
    else:
        # Markdown format
        if isinstance(data, str):
            result = data
        else:
            result = json.dumps(data, indent=2, ensure_ascii=False)

    # Check character limit
    if truncate and len(result) > CHARACTER_LIMIT:
        truncated = result[:CHARACTER_LIMIT]
        result = truncated + f"\n\n... [TRUNCATED: Response exceeded {CHARACTER_LIMIT} character limit. Use filters or pagination to reduce results.]"

    return result
