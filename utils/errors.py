"""
Error handling utilities for MCP tools.
"""

import httpx


def handle_error(e: Exception, context: str) -> str:
    """
    Format error message with actionable guidance.

    Args:
        e: Exception that occurred
        context: Context where error occurred

    Returns:
        Formatted error message
    """
    error_type = type(e).__name__

    if isinstance(e, httpx.HTTPStatusError):
        status_code = e.response.status_code

        # Spotify-specific errors
        if status_code == 401 and "spotify" in context.lower():
            return (
                "Error: Spotify authentication failed. Please check your credentials:\n"
                "1. Verify SPOTIFY_CLIENT_ID is correct\n"
                "2. Verify SPOTIFY_CLIENT_SECRET is correct\n"
                "3. Get new credentials at https://developer.spotify.com/dashboard"
            )
        elif status_code == 403 and "spotify" in context.lower():
            return (
                "Error: Spotify API access forbidden. This may mean:\n"
                "1. Your app is in development mode (this is fine for testing)\n"
                "2. Your credentials have been revoked\n"
                "3. Check https://developer.spotify.com/dashboard for app status"
            )
        elif status_code == 429 and "spotify" in context.lower():
            return (
                "Error: Spotify rate limit exceeded.\n"
                "Free tier allows 180 requests per minute. Please wait 60 seconds."
            )
        # Generic HTTP errors
        elif status_code == 404:
            return f"Error: Resource not found. Please check the URL or ID is correct."
        elif status_code == 403:
            return f"Error: Permission denied. You don't have access to this resource."
        elif status_code == 401:
            return f"Error: Authentication failed. Please check your API key is valid."
        elif status_code == 429:
            return f"Error: Rate limit exceeded. Please wait 60 seconds and try again."
        else:
            return f"Error: API request failed with status {status_code}"

    elif isinstance(e, httpx.TimeoutException):
        return f"Error: Request timed out. Please check your internet connection and try again."

    elif isinstance(e, httpx.ConnectError):
        return f"Error: Cannot connect to server. Please check your internet connection."

    elif "TranscriptsDisabled" in error_type:
        return f"Error: This video has captions disabled. Please try a different video with captions enabled."

    elif "VideoUnavailable" in error_type:
        return f"Error: Video not found. Please check the video ID/URL is correct and the video exists."

    elif "NoTranscriptFound" in error_type:
        return f"Error: No transcript available for this video in any language."

    else:
        return f"Error in {context}: {error_type} - {str(e)}"
