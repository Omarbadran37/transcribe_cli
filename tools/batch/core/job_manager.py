"""
Batch job management: JSONL creation, job submission, and metadata storage.

Handles the Gemini Batch API lifecycle:
1. Create JSONL request file
2. Submit batch job
3. Track job metadata
4. Check job status
"""

import json
import tempfile
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Optional

from .uploader import UploadedEpisode

# Module-level cache for lazy-loaded genai module
_genai_module = None

# Metadata storage directory
BATCH_METADATA_DIR = Path.home() / ".cache" / "transcribe_mcp" / "batch_metadata"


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


def create_transcription_prompt(
    include_timestamps: bool = True,
    speaker_diarization: bool = True
) -> str:
    """
    Create the transcription prompt for Gemini.

    Args:
        include_timestamps: Include timestamps in output
        speaker_diarization: Identify different speakers

    Returns:
        Prompt string
    """
    if include_timestamps and speaker_diarization:
        return """Please transcribe this audio file completely and accurately.

Instructions:
- Transcribe all spoken words verbatim
- Include speaker labels if multiple speakers are detected (e.g., Speaker 1, Speaker 2)
- Include timestamps at natural paragraph breaks (format: [MM:SS])
- Preserve the natural flow and structure of the conversation
- Note any significant non-speech audio (e.g., [music], [applause], [laughter])
- If any words are unclear, indicate with [inaudible]

Provide the complete transcript below:"""
    elif include_timestamps:
        return """Please transcribe this audio file completely and accurately with timestamps.

Include timestamps at natural paragraph breaks (format: [MM:SS]).
Transcribe all spoken words verbatim and preserve the natural flow of the conversation.

Provide the complete transcript below:"""
    elif speaker_diarization:
        return """Please transcribe this audio file completely and accurately with speaker identification.

Include speaker labels if multiple speakers are detected (e.g., Speaker 1, Speaker 2).
Transcribe all spoken words verbatim and preserve the natural flow of the conversation.

Provide the complete transcript below:"""
    else:
        return """Please transcribe this audio file completely and accurately.

Transcribe all spoken words verbatim and preserve the natural flow of the conversation.

Provide the complete transcript below:"""


def create_batch_jsonl(
    uploaded_episodes: List[UploadedEpisode],
    include_timestamps: bool = True,
    speaker_diarization: bool = True
) -> Path:
    """
    Create JSONL file for batch API submission.

    Args:
        uploaded_episodes: List of uploaded episode objects with file URIs
        include_timestamps: Include timestamps in transcripts
        speaker_diarization: Enable speaker diarization

    Returns:
        Path to created JSONL file
    """
    prompt = create_transcription_prompt(include_timestamps, speaker_diarization)

    # Create temporary file
    fd, jsonl_path = tempfile.mkstemp(suffix='.jsonl')

    with open(jsonl_path, 'w') as f:
        for i, episode in enumerate(uploaded_episodes):
            # Create request in Gemini Batch API format
            # NOTE: Part order matters - file_data FIRST, then text prompt
            request = {
                "key": f"transcription-{i+1}",
                "request": {
                    "contents": [
                        {
                            "parts": [
                                {
                                    "file_data": {
                                        "file_uri": episode.file_uri,
                                        "mime_type": "audio/mp3"  # Default to audio/mp3 for podcasts
                                    }
                                },
                                {"text": prompt}
                            ]
                        }
                    ],
                    "generation_config": {
                        "temperature": 1
                    }
                }
            }
            f.write(json.dumps(request) + '\n')

    return Path(jsonl_path)


def create_batch_job(
    uploaded_episodes: List[UploadedEpisode],
    api_key: str,
    include_timestamps: bool = True,
    speaker_diarization: bool = True,
    model: str = "gemini-2.5-flash"  # Batch API supported model with better audio handling
) -> str:
    """
    Create and submit a batch job to Gemini Batch API.

    Args:
        uploaded_episodes: List of uploaded episode objects
        api_key: Google AI API key
        include_timestamps: Include timestamps in transcripts
        speaker_diarization: Enable speaker diarization
        model: Gemini model to use (must support batch API)

    Returns:
        Batch job name (e.g., 'batches/abc123...')
    """
    genai = _ensure_genai_imported()
    client = genai.Client(api_key=api_key)

    # Create JSONL file
    jsonl_path = create_batch_jsonl(
        uploaded_episodes,
        include_timestamps,
        speaker_diarization
    )

    jsonl_file_name = None
    try:
        # Upload JSONL file to Gemini File API
        with open(jsonl_path, 'rb') as f:
            jsonl_file = client.files.upload(file=f, config={'mime_type': 'application/jsonlines'})
            jsonl_file_name = jsonl_file.name  # Use 'name' not 'uri' for batch API

        # Submit batch job with File API name
        batch_job = client.batches.create(
            model=model,
            src=jsonl_file_name
        )

        return batch_job.name

    finally:
        # Clean up local JSONL file
        jsonl_path.unlink(missing_ok=True)


def get_batch_status(
    job_name: str,
    api_key: str
) -> Dict[str, Any]:
    """
    Get the status of a batch job.

    Args:
        job_name: Batch job name
        api_key: Google AI API key

    Returns:
        Dict with status information
    """
    genai = _ensure_genai_imported()
    client = genai.Client(api_key=api_key)

    batch_job = client.batches.get(name=job_name)

    # Calculate progress from completion_stats (may be None while job is running)
    total = 0
    succeeded = 0
    failed = 0

    if batch_job.completion_stats:
        total = getattr(batch_job.completion_stats, 'total_count', 0)
        succeeded = getattr(batch_job.completion_stats, 'successful_count', 0)
        failed = getattr(batch_job.completion_stats, 'failed_count', 0)

    completed = succeeded + failed
    progress_percent = round((completed / total * 100) if total > 0 else 0, 1)

    return {
        'job_name': job_name,
        'status': batch_job.state.name if batch_job.state else 'UNKNOWN',
        'total': total,
        'succeeded': succeeded,
        'failed': failed,
        'completed': completed,
        'progress_percent': progress_percent,
        'create_time': str(batch_job.create_time) if batch_job.create_time else None,
        'update_time': str(batch_job.update_time) if batch_job.update_time else None
    }


def save_job_metadata(
    job_name: str,
    show_name: str,
    uploaded_episodes: List[UploadedEpisode],
    custom_job_name: Optional[str] = None
) -> Path:
    """
    Save batch job metadata for later retrieval.

    Args:
        job_name: Actual batch job name from API
        show_name: Podcast show name
        uploaded_episodes: List of uploaded episodes
        custom_job_name: Optional custom job name for reference

    Returns:
        Path to metadata file
    """
    BATCH_METADATA_DIR.mkdir(parents=True, exist_ok=True)

    # Create safe filename from job name
    safe_name = job_name.replace('/', '_')
    metadata_path = BATCH_METADATA_DIR / f"job_{safe_name}.json"

    metadata = {
        'job_name': job_name,
        'custom_name': custom_job_name,
        'show_name': show_name,
        'submitted_at': datetime.now().isoformat(),
        'total_episodes': len(uploaded_episodes),
        'episodes': [
            {
                'title': ep.title,
                'audio_url': ep.audio_url,
                'pub_date': ep.pub_date,
                'file_uri': ep.file_uri
            }
            for ep in uploaded_episodes
        ]
    }

    with open(metadata_path, 'w') as f:
        json.dump(metadata, f, indent=2)

    return metadata_path


def load_job_metadata(job_name: str) -> Optional[Dict[str, Any]]:
    """
    Load batch job metadata.

    Args:
        job_name: Batch job name

    Returns:
        Metadata dict or None if not found
    """
    safe_name = job_name.replace('/', '_')
    metadata_path = BATCH_METADATA_DIR / f"job_{safe_name}.json"

    if metadata_path.exists():
        with open(metadata_path, 'r') as f:
            return json.load(f)

    return None
