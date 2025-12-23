"""
Tool 7: Format & Enhance Transcript

Formats and enhances raw transcripts into professional documents.
"""

import json
from utils.cli_context import Context


from models.input_models import FormatTranscriptInput
from models.response_format import ResponseFormat
from utils.formatting import (
    clean_transcript_text,
    identify_speakers,
    format_transcript_professional
)
from utils.errors import handle_error


async def transcribe_format_transcript(params: FormatTranscriptInput, ctx: Context) -> str:
    """
    Format raw transcripts into professional documents with speaker detection, sections, and filler removal.

    Parameters: raw_transcript, title, include_timestamps, clean_filler_words, auto_detect_speakers, detect_sections, response_format, detail_level.

    Returns: Formatted transcript (concise: clean text only, detailed: with formatting statistics and speaker list).

    Examples: "Format this podcast transcript with speaker labels and section headings"
    Note: Local processing (no API calls). Detects speakers, removes fillers, adds sections automatically.
    """
    try:
        await ctx.report_progress(0.2, "Analyzing transcript structure...")

        # Clean filler words if requested
        if params.clean_filler_words:
            cleaned_transcript = clean_transcript_text(params.raw_transcript)
        else:
            cleaned_transcript = params.raw_transcript

        await ctx.report_progress(0.4, "Identifying speakers...")

        # Get speaker list
        speakers = None
        if params.auto_detect_speakers:
            speakers = sorted(list(identify_speakers(cleaned_transcript)))

        await ctx.report_progress(0.6, "Formatting transcript...")

        # Format the transcript
        formatted = format_transcript_professional(
            cleaned_transcript,
            title=params.title,
            speakers=speakers,
            include_timestamps=params.include_timestamps
        )

        await ctx.report_progress(0.9, "Finalizing output...")

        # Return formatted response
        if params.response_format == ResponseFormat.JSON:
            speakers_list = speakers if speakers else identify_speakers(cleaned_transcript)
            return json.dumps({
                "title": params.title,
                "speakers": sorted(list(speakers_list)),
                "formatted_transcript": formatted,
                "statistics": {
                    "original_length": len(params.raw_transcript),
                    "cleaned_length": len(formatted),
                    "speaker_count": len(speakers_list) if speakers_list else 0,
                },
                "formatting_applied": {
                    "timestamps": params.include_timestamps,
                    "filler_words_removed": params.clean_filler_words,
                    "speakers_identified": params.auto_detect_speakers,
                    "sections_detected": params.detect_sections
                }
            }, indent=2, ensure_ascii=False)
        else:
            return formatted

    except Exception as e:
        return handle_error(e, "Transcript formatting")
