"""
Tool 2: Find Podcast RSS Feed

Searches for podcast RSS feeds using multiple discovery strategies.
"""

import json
from utils.cli_context import Context


from models.input_models import FindPodcastInput
from models.response_format import ResponseFormat
from utils.podcast import find_podcast_rss_feed
from utils.response import format_response
from utils.errors import handle_error


async def transcribe_find_podcast_rss(
    params: FindPodcastInput,
    ctx: Context = None
) -> str:
    podcast_name = params.podcast_name
    response_format = params.response_format
    detail_level = params.detail_level

    """
    Find podcast RSS feed by name using Podcastindex, Apple Podcasts, and common hosts.

    Args:
        podcast_name: Podcast name to search for (e.g., 'Lex Fridman Podcast', 'The Daily')
        response_format: Output format: 'markdown' or 'json'
        detail_level: Response verbosity: 'concise' (essential data only) or 'detailed' (includes all metadata)
    """
    try:
        if ctx:
            await ctx.report_progress(0.2, "Searching podcast directories...")

        # Search for RSS feed
        result = await find_podcast_rss_feed(podcast_name)

        if not result:
            return format_response({
                "found": False,
                "podcast_name": podcast_name,
                "message": f"Could not find RSS feed for '{podcast_name}'. Try:\n1. Checking the exact podcast name\n2. Searching on Apple Podcasts or Spotify first\n3. Using a different search term"
            }, response_format)

        if ctx:
            await ctx.report_progress(1.0, "Found RSS feed")

        # Format response
        if response_format == ResponseFormat.JSON:
            result['found'] = True
            result['podcast_name'] = podcast_name
            return json.dumps(result, indent=2)
        else:
            return f"""# Podcast RSS Feed Found

**Podcast**: {result.get('title', podcast_name)}
**RSS URL**: {result['rss_url']}
**Source**: {result.get('source', 'Unknown')}
**Description**: {result.get('description', 'No description available')}

## Next Steps

Use `transcribe_parse_rss_feed` with this RSS URL to list available episodes:
```
rss_url: {result['rss_url']}
```"""

    except Exception as e:
        return handle_error(e, "Podcast RSS feed discovery")
