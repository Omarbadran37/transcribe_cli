"""
Spotify API utilities for guest episode search.

Provides authentication, search, and metadata extraction for Spotify episodes.
"""

import os
import time
import json
from typing import Dict, List, Optional, Tuple
from urllib.parse import quote
import httpx
from mcp.server.fastmcp import Context


# Token cache to minimize authentication requests
_token_cache = {
    'access_token': None,
    'expires_at': 0
}


async def get_spotify_credentials(ctx: Context) -> Tuple[str, str]:
    """
    Get Spotify credentials from environment or elicit from user.

    Follows utils/gemini.py:23-57 pattern:
    1. Try SPOTIFY_CLIENT_ID and SPOTIFY_CLIENT_SECRET env vars
    2. Request via ctx.request_user_input() if missing
    3. Raise ValueError with actionable message if still missing

    Args:
        ctx: MCP context for user interaction

    Returns:
        Tuple of (client_id, client_secret)

    Raises:
        ValueError: If credentials cannot be obtained
    """
    # Try environment variables first
    client_id = os.getenv("SPOTIFY_CLIENT_ID")
    client_secret = os.getenv("SPOTIFY_CLIENT_SECRET")

    # Elicit client ID if missing
    if not client_id:
        if ctx:
            client_id = await ctx.request_user_input(
                prompt=(
                    "Please provide your Spotify Client ID.\n\n"
                    "To get credentials:\n"
                    "1. Go to https://developer.spotify.com/dashboard\n"
                    "2. Create a new app (or use existing)\n"
                    "3. Copy the Client ID\n\n"
                    "Enter Client ID:"
                )
            )

        if not client_id or not client_id.strip():
            raise ValueError(
                "Spotify Client ID is required.\n\n"
                "To get credentials:\n"
                "1. Visit https://developer.spotify.com/dashboard\n"
                "2. Create a new app\n"
                "3. Set SPOTIFY_CLIENT_ID environment variable\n"
                "4. Or add to .env file: SPOTIFY_CLIENT_ID=your_client_id"
            )

    # Elicit client secret if missing
    if not client_secret:
        if ctx:
            client_secret = await ctx.request_user_input(
                prompt=(
                    "Please provide your Spotify Client Secret.\n\n"
                    "To get credentials:\n"
                    "1. Go to https://developer.spotify.com/dashboard\n"
                    "2. Open your app settings\n"
                    "3. Copy the Client Secret\n\n"
                    "Enter Client Secret:"
                )
            )

        if not client_secret or not client_secret.strip():
            raise ValueError(
                "Spotify Client Secret is required.\n\n"
                "To get credentials:\n"
                "1. Visit https://developer.spotify.com/dashboard\n"
                "2. Open your app settings\n"
                "3. Set SPOTIFY_CLIENT_SECRET environment variable\n"
                "4. Or add to .env file: SPOTIFY_CLIENT_SECRET=your_client_secret"
            )

    return client_id.strip(), client_secret.strip()


async def get_spotify_access_token(client_id: str, client_secret: str) -> str:
    """
    Get access token using client credentials flow.

    Cache token for 3600 seconds (1 hour) to minimize auth requests.
    Uses global _token_cache dict: {'access_token': str, 'expires_at': float}

    Args:
        client_id: Spotify client ID
        client_secret: Spotify client secret

    Returns:
        Access token string

    Raises:
        httpx.HTTPStatusError: If authentication fails
    """
    # Check if cached token is still valid (with 60 second buffer)
    current_time = time.time()
    if _token_cache['access_token'] and current_time < _token_cache['expires_at']:
        return _token_cache['access_token']

    # Request new token
    token_url = "https://accounts.spotify.com/api/token"

    async with httpx.AsyncClient() as client:
        response = await client.post(
            token_url,
            data={
                'grant_type': 'client_credentials',
                'client_id': client_id,
                'client_secret': client_secret
            },
            headers={'Content-Type': 'application/x-www-form-urlencoded'},
            timeout=30.0
        )
        response.raise_for_status()
        data = response.json()

    # Cache the token with 60 second buffer
    access_token = data['access_token']
    expires_in = data.get('expires_in', 3600)
    _token_cache['access_token'] = access_token
    _token_cache['expires_at'] = current_time + expires_in - 60

    return access_token


async def search_spotify_episodes(token: str, query: str, limit: int = 50) -> List[Dict]:
    """
    Search episodes using /v1/search endpoint with type=episode.

    URL-encode query using urllib.parse.quote for special characters (é in Brené).
    Use httpx.AsyncClient() following utils/gemini.py pattern.

    Args:
        token: Spotify access token
        query: Search query (e.g., "Brené Brown")
        limit: Maximum results to return (1-50)

    Returns:
        List of episode dictionaries from Spotify API

    Raises:
        httpx.HTTPStatusError: If search fails
    """
    # URL encode the query for special characters
    encoded_query = quote(query)
    search_url = f"https://api.spotify.com/v1/search?q={encoded_query}&type=episode&limit={limit}"

    async with httpx.AsyncClient() as client:
        response = await client.get(
            search_url,
            headers={'Authorization': f'Bearer {token}'},
            timeout=30.0
        )
        response.raise_for_status()
        data = response.json()

    # Extract episodes from response
    episodes = data.get('episodes', {}).get('items', [])
    return episodes


def filter_episodes_by_year(episodes: List[Dict], year: int) -> List[Dict]:
    """
    Client-side year filtering (Spotify API doesn't support year filter for episodes).

    Match episodes where release_date starts with year string (e.g., "2025").

    Args:
        episodes: List of episode dictionaries
        year: Year to filter by (e.g., 2025)

    Returns:
        Filtered list of episodes matching the year
    """
    year_str = str(year)
    filtered = [
        ep for ep in episodes
        if ep.get('release_date', '').startswith(year_str)
    ]
    return filtered


def extract_episode_metadata(episode: Dict) -> Dict:
    """
    Extract metadata: title, release_date, show_name, duration_minutes,
    spotify_url, description (truncated to 200 chars), image_url.

    Return cleaned dictionary with essential fields.

    Args:
        episode: Episode dictionary from Spotify API

    Returns:
        Dictionary with extracted metadata
    """
    # Extract duration in minutes
    duration_ms = episode.get('duration_ms', 0)
    duration_minutes = duration_ms // 60000

    # Extract description and truncate
    description = episode.get('description', 'No description available')
    if len(description) > 200:
        description = description[:197] + '...'

    # Extract show information
    show = episode.get('show', {})
    show_name = show.get('name', 'Unknown Show')

    # Extract image URL (prefer largest image)
    images = episode.get('images', [])
    image_url = images[0]['url'] if images else None

    # Extract Spotify URL
    spotify_url = episode.get('external_urls', {}).get('spotify', 'N/A')

    return {
        'title': episode.get('name', 'Untitled Episode'),
        'release_date': episode.get('release_date', 'N/A'),
        'show_name': show_name,
        'duration_minutes': duration_minutes,
        'spotify_url': spotify_url,
        'description': description,
        'image_url': image_url
    }
