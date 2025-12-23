"""
Batch result parsing: Download and parse JSONL results from completed batch jobs.

Handles:
1. Downloading result JSONL from batch API
2. Parsing individual results
3. Extracting transcripts from responses
"""

import json
import tempfile
from pathlib import Path
from typing import List, Dict, Any, Optional

from .job_manager import load_job_metadata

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


def extract_transcript_from_result(result: Dict[str, Any]) -> Optional[str]:
    """
    Extract transcript text from a batch result response.

    The batch API returns results in this structure:
    {
        "key": "episode_title",
        "response": {
            "candidates": [
                {
                    "content": {
                        "parts": [
                            {"text": "transcript text here"}
                        ]
                    }
                }
            ]
        }
    }

    Args:
        result: Single result dict from batch JSONL

    Returns:
        Transcript text or None if not found
    """
    try:
        response = result.get('response', {})
        candidates = response.get('candidates', [])

        if not candidates:
            return None

        content = candidates[0].get('content', {})
        parts = content.get('parts', [])

        if not parts:
            return None

        # Concatenate all text parts
        transcript_parts = []
        for part in parts:
            if 'text' in part:
                transcript_parts.append(part['text'])

        return '\n'.join(transcript_parts) if transcript_parts else None

    except (KeyError, IndexError, TypeError):
        return None


def download_batch_results(
    job_name: str,
    api_key: str
) -> Path:
    """
    Download result JSONL from a completed batch job.

    Args:
        job_name: Batch job name
        api_key: Google AI API key

    Returns:
        Path to downloaded JSONL file
    """
    genai = _ensure_genai_imported()
    client = genai.Client(api_key=api_key)

    # Get batch job to get result file
    batch_job = client.batches.get(name=job_name)

    if not batch_job.state or batch_job.state.name != 'JOB_STATE_SUCCEEDED':
        raise ValueError(f"Batch job not completed. Current state: {batch_job.state.name if batch_job.state else 'UNKNOWN'}")

    # Create temporary file for results
    fd, result_path = tempfile.mkstemp(suffix='.jsonl')

    # Download results
    # The batch API stores results and we need to iterate through them
    results = []
    for result in client.batches.list_results(name=job_name):
        results.append(result)

    # Write to file
    with open(result_path, 'w') as f:
        for result in results:
            # Convert result object to dict
            result_dict = {
                'key': result.key,
                'response': {
                    'candidates': [
                        {
                            'content': {
                                'parts': [
                                    {'text': part.text}
                                    for part in (result.response.candidates[0].content.parts if result.response and result.response.candidates and result.response.candidates[0].content else [])
                                ]
                            }
                        }
                    ] if result.response and result.response.candidates else []
                }
            }
            f.write(json.dumps(result_dict) + '\n')

    return Path(result_path)


def parse_batch_results(
    job_name: str,
    api_key: str
) -> Dict[str, Any]:
    """
    Parse all results from a completed batch job.

    Args:
        job_name: Batch job name
        api_key: Google AI API key

    Returns:
        Dict with parsed results and summary
    """
    genai = _ensure_genai_imported()
    client = genai.Client(api_key=api_key)

    # Load job metadata for episode info
    metadata = load_job_metadata(job_name)
    episode_lookup = {}
    if metadata:
        for ep in metadata.get('episodes', []):
            episode_lookup[ep['title']] = ep

    # Get batch status first
    batch_job = client.batches.get(name=job_name)
    status = batch_job.state.name if batch_job.state else 'UNKNOWN'

    if status != 'JOB_STATE_SUCCEEDED':
        return {
            'job_name': job_name,
            'status': status,
            'error': f'Job not completed. Current status: {status}',
            'results': [],
            'failed': [],
            'summary': {
                'total_requested': 0,
                'succeeded': 0,
                'failed': 0,
                'total_characters': 0
            }
        }

    # Parse results directly from API
    results = []
    failed = []
    total_characters = 0

    try:
        # Check if result file exists
        if not batch_job.dest or not batch_job.dest.file_name:
            return {
                'job_name': job_name,
                'status': status,
                'error': 'No result file found in batch job',
                'results': [],
                'failed': [],
                'summary': {
                    'total_requested': 0,
                    'succeeded': 0,
                    'failed': 0,
                    'total_characters': 0
                }
            }

        # Download result file content
        result_file_name = batch_job.dest.file_name
        file_content = client.files.download(file=result_file_name)

        # Decode bytes to string
        jsonl_content = file_content.decode('utf-8')

        # Parse each JSONL line
        for line in jsonl_content.strip().split('\n'):
            if not line.strip():
                continue

            try:
                result = json.loads(line)
                title = result.get('key', 'Unknown')
                episode_info = episode_lookup.get(title, {})

                # Extract transcript using helper function
                transcript = extract_transcript_from_result(result)

                if transcript and transcript.strip():
                    results.append({
                        'title': title,
                        'audio_url': episode_info.get('audio_url', ''),
                        'pub_date': episode_info.get('pub_date', ''),
                        'transcript': transcript,
                        'word_count': len(transcript.split()),
                        'success': True
                    })
                    total_characters += len(transcript)
                else:
                    failed.append({
                        'title': title,
                        'audio_url': episode_info.get('audio_url', ''),
                        'error': 'Empty transcript returned',
                        'phase': 'transcription'
                    })
            except json.JSONDecodeError as e:
                failed.append({
                    'title': 'Unknown',
                    'audio_url': '',
                    'error': f'Failed to parse JSONL line: {str(e)}',
                    'phase': 'parsing'
                })

    except Exception as e:
        return {
            'job_name': job_name,
            'status': status,
            'error': f'Error parsing results: {str(e)}',
            'results': results,
            'failed': failed,
            'summary': {
                'total_requested': len(results) + len(failed),
                'succeeded': len(results),
                'failed': len(failed),
                'total_characters': total_characters
            }
        }

    return {
        'job_name': job_name,
        'status': status,
        'show_name': metadata.get('show_name', 'Podcast') if metadata else 'Podcast',
        'results': results,
        'failed': failed,
        'summary': {
            'total_requested': len(results) + len(failed),
            'succeeded': len(results),
            'failed': len(failed),
            'total_characters': total_characters
        }
    }
