"""
Google Gemini API utilities for audio transcription.
"""

import os
import time
import asyncio
from pathlib import Path
from typing import Optional
import httpx
from utils.cli_context import Context

from config.constants import GEMINI_FILE_SIZE_THRESHOLD

# Module-level cache for lazy-loaded genai modules
_genai_module = None
_types_module = None


def _ensure_genai_imported():
    """
    Lazy-load genai modules on first use.

    Returns:
        Tuple of (genai, types) modules

    Raises:
        ImportError: If google-genai package is not installed
    """
    global _genai_module, _types_module
    if _genai_module is None:
        try:
            from google import genai
            from google.genai import types
            _genai_module = genai
            _types_module = types
        except ImportError:
            raise ImportError("google-genai package is required. Install with: pip install google-genai")
    return _genai_module, _types_module


async def get_gemini_api_key(ctx: Context) -> str:
    """
    Get Google Gemini API key from environment or elicit from user.

    First tries to get from GOOGLE_API_KEY environment variable.
    If not found, requests from user via MCP elicitation.

    Args:
        ctx: MCP Context for elicitation

    Returns:
        Google AI API key

    Raises:
        ValueError: If API key cannot be obtained
    """
    # Try environment variable first
    api_key = os.getenv("GOOGLE_API_KEY")

    if api_key:
        return api_key

    # Interactive elicitation not supported in current context
    raise ValueError(
        "Google API key is required. Please set the GOOGLE_API_KEY environment variable "
        "in your Cloud Run service configuration or local environment."
    )


async def download_audio_file(
    audio_url: str,
    output_dir: Path,
    episode_title: Optional[str] = None
) -> Path:
    """
    Download audio file from URL.

    Args:
        audio_url: URL to audio file
        output_dir: Directory to save file
        episode_title: Optional episode title for filename

    Returns:
        Path to downloaded file
    """
    # Create safe filename
    if episode_title:
        safe_title = "".join(c for c in episode_title if c.isalnum() or c in (' ', '-', '_')).strip()
        safe_title = safe_title[:100]  # Limit length
    else:
        safe_title = f"audio_{int(time.time())}"

    # Determine file extension from URL
    extension = '.mp3'  # Default
    if '.mp3' in audio_url.lower():
        extension = '.mp3'
    elif '.m4a' in audio_url.lower():
        extension = '.m4a'
    elif '.wav' in audio_url.lower():
        extension = '.wav'

    output_path = output_dir / f"{safe_title}{extension}"

    # Download file
    async with httpx.AsyncClient(
        follow_redirects=True,
        timeout=httpx.Timeout(
            connect=30.0,
            read=600.0,    # 10 minutes for large podcast files
            write=30.0,
            pool=30.0
        )
    ) as client:
        async with client.stream('GET', audio_url) as response:
            response.raise_for_status()

            with open(output_path, 'wb') as f:
                async for chunk in response.aiter_bytes(chunk_size=8192):
                    f.write(chunk)

    return output_path


async def transcribe_audio_gemini(
    audio_path: Path,
    api_key: str,
    include_timestamps: bool = True,
    speaker_diarization: bool = True
) -> str:
    """
    Transcribe audio using Google Gemini Flash 2.5.

    Args:
        audio_path: Path to audio file
        api_key: Google AI API key
        include_timestamps: Include timestamps in output
        speaker_diarization: Identify different speakers

    Returns:
        Transcription text
    """
    # Lazy-load genai modules on first use
    genai, types = _ensure_genai_imported()

    client = genai.Client(api_key=api_key)

    file_size = audio_path.stat().st_size

    # Determine MIME type
    mime_type = "audio/mpeg"
    if audio_path.suffix.lower() == '.m4a':
        mime_type = "audio/mp4"
    elif audio_path.suffix.lower() == '.wav':
        mime_type = "audio/wav"

    # Create prompt
    if include_timestamps and speaker_diarization:
        prompt = """Transcribe this audio accurately with speaker diarization.
Include timestamps in [HH:MM:SS] format (hours:minutes:seconds) showing actual time in the recording.
Format: [HH:MM:SS] Speaker A/B/C: <text>

Use Speaker A, Speaker B, etc. to identify different speakers.
If speaker names are mentioned in the audio, use their actual names instead of generic labels.
Ensure timestamps correspond to actual positions in the audio."""
    elif include_timestamps:
        prompt = """Transcribe this audio accurately with timestamps.
Include timestamps in [HH:MM:SS] format (hours:minutes:seconds) showing actual time in the recording.
Format: [HH:MM:SS] <text>"""
    elif speaker_diarization:
        prompt = """Please transcribe this audio file with speaker diarization.
Format output with Speaker A, Speaker B, etc. to identify different speakers.
If speaker names are mentioned in the audio, use their actual names instead of generic labels."""
    else:
        prompt = "Please transcribe this audio file accurately."

    # For large files (>20MB), use File API
    if file_size > GEMINI_FILE_SIZE_THRESHOLD:
        uploaded_file = client.files.upload(file=str(audio_path))

        # Wait for file processing with timeout
        poll_count = 0
        max_polls = 150  # 5 minutes max (150 * 2 seconds)
        while uploaded_file.state.name == "PROCESSING":
            if poll_count >= max_polls:
                raise TimeoutError("File processing timeout after 5 minutes")
            await asyncio.sleep(2)
            uploaded_file = client.files.get(name=uploaded_file.name)
            poll_count += 1

        if uploaded_file.state.name == "FAILED":
            raise Exception("File processing failed")

        # Generate transcription
        response = client.models.generate_content(
            model='gemini-flash-latest',
            contents=[prompt, uploaded_file]
        )

        # Clean up uploaded file
        client.files.delete(name=uploaded_file.name)
    else:
        # For smaller files, send inline
        audio_bytes = audio_path.read_bytes()

        response = client.models.generate_content(
            model="gemini-flash-latest",
            contents=[
                prompt,
                types.Part.from_bytes(
                    data=audio_bytes,
                    mime_type=mime_type
                )
            ]
        )

    return response.text
