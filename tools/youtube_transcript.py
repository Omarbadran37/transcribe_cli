
"""
Tool 1: Get YouTube Transcript

Extracts transcripts from YouTube videos with caching support.
"""

from __future__ import annotations

import json
from utils.cli_context import Context


from models.input_models import YouTubeTranscriptInput
from models.response_format import ResponseFormat
from utils.youtube import extract_video_id, format_youtube_transcript_json, format_youtube_transcript_markdown
from utils.cache import get_cache_key, get_cached_transcript, save_to_cache, update_cached_formatted
from utils.errors import handle_error
from utils.formatting import format_transcript_professional, format_transcript_standard, FORMAT_VERSION
from utils.gemini import get_gemini_api_key

# Lazy imports for heavy dependencies
_youtube_transcript_api = None
_youtube_ytdlp = None

def _get_youtube_transcript_api():
    global _youtube_transcript_api
    if _youtube_transcript_api is None:
        from youtube_transcript_api import YouTubeTranscriptApi
        _youtube_transcript_api = YouTubeTranscriptApi
    return _youtube_transcript_api

def _get_youtube_ytdlp():
    global _youtube_ytdlp
    if _youtube_ytdlp is None:
        from utils.youtube_ytdlp import extract_transcript_ytdlp
        _youtube_ytdlp = extract_transcript_ytdlp
    return _youtube_ytdlp


async def transcribe_get_youtube_transcript(params: YouTubeTranscriptInput, ctx: Context) -> str:
    """
    Extract transcript from YouTube videos with captions enabled.

    Parameters: video_url_or_id, include_timestamps, response_format ('markdown'|'json'),
    detail_level ('concise'|'detailed'), use_cache.

    Returns: Transcript with timestamps (concise mode: transcript only, detailed mode: with metadata).

    Examples: "Get transcript for youtube.com/watch?v=dQw4w9WgXcQ"
    Note: Requires captions to be enabled on video. Caches automatically.
    """
    try:
        # Extract video ID from URL or validate ID
        video_id = extract_video_id(params.video_url_or_id)

        # Check cache if requested
        cache_key = get_cache_key(video_id, "youtube")

        if params.use_cache:
            cached = await get_cached_transcript(cache_key)
            if cached:
                cached_transcript = None

                # Try to use cached formatted version first (no API call needed!)
                if params.auto_format:
                    formatted = cached.get("formatted_transcript")
                    version = cached.get("format_version")

                    if formatted and version == FORMAT_VERSION:
                        # ✅ Use cached formatted transcript (NO API CALL!)
                        await ctx.report_progress(0.9, "Using cached formatted transcript...")
                        cached_transcript = formatted
                    else:
                        # Need to format (version mismatch or missing)
                        await ctx.report_progress(0.9, "Auto-formatting cached transcript...")
                        raw = cached.get("raw_transcript") or cached.get("transcript", "")
                        api_key = await get_gemini_api_key(ctx)
                        cached_transcript = format_transcript_standard(
                            raw,
                            title=f"YouTube Video {video_id}",
                            api_key=api_key
                        )
                        # Update cache with formatted version
                        await update_cached_formatted(cache_key, cached_transcript, FORMAT_VERSION)
                else:
                    # User wants raw transcript
                    cached_transcript = cached.get("raw_transcript") or cached.get("transcript", "")

                # Format response based on requested format
                if params.response_format == ResponseFormat.JSON:
                    cached_response = {
                        "video_id": video_id,
                        "transcript": cached_transcript,
                        "cache_key": cache_key,
                        "cached_at": cached.get("cached_at", ""),
                        "auto_formatted": params.auto_format
                    }
                    return json.dumps(cached_response, indent=2)
                else:
                    # If auto-formatted, return clean transcript
                    if params.auto_format:
                        return cached_transcript
                    else:
                        # Return with metadata header
                        return f"# YouTube Transcript (Cached)\n\n**Video ID**: {video_id}\n**Cache Key**: {cache_key}\n**Cached At**: {cached.get('cached_at', 'Unknown')}\n\n## Transcript\n\n{cached_transcript}"

        # Fetch transcript from YouTube
        # Primary: yt-dlp (works better on cloud where youtube-transcript-api is blocked)
        # Fallback: youtube-transcript-api (faster when not blocked)

        transcript_list = None
        extraction_method = None

        # Try yt-dlp first (better for cloud environments)
        try:
            await ctx.report_progress(0.3, "Fetching transcript via yt-dlp...")
            extract_transcript_ytdlp = _get_youtube_ytdlp()
            transcript_list = extract_transcript_ytdlp(video_id)
            extraction_method = "yt-dlp"
        except Exception as ytdlp_error:
            # Fallback to youtube-transcript-api
            await ctx.report_progress(0.4, f"yt-dlp failed ({type(ytdlp_error).__name__}), trying youtube-transcript-api...")
            try:
                YouTubeTranscriptApi = _get_youtube_transcript_api()
                api = YouTubeTranscriptApi()
                transcript_raw = api.fetch(video_id)
                # Convert FetchedTranscript objects to dicts
                transcript_list = [
                    {
                        'text': entry.text,
                        'start': entry.start,
                        'duration': entry.duration
                    }
                    for entry in transcript_raw
                ]
                extraction_method = "youtube-transcript-api"
            except Exception as api_error:
                # Both methods failed
                raise Exception(
                    f"Both extraction methods failed for video {video_id}.\n"
                    f"yt-dlp error: {ytdlp_error}\n"
                    f"youtube-transcript-api error: {api_error}"
                )

        await ctx.report_progress(0.5, f"Transcript fetched via {extraction_method}...")

        await ctx.report_progress(0.7, "Formatting transcript...")

        # Create raw transcript in markdown format with timestamps (for caching)
        raw_transcript = format_youtube_transcript_markdown(
            transcript_list,
            video_id,
            include_timestamps=True
        )

        # Create response transcript based on format
        if params.response_format == ResponseFormat.JSON:
            response_formatted = format_youtube_transcript_json(transcript_list, video_id)
        else:
            response_formatted = format_youtube_transcript_markdown(
                transcript_list,
                video_id,
                params.include_timestamps
            )

        # Auto-format if requested
        auto_formatted_transcript = None
        if params.auto_format:
            await ctx.report_progress(0.95, "Auto-formatting transcript...")
            api_key = await get_gemini_api_key(ctx)

            # Apply standardized formatting to raw transcript
            auto_formatted_transcript = format_transcript_standard(
                raw_transcript,
                title=f"YouTube Video {video_id}",
                api_key=api_key
            )

        # Save to cache with both raw and formatted versions (when available)
        await save_to_cache(
            cache_key,
            raw_transcript,
            {
                "source_type": "youtube",
                "source": video_id,
                "title": f"YouTube Video {video_id}",
                "format": params.response_format.value
            },
            formatted_transcript=auto_formatted_transcript,
            format_version=FORMAT_VERSION if auto_formatted_transcript else None
        )

        await ctx.report_progress(1.0, "Complete")

        # Determine which transcript to return
        response_transcript = auto_formatted_transcript if auto_formatted_transcript else response_formatted

        # Add cache key to JSON response
        if params.response_format == ResponseFormat.JSON:
            if params.auto_format:
                # Return formatted markdown in JSON
                return json.dumps({
                    "video_id": video_id,
                    "auto_formatted": True,
                    "transcript": response_transcript,
                    "cache_key": cache_key,
                    "format_applied": "standard"
                }, indent=2)
            else:
                data = json.loads(response_transcript)
                data['cache_key'] = cache_key
                return json.dumps(data, indent=2)
        else:
            # If auto-formatted, return clean transcript without metadata wrapper
            if params.auto_format:
                return response_transcript
            else:
                return f"{response_transcript}\n\n---\n**Cache Key**: `{cache_key}`"

    except Exception as e:
        return handle_error(e, "YouTube transcript extraction")
