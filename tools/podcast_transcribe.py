"""
Tool 4: Transcribe Podcast Episode

Downloads and transcribes podcast episodes using Google Gemini.
"""

import json
import time
from pathlib import Path
from datetime import datetime
from utils.cli_context import Context


from models.input_models import TranscribePodcastInput
from models.response_format import ResponseFormat
from utils.storage_config import check_transcript_exists, save_transcript_dual, load_transcript, get_fallback_date
from utils.gemini import get_gemini_api_key, download_audio_file, transcribe_audio_gemini
from utils.formatting import format_transcript_standard
from utils.errors import handle_error
from config.constants import CACHE_DIR


async def transcribe_podcast_episode(
    params: TranscribePodcastInput,
    ctx: Context = None
) -> str:
    audio_url = params.audio_url
    episode_title = params.episode_title
    show_name = params.show_name
    episode_date = params.episode_date
    include_timestamps = params.include_timestamps
    speaker_diarization = params.speaker_diarization
    save_to_disk = params.save_to_disk
    response_format = params.response_format
    detail_level = params.detail_level
    auto_format = params.auto_format

    """
    Download and transcribe podcast episodes with speaker diarization using Google Gemini.

    Args:
        audio_url: Direct URL to audio file (.mp3, .m4a, .wav)
        episode_title: Episode title for metadata (optional)
        show_name: Podcast/show name for filename (e.g., 'How I Built This'). Defaults to 'Podcast'
        episode_date: Episode publish date in YYYY-MM-DD format. Defaults to today's date if save_to_disk=True
        include_timestamps: Include timestamps in transcript
        speaker_diarization: Identify and label different speakers
        save_to_disk: Save transcript to transcripts/raw/ and transcripts/formatted/ directories
        response_format: Output format: 'markdown' or 'json'
        detail_level: Response verbosity: 'concise' (essential data only) or 'detailed' (includes all metadata)
        auto_format: Automatically format transcript into clean, professional document
    """
    audio_path: Path | None = None  # Initialize for cleanup in finally block

    try:
        # Prepare show name, title, and date
        show_name = show_name or "Podcast"
        episode_title = episode_title or "Unknown_Episode"
        episode_date = episode_date or get_fallback_date()

        if ctx:
            await ctx.report_progress(0.05, "Checking for existing transcript...")
        
        # Check if transcript already exists on disk
        exists, raw_path, formatted_path = check_transcript_exists(show_name, episode_title, episode_date)

        if exists:
            if ctx:
                await ctx.report_progress(0.9, "Loading existing transcript from disk...")

            if auto_format:
                transcript = load_transcript(show_name, episode_title, episode_date, load_raw=False)
            else:
                transcript = load_transcript(show_name, episode_title, episode_date, load_raw=True)

            if transcript is None:
                return handle_error(Exception("Failed to load existing transcript from disk"), "Podcast episode transcription")

            # Format response
            if response_format == ResponseFormat.JSON:
                return json.dumps({
                    "episode_title": episode_title,
                    "show_name": show_name,
                    "episode_date": episode_date,
                    "audio_url": audio_url,
                    "transcript": transcript,
                    "source": "existing_file",
                    "raw_path": str(raw_path) if raw_path else None,
                    "formatted_path": str(formatted_path) if formatted_path else None,
                    "auto_formatted": auto_format
                }, indent=2)
            else:
                # Return clean transcript (already formatted if auto_format=True)
                return transcript

        # Transcript doesn't exist - need to create it
        if ctx:
            await ctx.report_progress(0.1, "Getting API key...")
        
        # Get Gemini API key
        api_key = await get_gemini_api_key(ctx)

        if ctx:
            await ctx.report_progress(0.2, "Downloading audio file...")
        
        # Download audio file
        audio_path = await download_audio_file(
            audio_url,
            CACHE_DIR,
            episode_title
        )

        file_size_mb = audio_path.stat().st_size / (1024 * 1024)

        if ctx:
            await ctx.report_progress(0.4, f"Transcribing audio ({file_size_mb:.1f} MB)...")
        
        # Transcribe audio
        raw_transcript = await transcribe_audio_gemini(
            audio_path,
            api_key,
            include_timestamps,
            speaker_diarization
        )

        print(f"DEBUG: raw_transcript type: {type(raw_transcript)}")
        print(f"DEBUG: raw_transcript length: {len(raw_transcript) if raw_transcript else 0}")
        print(f"DEBUG: raw_transcript preview: {raw_transcript[:100] if raw_transcript else 'None'}")

        if not raw_transcript or not raw_transcript.strip():
            raise ValueError("Gemini returned an empty transcript. The audio might be too long, silent, or the model refused to process it.")

        if ctx:
            await ctx.report_progress(0.9, "Formatting transcript...")
        
        # Auto-format transcript
        formatted_transcript = format_transcript_standard(
            raw_transcript,
            title=episode_title,
            api_key=api_key
        )

        if ctx:
            await ctx.report_progress(0.95, "Saving transcript files...")
        
        # Save dual files to disk
        metadata = {
            "source_type": "podcast",
            "source": audio_url,
            "title": episode_title or "Unknown",
            "include_timestamps": include_timestamps,
            "speaker_diarization": speaker_diarization,
            "show_name": show_name,
            "episode_date": episode_date
        }

        raw_path, formatted_path = save_transcript_dual(
            raw_transcript,
            formatted_transcript,
            show_name,
            episode_title,
            episode_date,
            metadata
        )

        if ctx:
            await ctx.report_progress(1.0, "Complete")

        # Determine which transcript version to return
        response_transcript = formatted_transcript if auto_format else raw_transcript

        # Format response
        if response_format == ResponseFormat.JSON:
            return json.dumps({
                "episode_title": episode_title,
                "show_name": show_name,
                "episode_date": episode_date,
                "audio_url": audio_url,
                "transcript": response_transcript,
                "transcribed_at": datetime.now().isoformat(),
                "raw_path": str(raw_path),
                "formatted_path": str(formatted_path),
                "auto_formatted": auto_format,
                "metadata": metadata
            }, indent=2)
        else:
            # Return clean transcript (formatted or raw based on auto_format)
            return response_transcript

    except Exception as e:
        return handle_error(e, "Podcast episode transcription")

    finally:
        # Cleanup downloaded audio file (runs always, even after early returns)
        if audio_path and audio_path.exists():
            try:
                print(f"Cleaning up temporary audio file: {audio_path}")
                audio_path.unlink()
            except Exception as e:
                print(f"Warning: Failed to delete temporary audio file {audio_path}. Error: {e}")
