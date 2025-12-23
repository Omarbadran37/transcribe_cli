"""
Batch Tool 2: Check Batch Job Status

Monitors the progress of a batch transcription job.
"""

import json
from utils.cli_context import Context


from models.input_models import BatchStatusInput
from models.response_format import ResponseFormat
from utils.gemini import get_gemini_api_key
from utils.errors import handle_error

from .core.job_manager import get_batch_status


async def transcribe_batch_status(params: BatchStatusInput, ctx: Context) -> str:
    """
    Check the status and progress of a batch transcription job.

    Parameters:
    - job_name: Batch job ID (e.g., 'batches/abc123...')

    Returns: Job status (PENDING/RUNNING/SUCCEEDED/FAILED) and progress.

    Examples: "Check progress on batch job batches/xyz123"
    Note: Status states: PENDING -> RUNNING -> SUCCEEDED/FAILED. Check every 30 minutes.
    """
    try:
        # Get API key
        api_key = await get_gemini_api_key(ctx)

        # Get status from API
        status = get_batch_status(params.job_name, api_key)

        # Format response
        if params.response_format == ResponseFormat.JSON:
            return json.dumps(status, indent=2)
        else:
            # Create progress bar
            progress_pct = status.get('progress_percent', 0)
            filled = int(progress_pct / 5)
            progress_bar = '#' * filled + '-' * (20 - filled)

            state = status.get('status', 'UNKNOWN')
            state_emoji = {
                'JOB_STATE_PENDING': '...',
                'JOB_STATE_RUNNING': '...',
                'JOB_STATE_SUCCEEDED': 'YES',
                'JOB_STATE_FAILED': 'NO',
                'UNKNOWN': '?'
            }.get(state, '?')

            next_step = ""
            if state == 'JOB_STATE_SUCCEEDED':
                next_step = f'\n\n## Ready for Results\n\nUse `transcribe_batch_results(job_name="{params.job_name}", show_name="YOUR_SHOW_NAME")` to retrieve transcripts.'
            elif state == 'JOB_STATE_FAILED':
                next_step = '\n\n## Job Failed\n\nThe batch job failed. Check the job details or try resubmitting.'
            else:
                next_step = '\n\n## Still Processing\n\nCheck again in 15-30 minutes.'

            return f"""# Batch Job Status

**Job**: `{params.job_name}`
**Status**: {state}
**Completed**: {state_emoji}

## Progress

[{progress_bar}] {progress_pct}%

- Total: {status.get('total', 0)} episodes
- Succeeded: {status.get('succeeded', 0)}
- Failed: {status.get('failed', 0)}
- Remaining: {status.get('total', 0) - status.get('completed', 0)}

## Timestamps

- Created: {status.get('create_time', 'N/A')}
- Updated: {status.get('update_time', 'N/A')}
{next_step}"""

    except Exception as e:
        return handle_error(e, "Batch status check")
