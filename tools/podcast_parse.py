"""
Tool 3: Parse Podcast RSS Feed

Parses RSS feeds to list available podcast episodes.
"""

import json
from utils.cli_context import Context


from models.input_models import ParseRSSInput
from models.response_format import ResponseFormat
from utils.podcast import parse_rss_feed
from utils.response import format_response
from utils.errors import handle_error


async def transcribe_parse_rss_feed(
    params: ParseRSSInput,
    ctx: Context = None
) -> str:
    rss_url = params.rss_url
    max_episodes = params.max_episodes
    response_format = params.response_format
    detail_level = params.detail_level

    """
    List podcast episodes from RSS feed with titles, audio URLs, dates, durations.

    Args:
        rss_url: RSS feed URL (e.g., 'https://feeds.megaphone.fm/lexfridmanpodcast')
        max_episodes: Maximum number of episodes to return (1-50)
        response_format: Output format: 'markdown' or 'json'
        detail_level: Response verbosity: 'concise' (essential data only) or 'detailed' (includes all metadata)
    """
    try:
        if ctx:
            await ctx.report_progress(0.3, "Fetching RSS feed...")

        # Parse RSS feed
        episodes = parse_rss_feed(rss_url, max_episodes)

        if ctx:
            await ctx.report_progress(0.8, f"Found {len(episodes)} episodes")

        if not episodes:
            return format_response({
                "rss_url": rss_url,
                "total_episodes": 0,
                "episodes": [],
                "message": "No episodes found in this RSS feed."
            }, response_format)

        # Format response
        if response_format == ResponseFormat.JSON:
            return json.dumps({
                "rss_url": rss_url,
                "total_episodes": len(episodes),
                "episodes": episodes
            }, indent=2)
        else:
            lines = [
                f"# Podcast Episodes",
                f"",
                f"**RSS Feed**: {rss_url}",
                f"**Total Episodes Retrieved**: {len(episodes)}",
                f"",
                f"## Episodes",
                f""
            ]

            for i, episode in enumerate(episodes, 1):
                lines.append(f"### {i}. {episode['title']}")
                lines.append(f"- **Published**: {episode.get('pub_date', 'Unknown')}")
                lines.append(f"- **Duration**: {episode.get('duration', 'Unknown')}")
                lines.append(f"- **Audio URL**: {episode['audio_url']}")
                if episode.get('description'):
                    lines.append(f"- **Description**: {episode['description']}")
                lines.append("")

            lines.extend([
                "---",
                "",
                "## Next Steps",
                "",
                "Use `transcribe_podcast_episode` with an audio_url to transcribe an episode.",
                f"Example: `audio_url: {episodes[0]['audio_url']}`"
            ])

            return "\n".join(lines)

    except Exception as e:
        return handle_error(e, "RSS feed parsing")
