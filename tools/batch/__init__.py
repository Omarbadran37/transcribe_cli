"""
Batch processing tools for transcribe MCP server.

Provides 3 batch transcription tools (simplified from original 6):
1. submit.py - Submit batch transcription jobs
2. status.py - Check batch job status
3. results.py - Get batch transcription results
"""

# Import all batch tools to register them with MCP server
from .submit import transcribe_submit_batch
from .status import transcribe_batch_status
from .results import transcribe_batch_results

__all__ = [
    'transcribe_submit_batch',
    'transcribe_batch_status',
    'transcribe_batch_results',
]
