"""
Discovery Screen

The first stage of the user flow: finding podcasts to transcribe.

Features:
- Search by podcast name (Spotify + RSS)
- Browse recent episodes
- Transparent data source indicators
- Raw metadata inspection
"""

import asyncio
from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import Header, Footer, Input, Button, Static, ListView, ListItem
from textual.containers import Container, Horizontal, Vertical, ScrollableContainer
from textual.binding import Binding
from rich.text import Text
from rich.panel import Panel

from ..components.podcast_card import PodcastCard, EpisodeCard
from ..components.reasoning_trace import UIContext


class DiscoveryScreen(Screen):
    """
    Podcast discovery interface with brutalist transparency.
    """

    BINDINGS = [
        Binding("ctrl+r", "view_reasoning", "Reasoning Trace"),
        Binding("ctrl+d", "toggle_debug", "Debug Mode"),
        Binding("t", "switch_transcribe", "Transcribe Mode"),
        Binding("q", "quit", "Quit"),
    ]

    CSS = """
    DiscoveryScreen {
        layout: vertical;
    }

    DiscoveryScreen .search-container {
        height: 5;
        background: $surface;
        border: solid $accent;
        margin: 1 2;
        padding: 1;
    }

    DiscoveryScreen .search-input {
        width: 1fr;
    }

    DiscoveryScreen .search-button {
        width: 12;
        margin: 0 0 0 1;
    }

    DiscoveryScreen .results-container {
        height: 1fr;
        border: solid $accent;
        margin: 0 2 1 2;
        padding: 1;
    }

    DiscoveryScreen .results-header {
        height: 1;
        background: $accent;
        color: $surface;
        padding: 0 1;
        text-style: bold;
    }

    DiscoveryScreen .results-scroll {
        height: 1fr;
    }

    DiscoveryScreen .no-results {
        height: 1fr;
        content-align: center middle;
        color: $text-muted;
    }
    """

    def __init__(self, ui_context: UIContext):
        super().__init__()
        self.ui_context = ui_context
        self.search_results = []
        self.selected_podcast = None

    def compose(self) -> ComposeResult:
        """Compose the discovery screen"""
        yield Header()

        # Mode indicator
        mode_text = Text()
        mode_text.append("MODE: ", style="dim")
        mode_text.append("DISCOVERY", style="bold white")
        mode_text.append(" | Find podcasts to transcribe", style="dim")
        yield Static(mode_text, id="mode-indicator")

        # Search bar
        with Container(classes="search-container"):
            with Horizontal():
                yield Input(
                    placeholder="Enter podcast name (e.g., 'lex fridman podcast')",
                    id="search-input",
                    classes="search-input",
                )
                yield Button("Search", id="search-button", classes="search-button", variant="primary")

        # Results container
        with Container(classes="results-container"):
            yield Static("SEARCH RESULTS", classes="results-header")
            with ScrollableContainer(classes="results-scroll", id="results-scroll"):
                yield Static(
                    "Enter a podcast name to search.\n\n"
                    "Data sources:\n"
                    "  • Spotify API (proprietary, comprehensive)\n"
                    "  • RSS directories (open, federated)\n\n"
                    "All API calls will be logged in the reasoning trace.",
                    classes="no-results",
                    id="no-results",
                )

        yield Footer()

    def on_mount(self) -> None:
        """Initialize the screen"""
        self.ui_context.log("Discovery screen mounted", level="info")
        self.ui_context.log(
            "Available actions: Search podcasts, view raw metadata, browse episodes",
            level="info",
        )

    async def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses"""
        button_id = event.button.id

        if button_id == "search-button":
            await self.perform_search()
        elif button_id and button_id.startswith("browse_"):
            await self.browse_episodes(button_id)
        elif button_id and button_id.startswith("raw_"):
            await self.show_raw_data(button_id)
        elif button_id and button_id.startswith("transcribe_"):
            await self.start_transcription(button_id)

    async def on_input_submitted(self, event: Input.Submitted) -> None:
        """Handle Enter key in search input"""
        if event.input.id == "search-input":
            await self.perform_search()

    async def perform_search(self) -> None:
        """
        Execute podcast search with transparent reasoning.
        """
        search_input = self.query_one("#search-input", Input)
        query = search_input.value.strip()

        if not query:
            self.ui_context.log("Empty search query ignored", level="warning")
            return

        # Clear previous results
        results_scroll = self.query_one("#results-scroll", ScrollableContainer)
        await results_scroll.remove_children()

        # Log the search start
        self.ui_context.log(f'User query: "{query}"', level="info")

        # Show loading state
        loading_text = Static("Searching... (Spotify API + RSS directories)", id="loading")
        await results_scroll.mount(loading_text)

        try:
            # Import the search tool
            from tools.podcast_rss import find_podcast_rss

            # Execute search with UI context
            self.ui_context.log_api_call("Spotify", "search/show", None)
            self.ui_context.log("Searching RSS directories...", level="info")

            # Call the existing tool
            result = await find_podcast_rss(query, context=self.ui_context)

            # Parse results
            if result.startswith("Error:"):
                self.ui_context.log(f"Search failed: {result}", level="error")
                await results_scroll.remove_children()
                await results_scroll.mount(
                    Static(f"Search failed:\n{result}", classes="error")
                )
                return

            # Parse the markdown result (brutalist: show we're parsing)
            self.ui_context.log(
                "Parsing search results from markdown output",
                level="info",
            )

            # For now, show raw results (we'll parse properly in next iteration)
            # This is intentionally brutalist: show the raw data first
            await results_scroll.remove_children()

            # Create a mock podcast card (we'll integrate real parsing next)
            # For demonstration, create from the result
            if "spotify.com" in result.lower() or "rss" in result.lower():
                self.ui_context.log(
                    "Found podcast results, rendering cards",
                    level="info",
                    confidence=0.85,
                )

                # Mock podcast card for demonstration
                podcast_card = PodcastCard(
                    title=query.title(),
                    author="Unknown",
                    rss_url="https://example.com/feed.xml",
                    episode_count=None,
                    last_updated=None,
                    data_source="rss",
                    confidence=0.85,
                    raw_data={"raw_result": result},
                )
                await results_scroll.mount(podcast_card)

                # Also show the raw result for transparency
                raw_result = Static(
                    f"\n[ RAW TOOL OUTPUT ]\n{result}",
                    classes="metadata-exposed",
                )
                await results_scroll.mount(raw_result)

            else:
                await results_scroll.mount(
                    Static("No results found.", classes="no-results")
                )

        except Exception as e:
            self.ui_context.log(f"Search error: {str(e)}", level="error")
            await results_scroll.remove_children()
            await results_scroll.mount(
                Static(
                    f"Error during search:\n{str(e)}\n\n"
                    f"This error is exposed for transparency.\n"
                    f"Check the reasoning trace for details.",
                    classes="error",
                )
            )

    async def browse_episodes(self, button_id: str) -> None:
        """Browse episodes for a selected podcast"""
        self.ui_context.log("Episode browsing not yet implemented", level="warning")
        self.ui_context.log(
            "Next: Integrate podcast_parse tool to fetch episode list",
            level="info",
        )

    async def show_raw_data(self, button_id: str) -> None:
        """Show raw JSON data (brutalist escape hatch)"""
        self.ui_context.log("Raw data view not yet implemented", level="warning")
        self.ui_context.log(
            "Next: Display full JSON dump of podcast metadata",
            level="info",
        )

    async def start_transcription(self, button_id: str) -> None:
        """Start transcription for selected episode"""
        self.ui_context.log("Direct transcription not yet implemented", level="warning")
        self.ui_context.log(
            "Next: Switch to Transcribe screen with episode pre-selected",
            level="info",
        )

    def action_view_reasoning(self) -> None:
        """Toggle reasoning trace visibility"""
        self.ui_context.log("Reasoning trace toggle requested", level="info")

    def action_toggle_debug(self) -> None:
        """Toggle debug mode (show all API payloads)"""
        self.ui_context.log("Debug mode toggle not yet implemented", level="warning")

    def action_switch_transcribe(self) -> None:
        """Switch to Transcribe mode"""
        self.ui_context.log("Switching to Transcribe mode", level="info")
        self.app.push_screen("transcribe")

    def action_quit(self) -> None:
        """Quit the application"""
        self.ui_context.log("User requested quit", level="info")
        self.app.exit()
