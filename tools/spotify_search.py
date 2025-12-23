"""
Tool 12: Search Guest Episodes on Spotify

Cross-podcast guest search using Spotify Web API.
"""

import json
from typing import Optional
from utils.cli_context import Context


from models.input_models import SpotifySearchInput
from models.response_format import ResponseFormat
from utils.spotify import (
    get_spotify_credentials,
    get_spotify_access_token,
    search_spotify_episodes,
    filter_episodes_by_year,
    extract_episode_metadata
)
from utils.errors import handle_error


async def transcribe_search_guest_spotify(
    params: SpotifySearchInput,
    ctx: Context = None
) -> str:
    guest_name = params.guest_name
    year = params.year
    max_results = params.max_results
    response_format = params.response_format
    detail_level = params.detail_level

    """
    Search for podcast episodes featuring a specific guest across all podcasts on Spotify.

    This tool searches Spotify's complete podcast catalog to find episodes where a specific
    person appears as a guest. Unlike RSS-based tools that search within a single podcast,
    this searches across ALL podcasts on Spotify.

    Args:
        guest_name: Guest name to search for (e.g., 'Brené Brown', 'Tim Ferriss')
        year: Filter episodes by release year (defaults to current year 2025)
        max_results: Maximum number of episodes to return (1-50, default 5)
        response_format: Output format: 'markdown' or 'json'
        detail_level: Response verbosity: 'concise' (essential data only) or 'detailed' (includes all metadata)
        ctx: MCP context for progress reporting and user interaction

    Returns:
        Formatted response with episode metadata (titles, dates, Spotify links)

    Example:
        # Find 5 most recent Brené Brown episodes from 2025
        transcribe_search_guest_spotify(
            guest_name="Brené Brown",
            year=2025,
            max_results=5
        )

    Note:
        - Returns metadata only (Spotify API doesn't provide audio URLs)
        - To transcribe, find the podcast's RSS feed and use transcribe_podcast_episode
        - Requires SPOTIFY_CLIENT_ID and SPOTIFY_CLIENT_SECRET environment variables
    """
    try:
        # Step 1: Authenticate with Spotify (0.1)
        if ctx:
            await ctx.report_progress(0.1, "Authenticating with Spotify...")

        client_id, client_secret = await get_spotify_credentials(ctx)

        # Step 2: Get access token (0.2)
        if ctx:
            await ctx.report_progress(0.2, "Getting access token...")

        token = await get_spotify_access_token(client_id, client_secret)

        # Step 3: Search for episodes (0.4)
        if ctx:
            await ctx.report_progress(0.4, f"Searching for '{guest_name}' episodes...")

        episodes = await search_spotify_episodes(token, guest_name, limit=50)

        # Handle empty results
        if not episodes:
            if ctx:
                await ctx.report_progress(1.0, "Search complete (no results)")

            return format_empty_results(guest_name, response_format)

        # Step 4: Filter by year (0.6)
        if ctx:
            await ctx.report_progress(0.6, f"Filtering for {year} episodes...")

        filtered_episodes = filter_episodes_by_year(episodes, year)

        # Handle empty year filter
        if not filtered_episodes:
            if ctx:
                await ctx.report_progress(1.0, "Search complete (no results for year)")

            return format_empty_year_results(guest_name, year, len(episodes), response_format)

        # Step 5: Sort and limit results (0.8)
        if ctx:
            await ctx.report_progress(0.8, "Sorting and limiting results...")

        # Sort by release date (most recent first)
        sorted_episodes = sorted(
            filtered_episodes,
            key=lambda x: x.get('release_date', ''),
            reverse=True
        )

        # Limit to max_results
        limited_episodes = sorted_episodes[:max_results]

        # Extract metadata
        episodes_metadata = [extract_episode_metadata(ep) for ep in limited_episodes]

        # Step 6: Complete (1.0)
        if ctx:
            await ctx.report_progress(1.0, "Complete")

        # Format response
        if response_format == ResponseFormat.JSON:
            return json.dumps({
                'found': True,
                'guest_name': guest_name,
                'year_filter': year,
                'total_found': len(filtered_episodes),
                'returned': len(episodes_metadata),
                'episodes': episodes_metadata
            }, indent=2)
        else:
            return format_markdown_response(
                guest_name,
                year,
                len(filtered_episodes),
                episodes_metadata
            )

    except Exception as e:
        return handle_error(e, "Spotify guest search")


def format_empty_results(guest_name: str, response_format: ResponseFormat) -> str:
    """Format response when no episodes are found."""
    if response_format == ResponseFormat.JSON:
        return json.dumps({
            'found': False,
            'guest_name': guest_name,
            'message': 'No episodes found',
            'suggestions': [
                'Check the spelling of the guest name',
                'Try a different search term',
                'Try searching for first or last name only'
            ]
        }, indent=2)
    else:
        return f"""# Spotify Guest Search Results

**Guest**: {guest_name}
**Status**: No episodes found

## Suggestions

- Check the spelling of the guest name
- Try a different search term (e.g., first or last name only)
- Try searching on a different year
- The guest may not have recent podcast appearances

## Alternative

Try using `transcribe_find_podcast_rss` if you know the specific podcast name."""


def format_empty_year_results(guest_name: str, year: int, total_found: int, response_format: ResponseFormat) -> str:
    """Format response when no episodes are found for the specified year."""
    if response_format == ResponseFormat.JSON:
        return json.dumps({
            'found': False,
            'guest_name': guest_name,
            'year_filter': year,
            'total_episodes_all_years': total_found,
            'message': f'No episodes found for {year}',
            'suggestion': f'Try a different year or remove the year filter'
        }, indent=2)
    else:
        return f"""# Spotify Guest Search Results

**Guest**: {guest_name}
**Year Filter**: {year}
**Status**: No episodes found for {year}

Found {total_found} episodes in other years, but none from {year}.

## Suggestions

- Try a different year (e.g., {year - 1} or {year + 1})
- Remove the year filter to see all available episodes
- The guest may not have appeared on podcasts in {year}"""


def format_markdown_response(
    guest_name: str,
    year: int,
    total_found: int,
    episodes: list
) -> str:
    """Format Markdown response with episode list."""
    response = f"""# Spotify Guest Search Results

**Guest**: {guest_name}
**Year Filter**: {year}
**Total Found**: {total_found} episodes
**Showing**: Top {len(episodes)} most recent

## Episodes

"""

    for i, episode in enumerate(episodes, 1):
        response += f"""### {i}. {episode['title']}
- **Released**: {episode['release_date']}
- **Show**: {episode['show_name']}
- **Duration**: {episode['duration_minutes']} minutes
- **Spotify Link**: [{episode['title']}]({episode['spotify_url']})

"""

    response += """---

## Next Steps

These are Spotify episode links. To transcribe an episode:
1. Open the Spotify link in a browser or app
2. Find the podcast's RSS feed using `transcribe_find_podcast_rss`
3. Use `transcribe_parse_rss_feed` to get the audio URL
4. Transcribe with `transcribe_podcast_episode`

**Note**: Spotify API does not provide direct audio URLs. This tool returns metadata only.
"""

    return response
