"""
Main Brutalist Transcription UI Application

A glass-box interface for podcast transcription powered by agentic UI principles.

Key Features:
- Real-time reasoning trace visibility
- Transparent API call logging
- Dynamic UI adaptation based on content
- Minimal, brutalist design aesthetic
"""

from textual.app import App
from textual.widgets import Footer, Header
from textual.binding import Binding
from textual.containers import Container, Horizontal

from .screens.discovery import DiscoveryScreen
from .components.reasoning_trace import ReasoningTrace, UIContext


class TranscribeApp(App):
    """
    The main brutalist transcription application.

    Architecture:
    - Left/Top: Primary workspace (Discovery/Transcribe/Interact screens)
    - Bottom: Reasoning Trace (always visible - glass box principle)
    """

    TITLE = "TRANSCRIBE_CLI :: Brutalist Interface"
    SUB_TITLE = "AI-Powered Podcast Transcription with Radical Transparency"

    CSS_PATH = "styles/brutalist.tcss"

    BINDINGS = [
        Binding("ctrl+c", "quit", "Quit"),
        Binding("ctrl+t", "toggle_trace", "Toggle Trace"),
        Binding("d", "mode_discovery", "Discovery"),
        Binding("t", "mode_transcribe", "Transcribe"),
        Binding("i", "mode_interact", "Interact"),
        Binding("?", "help", "Help"),
    ]

    def __init__(self):
        super().__init__()
        self.reasoning_trace = None
        self.ui_context = None

    def compose(self):
        """Compose the main UI layout"""
        # Create reasoning trace component
        self.reasoning_trace = ReasoningTrace()
        self.ui_context = UIContext(reasoning_trace=self.reasoning_trace)

        # Main layout: screen above, reasoning trace below
        yield Header(show_clock=True)
        yield Container(id="main-content")
        yield self.reasoning_trace
        yield Footer()

    async def on_mount(self) -> None:
        """Initialize the application"""
        self.ui_context.log("Transcribe CLI Brutalist UI initialized", level="info")
        self.ui_context.log(
            "Design philosophy: Glass-box transparency, no hidden logic",
            level="info",
        )

        # Push the discovery screen as the starting screen
        self.ui_context.log("Entering Discovery mode", level="info")
        discovery_screen = DiscoveryScreen(ui_context=self.ui_context)
        await self.push_screen(discovery_screen)

    def action_toggle_trace(self) -> None:
        """Toggle reasoning trace visibility"""
        if self.reasoning_trace.display:
            self.reasoning_trace.display = False
            self.ui_context.log("Reasoning trace hidden (press Ctrl+T to show)", level="info")
        else:
            self.reasoning_trace.display = True
            self.ui_context.log("Reasoning trace visible", level="info")

    def action_mode_discovery(self) -> None:
        """Switch to Discovery mode"""
        self.ui_context.log("Switching to Discovery mode", level="info")
        # TODO: Implement mode switching

    def action_mode_transcribe(self) -> None:
        """Switch to Transcribe mode"""
        self.ui_context.log("Transcribe mode not yet implemented", level="warning")

    def action_mode_interact(self) -> None:
        """Switch to Interact mode"""
        self.ui_context.log("Interact mode not yet implemented", level="warning")

    def action_help(self) -> None:
        """Show help screen"""
        help_text = """
        TRANSCRIBE_CLI BRUTALIST UI
        ===========================

        PHILOSOPHY:
          "Glass Box" Design - All AI reasoning, API calls, and data
          structures are exposed for transparency. No hidden logic.

        KEYBOARD SHORTCUTS:
          d          - Discovery mode (find podcasts)
          t          - Transcribe mode (process audio)
          i          - Interact mode (explore transcripts)
          Ctrl+T     - Toggle reasoning trace
          Ctrl+R     - Export reasoning trace
          Ctrl+D     - Debug mode (show raw API payloads)
          ?          - This help screen
          Ctrl+C/q   - Quit

        USER FLOW:
          1. DISCOVER: Search for podcasts (Spotify + RSS)
          2. TRANSCRIBE: Process audio with Gemini API
          3. INTERACT: Explore transcripts with dynamic visualizations

        BRUTALIST FEATURES:
          • Confidence indicators on all AI outputs
          • Transparent data source labels
          • Raw JSON inspection ("View Raw" buttons)
          • Real-time reasoning traces
          • Cost estimates for API calls
          • No hidden abstractions

        Press ESC to close this help.
        """
        self.ui_context.log("Help screen displayed", level="info")
        # TODO: Implement modal help screen


def run():
    """Entry point for the UI application"""
    app = TranscribeApp()
    app.run()


if __name__ == "__main__":
    run()
