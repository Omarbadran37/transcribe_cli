"""
Batch Tool 1: Submit Batch Transcription Job

Submits a batch of podcast episodes to Google Gemini Batch API for cost-effective transcription.
Mirrors the workflow pattern from podcast_transcribe.py.
"""

import json
from utils.cli_context import Context


from models.input_models import BatchSubmitInput
from models.response_format import ResponseFormat
from utils.storage_config import check_transcript_exists, get_fallback_date
from utils.gemini import get_gemini_api_key
from utils.errors import handle_error
from utils.podcast import parse_rss_feed

from .core.uploader import download_and_upload_audio, cleanup_uploaded_files
from .core.job_manager import create_batch_job, save_job_metadata


async def transcribe_submit_batch(params: BatchSubmitInput, ctx: Context) -> str:
    """
    Submit a batch transcription job to Google Gemini Batch API (50% cost savings).

    Parameters:
    - episodes: List of {title, audio_url, pub_date} OR
    - rss_url: RSS feed URL to parse automatically
    - show_name: Required - podcast name for file naming
    - max_episodes: 1-50 (default 50)
    - filter_cached: Skip existing transcripts (default True)
    - speaker_diarization: Enable speaker identification (default True)
    - include_timestamps: Include timestamps (default True)

    Returns: Batch job info with job name, status, and next steps.

    Examples: "Transcribe 5 Planet Money episodes in batch"
    Note: Processing takes 2-8 hours. 50% cost discount vs standard API.
    """
    try:
        # Validate inputs
        if not params.episodes and not params.rss_url:
            return json.dumps({
                'error': 'Must provide either episodes list or rss_url',
                'usage': {
                    'episodes': 'List of {title, audio_url, pub_date} dicts',
                    'rss_url': 'RSS feed URL to auto-parse'
                }
            }, indent=2)

        if not params.show_name:
            return json.dumps({
                'error': 'show_name is required for batch transcription',
                'reason': 'Used for file naming and organization'
            }, indent=2)

        # Step 1: Get API key
        if ctx:
            await ctx.report_progress(0.05, "Getting API key...")
        api_key = await get_gemini_api_key(ctx)

        # Step 2: Parse RSS if needed
        episodes = list(params.episodes) if params.episodes else []
        show_name = params.show_name

        if params.rss_url:
            if ctx:
                await ctx.report_progress(0.10, "Parsing RSS feed...")

            rss_result = parse_rss_feed(params.rss_url, params.max_episodes)

            if not rss_result or not isinstance(rss_result, list):
                return json.dumps({
                    'error': 'RSS parsing failed or returned no episodes',
                    'rss_url': params.rss_url
                }, indent=2)

            # Convert RSS episodes to our format
            for ep in rss_result:
                episodes.append({
                    'title': ep.get('title', 'Unknown'),
                    'audio_url': ep.get('audio_url', ''),
                    'pub_date': ep.get('pub_date', '')
                })

        if not episodes:
            return json.dumps({
                'error': 'No episodes found',
                'suggestions': [
                    'Check RSS URL is valid',
                    'Verify feed has episodes',
                    'Try providing episodes directly'
                ]
            }, indent=2)

        # Step 3: Filter cached episodes
        if params.filter_cached:
            if ctx:
                await ctx.report_progress(0.15, "Checking for existing transcripts...")

            uncached = []
            for ep in episodes:
                title = ep.get('title', 'Unknown')
                date = ep.get('pub_date', '') or get_fallback_date()

                exists, _, _ = check_transcript_exists(show_name, title, date)
                if not exists:
                    uncached.append(ep)

            cached_count = len(episodes) - len(uncached)
            episodes = uncached

            if cached_count > 0 and ctx:
                await ctx.report_progress(
                    0.20,
                    f"Found {len(episodes)} new episodes ({cached_count} already cached)"
                )

        if not episodes:
            return json.dumps({
                'message': 'All episodes already cached',
                'cached_count': len(params.episodes or []),
                'suggestion': 'Use filter_cached=False to re-transcribe'
            }, indent=2)

        # Step 4 & 5: Download audio and upload to Gemini File API
        if ctx:
            await ctx.report_progress(0.25, f"Downloading and uploading {len(episodes)} episodes...")

        async def progress_callback(progress: float, message: str):
            if ctx:
                # Map 0-1 progress to 0.25-0.80 range
                mapped_progress = 0.25 + (progress * 0.55)
                await ctx.report_progress(mapped_progress, message)

        uploaded, upload_failed = await download_and_upload_audio(
            episodes,
            api_key,
            progress_callback
        )

        if not uploaded:
            return json.dumps({
                'error': 'All episodes failed to upload',
                'failed': upload_failed
            }, indent=2)

        # Step 6 & 7: Create and submit batch job
        if ctx:
            await ctx.report_progress(0.85, "Submitting batch job...")

        job_name = create_batch_job(
            uploaded,
            api_key,
            include_timestamps=params.include_timestamps,
            speaker_diarization=params.speaker_diarization
        )

        # Step 8: Save metadata
        if ctx:
            await ctx.report_progress(0.90, "Saving job metadata...")

        save_job_metadata(
            job_name,
            show_name,
            uploaded,
            params.job_name
        )

        # Step 9: Cleanup local files (keep Gemini files for batch processing)
        if ctx:
            await ctx.report_progress(0.95, "Cleaning up temporary files...")

        for ep in uploaded:
            if ep.local_path and ep.local_path.exists():
                try:
                    ep.local_path.unlink()
                except Exception:
                    pass

        if ctx:
            await ctx.report_progress(1.0, "Batch job submitted!")

        # Calculate estimated cost (roughly $0.01 per minute of audio at batch pricing)
        estimated_minutes = len(uploaded) * 30  # Assume 30 min avg
        estimated_cost = estimated_minutes * 0.01 * 0.5  # 50% batch discount

        # Format response
        if params.response_format == ResponseFormat.JSON:
            return json.dumps({
                'job_name': job_name,
                'status': 'PENDING',
                'show_name': show_name,
                'episodes_submitted': len(uploaded),
                'episodes_failed': len(upload_failed),
                'estimated_cost_usd': round(estimated_cost, 2),
                'estimated_completion_hours': '2-8',
                'cost_savings_percent': 50,
                'failed_uploads': upload_failed if upload_failed else None,
                'next_steps': {
                    'check_status': f'transcribe_batch_status(job_name="{job_name}")',
                    'get_results': f'transcribe_batch_results(job_name="{job_name}", show_name="{show_name}")'
                }
            }, indent=2)
        else:
            failed_section = ""
            if upload_failed:
                failed_section = f"\n\n## Upload Failures ({len(upload_failed)})\n\n"
                for f in upload_failed[:5]:
                    failed_section += f"- {f['title']}: {f['error']}\n"
                if len(upload_failed) > 5:
                    failed_section += f"- ... and {len(upload_failed) - 5} more\n"

            return f"""# Batch Transcription Job Submitted

**Job Name**: `{job_name}`
**Show**: {show_name}
**Status**: PENDING
**Episodes Submitted**: {len(uploaded)}
**Estimated Cost**: ${estimated_cost:.2f} (50% batch discount)
**Estimated Completion**: 2-8 hours
{failed_section}
## Next Steps

1. **Check status**: `transcribe_batch_status(job_name="{job_name}")`
2. **Get results** (when SUCCEEDED): `transcribe_batch_results(job_name="{job_name}", show_name="{show_name}")`

## Episodes Submitted

{chr(10).join(f'- {ep.title}' for ep in uploaded[:10])}
{'...' + f' and {len(uploaded) - 10} more' if len(uploaded) > 10 else ''}

---

**Note**: Batch jobs typically complete in 2-8 hours. Save the job name to track progress."""

    except Exception as e:
        return handle_error(e, "Batch job submission")
