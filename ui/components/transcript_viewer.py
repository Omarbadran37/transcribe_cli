"""
Transcript Viewer Component

Interactive transcript display with brutalist visualizations:
- Speaker timeline (ASCII Gantt chart)
- Confidence heatmaps
- Timestamp synchronization
- Raw data inspection
"""

from textual.app import ComposeResult
from textual.widgets import Static, DataTable, RichLog
from textual.containers import Container, Horizontal, Vertical, ScrollableContainer
from rich.text import Text
from rich.table import Table
from datetime import timedelta


class TranscriptSegment(Container):
    """
    A single transcript segment with speaker, timestamp, and confidence.

    Brutalist features:
    - Confidence visualized as text opacity/color
    - Timestamp always visible
    - Speaker identity exposed
    - Click to jump to audio position
    """

    DEFAULT_CSS = """
    TranscriptSegment {
        height: auto;
        border-left: solid $accent;
        padding: 1 2;
        margin: 0 0 1 0;
    }

    TranscriptSegment:hover {
        background: $accent;
        color: $surface;
    }

    TranscriptSegment .segment-header {
        height: 1;
        text-style: bold;
    }

    TranscriptSegment .segment-text {
        height: auto;
        padding: 0 0 0 2;
    }

    TranscriptSegment .segment-metadata {
        height: 1;
        color: $text-muted;
        text-style: dim italic;
    }
    """

    def __init__(
        self,
        speaker: str,
        timestamp: str,
        text: str,
        confidence: float,
        duration_sec: float | None = None,
        **kwargs,
    ):
        super().__init__(**kwargs)
        self.speaker = speaker
        self.timestamp = timestamp
        self.text = text
        self.confidence = confidence
        self.duration_sec = duration_sec

    def compose(self) -> ComposeResult:
        """Compose the segment"""
        # Header: Speaker + Timestamp + Confidence
        header = Text()
        header.append(f"[{self.timestamp}] ", style="cyan")
        header.append(f"{self.speaker}", style="bold white")
        header.append(f" {self._render_confidence()}", style="dim")

        yield Static(header, classes="segment-header")

        # Text with confidence-based styling
        text_style = self._get_text_style()
        yield Static(self.text, classes="segment-text", style=text_style)

        # Metadata (brutalist: expose everything)
        metadata = Text()
        metadata.append(
            f"confidence: {self.confidence:.3f} | ",
            style="dim italic",
        )
        if self.duration_sec:
            metadata.append(f"duration: {self.duration_sec:.1f}s | ", style="dim italic")
        metadata.append(f"speaker_id: {self.speaker}", style="dim italic")

        yield Static(metadata, classes="segment-metadata")

    def _render_confidence(self) -> str:
        """ASCII confidence bar"""
        filled = int(self.confidence * 10)
        empty = 10 - filled
        return "[" + "█" * filled + "░" * empty + "]"

    def _get_text_style(self) -> str:
        """Style text based on confidence (brutalist: make uncertainty visible)"""
        if self.confidence >= 0.9:
            return "white"
        elif self.confidence >= 0.7:
            return "white dim"
        else:
            return "yellow dim"  # Low confidence = warning color


class SpeakerTimeline(Container):
    """
    ASCII Gantt chart showing speaker activity over time.

    Brutalist visualization using box-drawing characters.
    """

    DEFAULT_CSS = """
    SpeakerTimeline {
        height: auto;
        border: solid $accent;
        padding: 1;
        background: $surface;
    }

    SpeakerTimeline .timeline-header {
        height: 1;
        background: $accent;
        color: $surface;
        text-style: bold;
        padding: 0 1;
    }

    SpeakerTimeline .timeline-canvas {
        height: auto;
        padding: 1;
        overflow: auto;
    }
    """

    def __init__(self, segments: list[dict], total_duration_min: float, **kwargs):
        """
        Args:
            segments: List of {speaker, start_time, end_time, confidence}
            total_duration_min: Total audio duration in minutes
        """
        super().__init__(**kwargs)
        self.segments = segments
        self.total_duration_min = total_duration_min

    def compose(self) -> ComposeResult:
        """Compose the timeline"""
        yield Static("SPEAKER TIMELINE (Gantt Chart)", classes="timeline-header")

        # Render ASCII Gantt chart
        timeline_viz = self._render_timeline()
        yield Static(timeline_viz, classes="timeline-canvas")

    def _render_timeline(self) -> Text:
        """
        Render an ASCII Gantt chart of speaker segments.

        Example output:
        Time:     0min ──────────── 30min ──────────── 60min
        Speaker A ███████████░░░░░░░░░░░░░░░░░░░░░░░░░░
        Speaker B ░░░░░░░░░░░███████████████░░░░░░░░░░░
        Speaker C ░░░░░░░░░░░░░░░░░░░░░░░░░░███████████
        """
        # Group segments by speaker
        speakers = {}
        for seg in self.segments:
            speaker = seg["speaker"]
            if speaker not in speakers:
                speakers[speaker] = []
            speakers[speaker].append(seg)

        # Timeline width (characters)
        timeline_width = 60
        timeline = Text()

        # Time axis
        time_axis = Text()
        time_axis.append("Time:     ", style="dim")
        time_axis.append("0min ", style="dim")
        time_axis.append("─" * (timeline_width // 2 - 5), style="dim")
        mid_min = int(self.total_duration_min / 2)
        time_axis.append(f" {mid_min}min ", style="dim")
        time_axis.append("─" * (timeline_width // 2 - 5), style="dim")
        time_axis.append(f" {int(self.total_duration_min)}min\n", style="dim")
        timeline.append(time_axis)

        # Speaker rows
        for speaker, segs in speakers.items():
            row = Text()
            row.append(f"{speaker:10s} ", style="bold")

            # Create timeline bar
            bar = ["░"] * timeline_width
            for seg in segs:
                start_pct = seg["start_time"] / (self.total_duration_min * 60)
                end_pct = seg["end_time"] / (self.total_duration_min * 60)
                start_pos = int(start_pct * timeline_width)
                end_pos = int(end_pct * timeline_width)

                # Fill with confidence-based character
                char = "█" if seg.get("confidence", 1.0) > 0.7 else "▓"
                for i in range(start_pos, min(end_pos, timeline_width)):
                    bar[i] = char

            row.append("".join(bar), style="white")
            row.append("\n")
            timeline.append(row)

        # Stats
        stats = Text()
        stats.append(f"\nTotal speakers: {len(speakers)} | ", style="dim")
        stats.append(f"Total segments: {len(self.segments)} | ", style="dim")
        avg_segment_duration = (self.total_duration_min * 60) / len(self.segments)
        stats.append(f"Avg segment: {avg_segment_duration:.1f}s", style="dim")
        timeline.append(stats)

        return timeline


class ConfidenceHeatmap(Container):
    """
    Visualize transcription confidence across the entire audio.

    Uses ASCII block characters to show confidence levels:
    █ = high (>0.9)
    ▓ = medium (0.7-0.9)
    ▒ = low (0.5-0.7)
    ░ = very low (<0.5)
    """

    DEFAULT_CSS = """
    ConfidenceHeatmap {
        height: 8;
        border: solid $accent;
        padding: 1;
    }

    ConfidenceHeatmap .heatmap-header {
        height: 1;
        background: $accent;
        color: $surface;
        text-style: bold;
    }

    ConfidenceHeatmap .heatmap-canvas {
        height: auto;
        padding: 1;
    }
    """

    def __init__(self, segment_confidences: list[float], **kwargs):
        super().__init__(**kwargs)
        self.segment_confidences = segment_confidences

    def compose(self) -> ComposeResult:
        """Compose the heatmap"""
        yield Static("CONFIDENCE HEATMAP", classes="heatmap-header")

        heatmap_viz = self._render_heatmap()
        yield Static(heatmap_viz, classes="heatmap-canvas")

    def _render_heatmap(self) -> Text:
        """
        Render ASCII heatmap of confidence scores.
        """
        heatmap = Text()

        # Legend
        legend = Text()
        legend.append("█", style="white")
        legend.append(" >0.9  ", style="dim")
        legend.append("▓", style="white")
        legend.append(" 0.7-0.9  ", style="dim")
        legend.append("▒", style="white")
        legend.append(" 0.5-0.7  ", style="dim")
        legend.append("░", style="white")
        legend.append(" <0.5\n\n", style="dim")
        heatmap.append(legend)

        # Render heatmap grid (10 segments per row)
        width = 60
        for i in range(0, len(self.segment_confidences), width):
            chunk = self.segment_confidences[i : i + width]
            row = Text()
            for conf in chunk:
                if conf >= 0.9:
                    row.append("█", style="green")
                elif conf >= 0.7:
                    row.append("▓", style="white")
                elif conf >= 0.5:
                    row.append("▒", style="yellow")
                else:
                    row.append("░", style="red")
            row.append("\n")
            heatmap.append(row)

        # Stats
        avg_conf = sum(self.segment_confidences) / len(self.segment_confidences)
        low_conf_count = sum(1 for c in self.segment_confidences if c < 0.7)
        stats = Text()
        stats.append(f"\nAverage confidence: {avg_conf:.3f} | ", style="dim")
        stats.append(
            f"Low confidence segments: {low_conf_count} ({low_conf_count/len(self.segment_confidences)*100:.1f}%)",
            style="dim",
        )
        heatmap.append(stats)

        return heatmap


class TranscriptViewer(Container):
    """
    Main transcript viewer with multiple visualization modes.

    Modes:
    1. Linear (traditional scrolling transcript)
    2. Timeline (speaker Gantt chart + segments)
    3. Heatmap (confidence visualization)
    4. Raw (JSON dump)
    """

    DEFAULT_CSS = """
    TranscriptViewer {
        height: 1fr;
        border: solid $accent;
    }

    TranscriptViewer .viewer-header {
        height: 3;
        background: $accent;
        color: $surface;
        padding: 1;
    }

    TranscriptViewer .viewer-content {
        height: 1fr;
    }
    """

    def __init__(
        self,
        title: str,
        segments: list[dict],
        total_duration_min: float,
        **kwargs,
    ):
        """
        Args:
            title: Podcast/episode title
            segments: List of {speaker, timestamp, text, confidence, start_time, end_time}
            total_duration_min: Total duration in minutes
        """
        super().__init__(**kwargs)
        self.title = title
        self.segments = segments
        self.total_duration_min = total_duration_min

    def compose(self) -> ComposeResult:
        """Compose the viewer"""
        # Header
        header = Text()
        header.append(f"TRANSCRIPT: {self.title}\n", style="bold white")
        header.append(
            f"Duration: {int(self.total_duration_min)}min | "
            f"Segments: {len(self.segments)} | "
            f"Speakers: {len(set(s['speaker'] for s in self.segments))}",
            style="dim",
        )
        yield Static(header, classes="viewer-header")

        # Content area with visualizations
        with ScrollableContainer(classes="viewer-content"):
            # 1. Speaker Timeline
            yield SpeakerTimeline(self.segments, self.total_duration_min)

            # 2. Confidence Heatmap
            confidences = [s["confidence"] for s in self.segments]
            yield ConfidenceHeatmap(confidences)

            # 3. Segments
            for seg in self.segments:
                yield TranscriptSegment(
                    speaker=seg["speaker"],
                    timestamp=seg["timestamp"],
                    text=seg["text"],
                    confidence=seg["confidence"],
                    duration_sec=seg.get("end_time", 0) - seg.get("start_time", 0),
                )
