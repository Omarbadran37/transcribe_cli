"""
Audio download and Gemini File API upload utilities for batch processing.

Mirrors the pattern from utils/gemini.py but adapted for batch workflows.
"""

import os
import time
import asyncio
from pathlib import Path
from typing import Optional, List, Dict, Any, Tuple
from dataclasses import dataclass
import httpx

from config.constants import CACHE_DIR

# Module-level cache for lazy-loaded genai module
_genai_module = None


def _ensure_genai_imported():
    """Lazy-load genai module on first use."""
    global _genai_module
    if _genai_module is None:
        try:
            from google import genai
            _genai_module = genai
        except ImportError:
            raise ImportError("google-genai package is required. Install with: pip install google-genai")
    return _genai_module


@dataclass
class UploadedEpisode:
    """Represents an episode that has been uploaded to Gemini File API."""
    title: str
    audio_url: str
    pub_date: str
    file_uri: str  # Gemini File API URI
    local_path: Optional[Path] = None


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
    # Ensure output directory exists
    output_dir.mkdir(parents=True, exist_ok=True)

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


def upload_to_gemini_file_api(
    audio_path: Path,
    api_key: str
) -> str:
    """
    Upload audio file to Gemini File API.

    Args:
        audio_path: Path to local audio file
        api_key: Google AI API key

    Returns:
        Gemini File API URI for the uploaded file
    """
    genai = _ensure_genai_imported()
    client = genai.Client(api_key=api_key)

    # Upload file
    uploaded_file = client.files.upload(file=str(audio_path))

    # Wait for file processing (max 5 minutes)
    poll_count = 0
    max_polls = 150  # 5 minutes (150 * 2 seconds)

    while uploaded_file.state.name == "PROCESSING":
        if poll_count >= max_polls:
            raise TimeoutError(f"File processing timeout after 5 minutes for {audio_path.name}")
        time.sleep(2)
        uploaded_file = client.files.get(name=uploaded_file.name)
        poll_count += 1

    if uploaded_file.state.name == "FAILED":
        raise Exception(f"File processing failed for {audio_path.name}")

    return uploaded_file.uri


async def download_and_upload_audio(
    episodes: List[Dict[str, str]],
    api_key: str,
    progress_callback: Optional[callable] = None
) -> Tuple[List[UploadedEpisode], List[Dict[str, Any]]]:
    """
    Download and upload multiple audio files to Gemini File API.

    Args:
        episodes: List of episode dicts with 'title', 'audio_url', 'pub_date'
        api_key: Google AI API key
        progress_callback: Optional async callback for progress updates

    Returns:
        Tuple of (successful uploads, failed uploads)
    """
    uploaded = []
    failed = []

    for i, episode in enumerate(episodes):
        title = episode.get('title', 'Unknown')
        audio_url = episode.get('audio_url', '')
        pub_date = episode.get('pub_date', '')

        try:
            if progress_callback:
                await progress_callback(
                    (i + 0.5) / len(episodes),
                    f"Downloading {title}..."
                )

            # Download audio
            audio_path = await download_audio_file(
                audio_url,
                CACHE_DIR,
                title
            )

            if progress_callback:
                await progress_callback(
                    (i + 0.8) / len(episodes),
                    f"Uploading {title} to Gemini..."
                )

            # Upload to Gemini File API
            file_uri = upload_to_gemini_file_api(audio_path, api_key)

            uploaded.append(UploadedEpisode(
                title=title,
                audio_url=audio_url,
                pub_date=pub_date,
                file_uri=file_uri,
                local_path=audio_path
            ))

        except Exception as e:
            failed.append({
                'title': title,
                'audio_url': audio_url,
                'error': str(e),
                'phase': 'download_upload'
            })

    return uploaded, failed


def cleanup_uploaded_files(
    uploaded_episodes: List[UploadedEpisode],
    api_key: str
) -> None:
    """
    Clean up local files and Gemini File API files after batch job submission.

    Args:
        uploaded_episodes: List of uploaded episode objects
        api_key: Google AI API key
    """
    genai = _ensure_genai_imported()
    client = genai.Client(api_key=api_key)

    for episode in uploaded_episodes:
        # Delete local file
        if episode.local_path and episode.local_path.exists():
            try:
                episode.local_path.unlink()
            except Exception as e:
                print(f"Warning: Failed to delete local file {episode.local_path}: {e}")

        # Note: We don't delete Gemini files here because they're needed for the batch job
        # The batch API will handle file cleanup after processing
