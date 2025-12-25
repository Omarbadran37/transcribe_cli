"""
Component Catalog - The Security Boundary

These components represent the whitelisted UI elements that can be rendered.
All components embody brutalist principles: transparency, minimal decoration,
and exposure of underlying data structures.
"""

from .podcast_card import PodcastCard, EpisodeCard
from .reasoning_trace import ReasoningTrace, UIContext
from .transcript_viewer import (
    TranscriptViewer,
    TranscriptSegment,
    SpeakerTimeline,
    ConfidenceHeatmap,
)

__all__ = [
    "PodcastCard",
    "EpisodeCard",
    "ReasoningTrace",
    "UIContext",
    "TranscriptViewer",
    "TranscriptSegment",
    "SpeakerTimeline",
    "ConfidenceHeatmap",
]
