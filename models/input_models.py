"""
Pydantic input models for transcribe MCP server tools.
"""

from typing import Optional, List, Dict
from pydantic import BaseModel, Field, field_validator, ConfigDict

from .response_format import ResponseFormat


# ============================================================================
# STANDARD TOOL INPUT MODELS
# ============================================================================

class YouTubeTranscriptInput(BaseModel):
    """Input model for YouTube transcript extraction."""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        extra='forbid'
    )

    video_url_or_id: str = Field(
        ...,
        description="YouTube video URL or ID (e.g., 'dQw4w9WgXcQ', 'https://youtube.com/watch?v=dQw4w9WgXcQ')",
        min_length=11,
        max_length=500
    )
    include_timestamps: bool = Field(
        default=True,
        description="Include timestamp information in the transcript"
    )
    response_format: ResponseFormat = Field(
        default=ResponseFormat.MARKDOWN,
        description="Output format: 'markdown' for human-readable or 'json' for machine-readable"
    )
    auto_format: bool = Field(
        default=True,
        description="Automatically format transcript into clean, professional document"
    )
    clean_filler_words: bool = Field(
        default=True,
        description="When auto_format=True, remove filler words (um, uh, you know, etc.)"
    )
    save_to_disk: bool = Field(
        default=True,
        description="Save transcript to disk as dual files in transcripts/raw/ and transcripts/formatted/"
    )
    channel_name: Optional[str] = Field(
        default=None,
        description="Channel/creator name for filename (e.g., 'TED Talks Daily'). Defaults to 'YouTube'"
    )
    video_date: Optional[str] = Field(
        default=None,
        description="Video publish date in YYYY-MM-DD format. Defaults to today's date if save_to_disk=True"
    )
    detail_level: str = Field(
        default="concise",
        description="Response verbosity: 'concise' (essential data only) or 'detailed' (includes all metadata)"
    )
    use_cache: bool = Field(
        default=True,
        description="Use cached transcript if available"
    )


class FindPodcastInput(BaseModel):
    """Input model for podcast RSS feed discovery."""
    model_config = ConfigDict(str_strip_whitespace=True, extra='forbid')

    podcast_name: str = Field(
        ...,
        description="Podcast name to search for (e.g., 'Lex Fridman Podcast', 'The Daily')",
        min_length=2,
        max_length=200
    )
    response_format: ResponseFormat = Field(
        default=ResponseFormat.MARKDOWN,
        description="Output format: 'markdown' or 'json'"
    )
    detail_level: str = Field(
        default="concise",
        description="Response verbosity: 'concise' (essential data only) or 'detailed' (includes all metadata)"
    )

    @field_validator('podcast_name')
    @classmethod
    def validate_podcast_name(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Podcast name cannot be empty or whitespace only")
        return v.strip()


class ParseRSSInput(BaseModel):
    """Input model for RSS feed parsing."""
    model_config = ConfigDict(str_strip_whitespace=True, extra='forbid')

    rss_url: str = Field(
        ...,
        description="RSS feed URL (e.g., 'https://feeds.megaphone.fm/lexfridmanpodcast')",
        pattern=r'^https?://.+'
    )
    max_episodes: int = Field(
        default=10,
        description="Maximum number of episodes to return",
        ge=1,
        le=50
    )
    response_format: ResponseFormat = Field(
        default=ResponseFormat.MARKDOWN,
        description="Output format: 'markdown' or 'json'"
    )
    detail_level: str = Field(
        default="concise",
        description="Response verbosity: 'concise' (essential data only) or 'detailed' (includes all metadata)"
    )


class TranscribePodcastInput(BaseModel):
    """Input model for podcast episode transcription."""
    model_config = ConfigDict(str_strip_whitespace=True, extra='forbid')

    audio_url: str = Field(
        ...,
        description="Direct URL to audio file (.mp3, .m4a, .wav)"
    )
    episode_title: Optional[str] = Field(
        None,
        description="Episode title for metadata (optional)",
        max_length=200
    )
    include_timestamps: bool = Field(
        default=True,
        description="Include timestamps in transcript"
    )
    speaker_diarization: bool = Field(
        default=True,
        description="Identify and label different speakers"
    )
    save_to_disk: bool = Field(
        default=True,
        description="Save transcript to transcripts/raw/ and transcripts/formatted/ directories"
    )
    response_format: ResponseFormat = Field(
        default=ResponseFormat.MARKDOWN,
        description="Output format: 'markdown' or 'json'"
    )
    auto_format: bool = Field(
        default=True,
        description="Automatically format transcript into clean, professional document"
    )
    clean_filler_words: bool = Field(
        default=True,
        description="When auto_format=True, remove filler words (um, uh, you know, etc.)"
    )
    show_name: Optional[str] = Field(
        default=None,
        description="Podcast/show name for filename (e.g., 'How I Built This'). Defaults to 'Podcast'"
    )
    episode_date: Optional[str] = Field(
        default=None,
        description="Episode publish date in YYYY-MM-DD format. Defaults to today's date if save_to_disk=True"
    )
    detail_level: str = Field(
        default="concise",
        description="Response verbosity: 'concise' (essential data only) or 'detailed' (includes all metadata)"
    )


class FormatTranscriptInput(BaseModel):
    """Input model for transcript formatting and enhancement."""
    model_config = ConfigDict(str_strip_whitespace=True, extra='forbid')

    raw_transcript: str = Field(
        ...,
        description="Raw transcript text to format",
        min_length=10
    )
    title: str = Field(
        default="Interview Transcript",
        description="Title for the formatted transcript",
        max_length=200
    )
    include_timestamps: bool = Field(
        default=True,
        description="Include timestamps in formatted output"
    )
    clean_filler_words: bool = Field(
        default=True,
        description="Remove filler words (um, uh, you know, etc.)"
    )
    auto_detect_speakers: bool = Field(
        default=True,
        description="Automatically detect and list speakers"
    )
    detect_sections: bool = Field(
        default=True,
        description="Automatically detect and create section headings"
    )
    response_format: ResponseFormat = Field(
        default=ResponseFormat.MARKDOWN,
        description="Output format: 'markdown' or 'json'"
    )
    detail_level: str = Field(
        default="concise",
        description="Response verbosity: 'concise' (essential data only) or 'detailed' (includes all metadata)"
    )


# ============================================================================
# BATCH TOOL INPUT MODELS
# ============================================================================

class BatchSubmitInput(BaseModel):
    """Input for batch transcription submission."""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        extra='forbid'
    )

    episodes: Optional[List[Dict[str, str]]] = Field(
        None,
        description="List of episodes with 'title' and 'audio_url' keys"
    )
    rss_url: Optional[str] = Field(
        None,
        description="RSS feed URL to parse automatically"
    )
    show_name: str = Field(
        ...,
        description="Podcast/show name for file naming and organization (e.g., 'Planet Money')",
        min_length=1,
        max_length=200
    )
    max_episodes: int = Field(
        50,
        description="Maximum episodes to process from RSS feed",
        ge=1,
        le=1000
    )
    filter_cached: bool = Field(
        True,
        description="Skip episodes that already exist on disk"
    )
    job_name: Optional[str] = Field(
        None,
        description="Custom name for the batch job"
    )
    speaker_diarization: bool = Field(
        True,
        description="Enable speaker identification in transcripts"
    )
    include_timestamps: bool = Field(
        True,
        description="Include timestamps in transcripts"
    )
    auto_format: bool = Field(
        True,
        description="Automatically format transcripts with professional formatting (speaker detection, section headings, filler word removal)"
    )
    clean_filler_words: bool = Field(
        True,
        description="Remove filler words when auto_format=True (only applies if auto_format is enabled)"
    )
    response_format: ResponseFormat = Field(
        ResponseFormat.MARKDOWN,
        description="Output format: 'markdown' or 'json'"
    )
    detail_level: str = Field(
        default="concise",
        description="Response verbosity: 'concise' (essential data only) or 'detailed' (includes all metadata)"
    )

    @field_validator('episodes', 'rss_url')
    @classmethod
    def check_input(cls, v):
        """Ensure at least one input is provided."""
        return v


class BatchStatusInput(BaseModel):
    """Input for checking batch status."""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        extra='forbid'
    )

    job_name: str = Field(
        ...,
        description="Batch job name (e.g., 'batches/123456789')",
        min_length=8
    )
    response_format: ResponseFormat = Field(
        ResponseFormat.MARKDOWN,
        description="Output format: 'markdown' or 'json'"
    )
    detail_level: str = Field(
        default="concise",
        description="Response verbosity: 'concise' (essential data only) or 'detailed' (includes all metadata)"
    )


class BatchResultsInput(BaseModel):
    """Input for retrieving batch results."""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        extra='forbid'
    )

    job_name: str = Field(
        ...,
        description="Batch job name (e.g., 'batches/123456789')",
        min_length=8
    )
    show_name: str = Field(
        ...,
        description="Podcast/show name for file naming and organization (e.g., 'Planet Money')",
        min_length=1,
        max_length=200
    )
    auto_format: bool = Field(
        True,
        description="Automatically format transcripts with professional formatting (speaker detection, section headings, filler word removal)"
    )
    clean_filler_words: bool = Field(
        True,
        description="Remove filler words when auto_format=True (only applies if auto_format is enabled)"
    )
    response_format: ResponseFormat = Field(
        ResponseFormat.MARKDOWN,
        description="Output format: 'markdown' or 'json'"
    )
    detail_level: str = Field(
        default="concise",
        description="Response verbosity: 'concise' (essential data only) or 'detailed' (includes all metadata)"
    )


class SpotifySearchInput(BaseModel):
    """Input model for Spotify guest search."""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        extra='forbid'
    )

    guest_name: str = Field(
        ...,
        description="Guest name to search for (e.g., 'Brené Brown', 'Tim Ferriss')",
        min_length=2,
        max_length=100
    )
    year: Optional[int] = Field(
        default=2025,
        description="Filter episodes by release year (defaults to current year 2025)",
        ge=2000,
        le=2030
    )
    max_results: int = Field(
        default=5,
        description="Maximum number of episodes to return",
        ge=1,
        le=50
    )
    response_format: ResponseFormat = Field(
        default=ResponseFormat.MARKDOWN,
        description="Output format: 'markdown' or 'json'"
    )
    detail_level: str = Field(
        default="concise",
        description="Response verbosity: 'concise' (essential data only) or 'detailed' (includes all metadata)"
    )

    @field_validator('guest_name')
    @classmethod
    def validate_guest_name(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Guest name cannot be empty or whitespace only")
        return v.strip()
