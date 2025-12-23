"""
YouTube transcript extraction using yt-dlp.

Primary method for Cloud Run deployment where youtube-transcript-api is blocked.
yt-dlp uses browser impersonation which helps bypass YouTube's IP blocking.
"""

import json
import re
import tempfile
from pathlib import Path
from typing import Optional

import yt_dlp


def extract_transcript_ytdlp(video_id: str, language: str = 'en') -> list[dict]:
    """
    Extract transcript from YouTube video using yt-dlp.

    Args:
        video_id: YouTube video ID (e.g., 'dQw4w9WgXcQ')
        language: Language code for subtitles (default: 'en')

    Returns:
        List of dicts with keys: 'text', 'start', 'duration'
        Same format as youtube-transcript-api for compatibility.

    Raises:
        ValueError: If no subtitles found for the video
        Exception: If yt-dlp fails to extract info
    """
    url = f"https://www.youtube.com/watch?v={video_id}"

    # Create temp directory for subtitle files
    with tempfile.TemporaryDirectory() as temp_dir:
        ydl_opts = {
            'writeautomaticsub': True,      # Download auto-generated subtitles
            'writesubtitles': True,         # Download manual subtitles
            'subtitlesformat': 'json3',     # JSON format with timestamps
            'subtitleslangs': [language],   # Language filter
            'skip_download': True,          # Don't download video
            'quiet': True,                  # Suppress output
            'no_warnings': True,            # Suppress warnings
            'outtmpl': f'{temp_dir}/%(id)s.%(ext)s',
            'extract_flat': False,
        }

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            # Extract video info (includes subtitle URLs)
            info = ydl.extract_info(url, download=False)

            if not info:
                raise ValueError(f"Could not extract info for video: {video_id}")

            # Get subtitles - prefer manual over auto-generated
            subtitles = info.get('subtitles', {})
            auto_captions = info.get('automatic_captions', {})

            # Try to find subtitles in requested language
            sub_info = None

            # First try manual subtitles
            if language in subtitles:
                sub_info = subtitles[language]
            # Then try auto-generated
            elif language in auto_captions:
                sub_info = auto_captions[language]
            # Try language variants (e.g., 'en-US', 'en-GB')
            else:
                for lang_key in list(subtitles.keys()) + list(auto_captions.keys()):
                    if lang_key.startswith(language):
                        sub_info = subtitles.get(lang_key) or auto_captions.get(lang_key)
                        break

            if not sub_info:
                available = list(subtitles.keys()) + list(auto_captions.keys())
                raise ValueError(
                    f"No {language} subtitles found for video {video_id}. "
                    f"Available: {available or 'none'}"
                )

            # Find JSON3 format URL (best for parsing)
            json3_url = None
            vtt_url = None

            for fmt in sub_info:
                if fmt.get('ext') == 'json3':
                    json3_url = fmt.get('url')
                    break
                elif fmt.get('ext') == 'vtt':
                    vtt_url = fmt.get('url')

            # Download and parse subtitles
            if json3_url:
                return _download_and_parse_json3(ydl, json3_url)
            elif vtt_url:
                return _download_and_parse_vtt(ydl, vtt_url)
            else:
                # Fallback: download whatever format is available
                return _extract_via_download(ydl, video_id, temp_dir, language)


def _download_and_parse_json3(ydl: yt_dlp.YoutubeDL, url: str) -> list[dict]:
    """Download and parse JSON3 format subtitles."""
    import urllib.request

    # yt-dlp's urlopen handles cookies/headers properly
    response = ydl.urlopen(url)
    data = json.loads(response.read().decode('utf-8'))

    transcript = []
    events = data.get('events', [])

    for event in events:
        # Skip events without segments (usually style info)
        if 'segs' not in event:
            continue

        start_ms = event.get('tStartMs', 0)
        duration_ms = event.get('dDurationMs', 0)

        # Combine all segments in this event
        text_parts = []
        for seg in event.get('segs', []):
            text = seg.get('utf8', '')
            if text and text != '\n':
                text_parts.append(text)

        text = ''.join(text_parts).strip()
        if text:
            transcript.append({
                'text': text,
                'start': start_ms / 1000.0,
                'duration': duration_ms / 1000.0
            })

    return transcript


def _download_and_parse_vtt(ydl: yt_dlp.YoutubeDL, url: str) -> list[dict]:
    """Download and parse VTT format subtitles."""
    response = ydl.urlopen(url)
    vtt_content = response.read().decode('utf-8')

    return _parse_vtt(vtt_content)


def _parse_vtt(vtt_content: str) -> list[dict]:
    """Parse VTT subtitle content into transcript format."""
    transcript = []

    # VTT timestamp pattern: 00:00:00.000 --> 00:00:00.000
    timestamp_pattern = re.compile(
        r'(\d{2}):(\d{2}):(\d{2})\.(\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2})\.(\d{3})'
    )

    lines = vtt_content.split('\n')
    i = 0

    while i < len(lines):
        line = lines[i].strip()

        # Look for timestamp line
        match = timestamp_pattern.match(line)
        if match:
            # Parse start time
            start_h, start_m, start_s, start_ms = map(int, match.groups()[:4])
            start = start_h * 3600 + start_m * 60 + start_s + start_ms / 1000.0

            # Parse end time
            end_h, end_m, end_s, end_ms = map(int, match.groups()[4:])
            end = end_h * 3600 + end_m * 60 + end_s + end_ms / 1000.0

            duration = end - start

            # Collect text lines until empty line
            i += 1
            text_lines = []
            while i < len(lines) and lines[i].strip():
                # Remove VTT tags like <c> </c>
                text = re.sub(r'<[^>]+>', '', lines[i])
                text_lines.append(text.strip())
                i += 1

            text = ' '.join(text_lines).strip()
            if text:
                transcript.append({
                    'text': text,
                    'start': start,
                    'duration': duration
                })
        else:
            i += 1

    return transcript


def _extract_via_download(
    ydl: yt_dlp.YoutubeDL,
    video_id: str,
    temp_dir: str,
    language: str
) -> list[dict]:
    """Fallback: Download subtitles to temp file and parse."""
    url = f"https://www.youtube.com/watch?v={video_id}"

    # Update options to actually download subtitles
    ydl.params['skip_download'] = True
    ydl.params['writesubtitles'] = True
    ydl.params['writeautomaticsub'] = True

    # Download subtitles
    ydl.download([url])

    # Find the downloaded subtitle file
    temp_path = Path(temp_dir)
    sub_files = list(temp_path.glob(f'{video_id}*.vtt')) + \
                list(temp_path.glob(f'{video_id}*.json3')) + \
                list(temp_path.glob(f'{video_id}*.srt'))

    if not sub_files:
        raise ValueError(f"No subtitle files downloaded for {video_id}")

    sub_file = sub_files[0]

    if sub_file.suffix == '.json3':
        with open(sub_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return _parse_json3_data(data)
    elif sub_file.suffix == '.vtt':
        with open(sub_file, 'r', encoding='utf-8') as f:
            return _parse_vtt(f.read())
    else:
        # SRT format
        with open(sub_file, 'r', encoding='utf-8') as f:
            return _parse_srt(f.read())


def _parse_json3_data(data: dict) -> list[dict]:
    """Parse JSON3 data structure."""
    transcript = []
    events = data.get('events', [])

    for event in events:
        if 'segs' not in event:
            continue

        start_ms = event.get('tStartMs', 0)
        duration_ms = event.get('dDurationMs', 0)

        text_parts = []
        for seg in event.get('segs', []):
            text = seg.get('utf8', '')
            if text and text != '\n':
                text_parts.append(text)

        text = ''.join(text_parts).strip()
        if text:
            transcript.append({
                'text': text,
                'start': start_ms / 1000.0,
                'duration': duration_ms / 1000.0
            })

    return transcript


def _parse_srt(srt_content: str) -> list[dict]:
    """Parse SRT subtitle content into transcript format."""
    transcript = []

    # SRT timestamp pattern: 00:00:00,000 --> 00:00:00,000
    timestamp_pattern = re.compile(
        r'(\d{2}):(\d{2}):(\d{2}),(\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2}),(\d{3})'
    )

    blocks = srt_content.strip().split('\n\n')

    for block in blocks:
        lines = block.strip().split('\n')
        if len(lines) < 2:
            continue

        # Find timestamp line
        for i, line in enumerate(lines):
            match = timestamp_pattern.match(line)
            if match:
                # Parse start time
                start_h, start_m, start_s, start_ms = map(int, match.groups()[:4])
                start = start_h * 3600 + start_m * 60 + start_s + start_ms / 1000.0

                # Parse end time
                end_h, end_m, end_s, end_ms = map(int, match.groups()[4:])
                end = end_h * 3600 + end_m * 60 + end_s + end_ms / 1000.0

                duration = end - start

                # Text is everything after timestamp
                text = ' '.join(lines[i + 1:]).strip()
                if text:
                    transcript.append({
                        'text': text,
                        'start': start,
                        'duration': duration
                    })
                break

    return transcript
