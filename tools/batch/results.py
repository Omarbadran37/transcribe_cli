"""
Batch Tool 3: Get Batch Transcription Results

Retrieves completed transcripts from a batch job and saves them using dual-file storage.
Mirrors the workflow pattern from podcast_transcribe.py.
"""

import json
from utils.cli_context import Context


from models.input_models import BatchResultsInput
from models.response_format import ResponseFormat
from utils.storage_config import save_transcript_dual, check_transcript_exists, get_fallback_date
from utils.gemini import get_gemini_api_key
from utils.errors import handle_error
from utils.formatting import format_transcript_standard

from .core.result_parser import parse_batch_results
from .core.job_manager import load_job_metadata


async def transcribe_batch_results(params: BatchResultsInput, ctx: Context) -> str:
    """
    Retrieve results from a completed batch transcription job.

    Saves dual files for each episode: raw transcript and formatted markdown.

    Parameters:
    - job_name: Batch job ID (e.g., 'batches/abc123...')
    - show_name: Required - podcast name for file naming
    - auto_format: Format transcripts professionally (default True)

    Returns: Summary of retrieved transcripts with file paths.

    Examples: "Get results from batch job batches/xyz123"
    Note: Only works with SUCCEEDED jobs. Transcripts saved to transcripts/raw/ and transcripts/formatted/.
    """
    try:
        if not params.show_name:
            return json.dumps({
                'error': 'show_name is required',
                'reason': 'Used for file naming and organization',
                'example': 'show_name="Planet Money"'
            }, indent=2)

        # Get API key
        if ctx:
            await ctx.report_progress(0.1, "Getting API key...")
        api_key = await get_gemini_api_key(ctx)

        # Parse results from batch API
        if ctx:
            await ctx.report_progress(0.2, "Retrieving batch results...")

        results = parse_batch_results(params.job_name, api_key)

        if 'error' in results and not results.get('results'):
            return json.dumps({
                'error': results['error'],
                'job_name': params.job_name,
                'status': results.get('status', 'UNKNOWN')
            }, indent=2)

        # Save each successful transcript
        if ctx:
            await ctx.report_progress(0.4, "Saving transcripts to disk...")

        saved_count = 0
        skipped_count = 0
        save_errors = []

        for i, result in enumerate(results.get('results', [])):
            if not result.get('success') or not result.get('transcript'):
                continue

            title = result.get('title', 'Unknown')
            raw_transcript = result.get('transcript', '')
            episode_date = result.get('pub_date', '') or get_fallback_date()

            try:
                # Check if already exists
                exists, raw_path, formatted_path = check_transcript_exists(
                    params.show_name, title, episode_date
                )

                if exists:
                    result['raw_path'] = str(raw_path) if raw_path else None
                    result['formatted_path'] = str(formatted_path) if formatted_path else None
                    result['already_existed'] = True
                    skipped_count += 1
                    continue

                # Format transcript if requested
                if params.auto_format:
                    if ctx:
                        progress = 0.4 + (i / len(results.get('results', [])) * 0.4)
                        await ctx.report_progress(progress, f"Formatting: {title[:50]}...")

                    formatted_transcript = format_transcript_standard(
                        raw_transcript,
                        title=title,
                        api_key=api_key
                    )
                else:
                    formatted_transcript = raw_transcript

                # Save dual files
                metadata = {
                    "source_type": "podcast",
                    "source": result.get('audio_url', 'batch_job'),
                    "title": title,
                    "show_name": params.show_name,
                    "episode_date": episode_date,
                    "batch_job": params.job_name
                }

                raw_path, formatted_path = save_transcript_dual(
                    raw_transcript,
                    formatted_transcript,
                    params.show_name,
                    title,
                    episode_date,
                    metadata
                )

                result['raw_path'] = str(raw_path)
                result['formatted_path'] = str(formatted_path)
                result['auto_formatted'] = params.auto_format
                saved_count += 1

            except Exception as e:
                save_errors.append({
                    'title': title,
                    'error': str(e)
                })

        if ctx:
            await ctx.report_progress(0.95, "Finalizing...")

        # Format response
        summary = results.get('summary', {})

        if params.response_format == ResponseFormat.JSON:
            return json.dumps({
                'job_name': params.job_name,
                'show_name': params.show_name,
                'status': results.get('status', 'UNKNOWN'),
                'summary': {
                    'total_requested': summary.get('total_requested', 0),
                    'succeeded': summary.get('succeeded', 0),
                    'failed': summary.get('failed', 0),
                    'saved': saved_count,
                    'skipped_existing': skipped_count,
                    'save_errors': len(save_errors),
                    'total_characters': summary.get('total_characters', 0)
                },
                'results': [
                    {
                        'title': r.get('title'),
                        'raw_path': r.get('raw_path'),
                        'formatted_path': r.get('formatted_path'),
                        'word_count': r.get('word_count', 0),
                        'already_existed': r.get('already_existed', False)
                    }
                    for r in results.get('results', [])[:20]  # Limit to 20
                ],
                'failed': results.get('failed', [])[:10],  # Limit to 10
                'save_errors': save_errors[:10] if save_errors else None
            }, indent=2)
        else:
            # Build markdown response
            results_list = results.get('results', [])
            failed_list = results.get('failed', [])

            markdown = f"""# Batch Transcription Results

**Job**: `{params.job_name}`
**Show**: {params.show_name}
**Status**: {results.get('status', 'UNKNOWN')}

## Summary

- **Total**: {summary.get('total_requested', 0)} episodes
- **Succeeded**: {summary.get('succeeded', 0)}
- **Failed**: {summary.get('failed', 0)}
- **Newly Saved**: {saved_count}
- **Already Existed**: {skipped_count}
- **Total Characters**: {summary.get('total_characters', 0):,}

## Saved Transcripts

"""
            for i, result in enumerate(results_list[:10], 1):
                if result.get('raw_path'):
                    status = "Already existed" if result.get('already_existed') else "Saved"
                    markdown += f"""### {i}. {result.get('title', 'Unknown')}
- Words: {result.get('word_count', 0):,}
- Status: {status}
- Raw: `{result.get('raw_path', 'N/A')}`
- Formatted: `{result.get('formatted_path', 'N/A')}`

"""

            if len(results_list) > 10:
                markdown += f"\n*... and {len(results_list) - 10} more transcripts*\n"

            if failed_list:
                markdown += "\n## Failed Transcriptions\n\n"
                for i, failed in enumerate(failed_list[:5], 1):
                    markdown += f"- **{failed.get('title', 'Unknown')}**: {failed.get('error', 'Unknown error')}\n"
                if len(failed_list) > 5:
                    markdown += f"\n*... and {len(failed_list) - 5} more failures*\n"

            if save_errors:
                markdown += "\n## Save Errors\n\n"
                for err in save_errors[:5]:
                    markdown += f"- **{err.get('title')}**: {err.get('error')}\n"

            markdown += f"""
---

**All transcripts saved to:**
- Raw: `transcripts/raw/`
- Formatted: `transcripts/formatted/`

Files are named: `{params.show_name.replace(' ', '_')}-[episode_title]-[date].txt`"""

            return markdown

    except Exception as e:
        return handle_error(e, "Batch results retrieval")
