"""
Podcast Card Component

Brutalist display of podcast metadata with transparent data source indicators.
"""

from textual.app import ComposeResult
from textual.widgets import Static, Button
from textual.containers import Container, Horizontal, Vertical
from rich.table import Table
from rich.text import Text


class PodcastCard(Container):
    """
    A brutalist podcast card that exposes all metadata and data sources.

    Key features:
    - Shows raw RSS URL
    - Indicates data source (Spotify API vs RSS discovery)
    - Exposes last updated timestamp
    - Provides "View Raw JSON" escape hatch
    """

    DEFAULT_CSS = """
    PodcastCard {
        height: auto;
        border: solid white;
        background: $surface;
        margin: 1 0;
        padding: 1 2;
    }

    PodcastCard .card-header {
        height: auto;
        text-style: bold;
    }

    PodcastCard .card-metadata {
        height: auto;
        color: $text-muted;
        margin: 1 0 0 2;
    }

    PodcastCard .card-actions {
        height: 3;
        align: center middle;
        margin: 1 0 0 0;
    }

    PodcastCard Button {
        margin: 0 1;
    }
    """

    def __init__(
        self,
        title: str,
        author: str | None,
        rss_url: str,
        episode_count: int | None,
        last_updated: str | None,
        data_source: str,
        confidence: float | None = None,
        raw_data: dict | None = None,
        **kwargs,
    ):
        super().__init__(**kwargs)
        self.title = title
        self.author = author
        self.rss_url = rss_url
        self.episode_count = episode_count
        self.last_updated = last_updated
        self.data_source = data_source
        self.confidence = confidence
        self.raw_data = raw_data or {}

    def compose(self) -> ComposeResult:
        """Compose the podcast card"""
        # Header with title
        header_text = Text()
        header_text.append(f"▐ {self.title}", style="bold white")
        if self.confidence is not None:
            # Brutalist confidence indicator
            header_text.append(f" [{self._render_confidence()}]", style="dim")

        yield Static(header_text, classes="card-header")

        # Metadata table (brutalist grid)
        metadata_table = Table.grid(padding=(0, 2))
        metadata_table.add_column(style="dim", justify="right")
        metadata_table.add_column()

        if self.author:
            metadata_table.add_row("Author:", self.author)

        metadata_table.add_row("Source:", self._render_source())

        if self.episode_count is not None:
            metadata_table.add_row("Episodes:", str(self.episode_count))

        if self.last_updated:
            metadata_table.add_row("Updated:", self.last_updated)

        metadata_table.add_row("RSS:", self.rss_url)

        yield Static(metadata_table, classes="card-metadata")

        # Action buttons
        with Horizontal(classes="card-actions"):
            yield Button("Browse Episodes", id=f"browse_{id(self)}", variant="primary")
            yield Button("View Raw JSON", id=f"raw_{id(self)}", variant="default")

    def _render_confidence(self) -> str:
        """Render confidence as ASCII"""
        if self.confidence is None:
            return "━━━━━━━━━━"
        filled = int(self.confidence * 10)
        empty = 10 - filled
        return "█" * filled + "░" * empty

    def _render_source(self) -> str:
        """Render data source with transparency"""
        source_map = {
            "spotify": "Spotify API (proprietary)",
            "rss": "RSS Discovery (open)",
            "manual": "Manual input",
        }
        return source_map.get(self.data_source.lower(), self.data_source)


class EpisodeCard(Container):
    """
    Individual episode card with download estimate and file metadata.
    """

    DEFAULT_CSS = """
    EpisodeCard {
        height: auto;
        border: solid $accent-lighten-2;
        background: $surface;
        margin: 1 0;
        padding: 1 2;
    }

    EpisodeCard .episode-title {
        height: auto;
        text-style: bold;
    }

    EpisodeCard .episode-metadata {
        height: auto;
        color: $text-muted;
        margin: 0 0 0 2;
    }

    EpisodeCard .episode-actions {
        height: 3;
        align: center middle;
    }
    """

    def __init__(
        self,
        title: str,
        duration_minutes: int | None,
        publish_date: str,
        audio_url: str,
        file_size_mb: float | None = None,
        **kwargs,
    ):
        super().__init__(**kwargs)
        self.title = title
        self.duration_minutes = duration_minutes
        self.publish_date = publish_date
        self.audio_url = audio_url
        self.file_size_mb = file_size_mb

    def compose(self) -> ComposeResult:
        """Compose the episode card"""
        # Title
        yield Static(f"◆ {self.title}", classes="episode-title")

        # Metadata grid
        metadata_table = Table.grid(padding=(0, 2))
        metadata_table.add_column(style="dim", justify="right")
        metadata_table.add_column()

        metadata_table.add_row("Published:", self.publish_date)

        if self.duration_minutes:
            metadata_table.add_row("Duration:", f"{self.duration_minutes} min")
            # Brutalist cost estimate (transparent pricing)
            estimated_cost = self._estimate_cost(self.duration_minutes)
            metadata_table.add_row("Est. Cost:", f"${estimated_cost:.3f}")

        if self.file_size_mb:
            metadata_table.add_row("File Size:", f"{self.file_size_mb:.1f} MB")
            # Download time estimate (brutalist honesty)
            download_time = self._estimate_download(self.file_size_mb)
            metadata_table.add_row("Download ~:", download_time)

        metadata_table.add_row("Audio URL:", self.audio_url[:60] + "...")

        yield Static(metadata_table, classes="episode-metadata")

        # Actions
        with Horizontal(classes="episode-actions"):
            yield Button("Transcribe", id=f"transcribe_{id(self)}", variant="success")
            yield Button("Preview", id=f"preview_{id(self)}", variant="default")

    @staticmethod
    def _estimate_cost(duration_minutes: int) -> float:
        """
        Transparent cost estimation for Gemini transcription.

        Based on Gemini pricing (as of 2025):
        - ~$0.02 per minute for audio input
        """
        return duration_minutes * 0.02

    @staticmethod
    def _estimate_download(file_size_mb: float) -> str:
        """
        Brutalist download time estimate (assumes 10 Mbps connection).
        """
        # 10 Mbps = 1.25 MB/s
        seconds = file_size_mb / 1.25
        if seconds < 60:
            return f"{int(seconds)}s"
        else:
            return f"{int(seconds / 60)}m {int(seconds % 60)}s"
