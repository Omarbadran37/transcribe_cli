"""
Batch processing core modules.

Provides the building blocks for batch transcription:
- uploader: Download audio + upload to Gemini File API
- job_manager: JSONL creation + batch job CRUD
- result_parser: Parse JSONL results + extract transcripts
"""

from .uploader import download_and_upload_audio, cleanup_uploaded_files
from .job_manager import create_batch_job, get_batch_status, save_job_metadata, load_job_metadata
from .result_parser import parse_batch_results, extract_transcript_from_result

__all__ = [
    'download_and_upload_audio',
    'cleanup_uploaded_files',
    'create_batch_job',
    'get_batch_status',
    'save_job_metadata',
    'load_job_metadata',
    'parse_batch_results',
    'extract_transcript_from_result',
]
