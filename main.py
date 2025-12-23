#!/usr/bin/env python3
import argparse
import asyncio
import sys
import json
from typing import Optional

# Import context
from utils.cli_context import Context

# Import tools
import tools.youtube_transcript
import tools.podcast_rss
import tools.podcast_parse
import tools.podcast_transcribe
import tools.format_transcript
import tools.spotify_search
import tools.batch.submit
import tools.batch.status
import tools.batch.results

# Import models
from models.input_models import (
    YouTubeTranscriptInput, FindPodcastInput, ParseRSSInput, 
    TranscribePodcastInput, FormatTranscriptInput, SpotifySearchInput,
    BatchSubmitInput, BatchStatusInput, BatchResultsInput
)
from models.response_format import ResponseFormat

def get_response_format(args):
    return ResponseFormat.JSON if getattr(args, "json", False) else ResponseFormat.MARKDOWN

async def main():
    parser = argparse.ArgumentParser(description="Transcribe CLI Tool")
    subparsers = parser.add_subparsers(dest="command", required=True, help="Available commands")
    
    # --- YouTube ---
    yt = subparsers.add_parser("youtube", help="Get YouTube Transcript")
    yt.add_argument("url", help="Video URL or ID")
    yt.add_argument("--no-timestamps", action="store_false", dest="timestamps", default=True, help="Disable timestamps")
    yt.add_argument("--json", action="store_true", help="Output JSON")
    yt.add_argument("--no-format", action="store_false", dest="auto_format", default=True, help="Disable auto-formatting")
    
    # --- RSS Find ---
    rss_find = subparsers.add_parser("rss-find", help="Find Podcast RSS Feed")
    rss_find.add_argument("name", help="Podcast Name")
    rss_find.add_argument("--json", action="store_true", help="Output JSON")
    
    # --- RSS Parse ---
    rss_parse = subparsers.add_parser("rss-parse", help="Parse RSS Feed")
    rss_parse.add_argument("url", help="RSS Feed URL")
    rss_parse.add_argument("--limit", type=int, default=10, help="Max episodes")
    rss_parse.add_argument("--json", action="store_true", help="Output JSON")

    # --- Transcribe ---
    transcribe = subparsers.add_parser("transcribe", help="Transcribe Audio URL")
    transcribe.add_argument("url", help="Audio URL")
    transcribe.add_argument("--title", help="Episode Title")
    transcribe.add_argument("--show", help="Show Name")
    transcribe.add_argument("--json", action="store_true", help="Output JSON")
    transcribe.add_argument("--no-format", action="store_false", dest="auto_format", default=True, help="Disable auto-formatting")

    # --- Format ---
    fmt = subparsers.add_parser("format", help="Format existing transcript file")
    fmt.add_argument("file", help="Path to raw transcript file")
    fmt.add_argument("--title", default="Transcript", help="Title")
    fmt.add_argument("--json", action="store_true", help="Output JSON")

    # --- Spotify ---
    spot = subparsers.add_parser("spotify", help="Search Spotify Guests")
    spot.add_argument("guest", help="Guest Name")
    spot.add_argument("--year", type=int, default=2025, help="Year filter")
    spot.add_argument("--limit", type=int, default=5, help="Max results")
    spot.add_argument("--json", action="store_true", help="Output JSON")
    
    # --- Batch Submit ---
    bs = subparsers.add_parser("batch-submit", help="Submit Batch Job")
    bs.add_argument("--rss", help="RSS URL")
    bs.add_argument("--show", required=True, help="Show Name")
    bs.add_argument("--limit", type=int, default=50, help="Max episodes")
    bs.add_argument("--job-name", help="Job Name")
    bs.add_argument("--json", action="store_true", help="Output JSON")

    # --- Batch Status ---
    bst = subparsers.add_parser("batch-status", help="Check Batch Status")
    bst.add_argument("job_name", help="Job Name")
    bst.add_argument("--json", action="store_true", help="Output JSON")
    
    # --- Batch Results ---
    br = subparsers.add_parser("batch-results", help="Get Batch Results")
    br.add_argument("job_name", help="Job Name")
    br.add_argument("--show", required=True, help="Show Name")
    br.add_argument("--json", action="store_true", help="Output JSON")

    args = parser.parse_args()
    ctx = Context()
    
    try:
        if args.command == "youtube":
            inp = YouTubeTranscriptInput(
                video_url_or_id=args.url,
                include_timestamps=args.timestamps,
                response_format=get_response_format(args),
                auto_format=args.auto_format
            )
            res = await tools.youtube_transcript.transcribe_get_youtube_transcript(inp, ctx)
            print(res)

        elif args.command == "rss-find":
            inp = FindPodcastInput(
                podcast_name=args.name,
                response_format=get_response_format(args)
            )
            res = await tools.podcast_rss.transcribe_find_podcast_rss(inp, ctx)
            print(res)

        elif args.command == "rss-parse":
            inp = ParseRSSInput(
                rss_url=args.url,
                max_episodes=args.limit,
                response_format=get_response_format(args)
            )
            res = await tools.podcast_parse.transcribe_parse_rss_feed(inp, ctx)
            print(res)

        elif args.command == "transcribe":
            inp = TranscribePodcastInput(
                audio_url=args.url,
                episode_title=args.title,
                show_name=args.show,
                include_timestamps=True,
                response_format=get_response_format(args),
                auto_format=args.auto_format
            )
            res = await tools.podcast_transcribe.transcribe_podcast_episode(inp, ctx)
            print(res)

        elif args.command == "format":
            with open(args.file, "r") as f:
                content = f.read()
            inp = FormatTranscriptInput(
                raw_transcript=content,
                title=args.title,
                response_format=get_response_format(args)
            )
            res = await tools.format_transcript.transcribe_format_transcript(inp, ctx)
            print(res)
            
        elif args.command == "spotify":
            inp = SpotifySearchInput(
                guest_name=args.guest,
                year=args.year,
                max_results=args.limit,
                response_format=get_response_format(args)
            )
            res = await tools.spotify_search.transcribe_search_spotify_guest(inp, ctx)
            print(res)

        elif args.command == "batch-submit":
            if not args.rss:
                print("Error: --rss is required for CLI batch submission", file=sys.stderr)
                sys.exit(1)
            inp = BatchSubmitInput(
                rss_url=args.rss,
                show_name=args.show,
                max_episodes=args.limit,
                job_name=args.job_name,
                response_format=get_response_format(args)
            )
            res = await tools.batch.submit.transcribe_submit_batch(inp, ctx)
            print(res)

        elif args.command == "batch-status":
            inp = BatchStatusInput(
                job_name=args.job_name,
                response_format=get_response_format(args)
            )
            res = await tools.batch.status.transcribe_batch_check_status(inp, ctx)
            print(res)
            
        elif args.command == "batch-results":
            inp = BatchResultsInput(
                job_name=args.job_name,
                show_name=args.show,
                response_format=get_response_format(args)
            )
            res = await tools.batch.results.transcribe_batch_get_results(inp, ctx)
            print(res)

    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())
