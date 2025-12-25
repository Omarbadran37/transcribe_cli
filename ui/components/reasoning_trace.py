"""
Reasoning Trace Component

Glass-box transparency: Shows the AI's chain-of-thought, API calls,
and decision-making process in real-time.

This is the cornerstone of the brutalist interface - no hidden logic.
"""

from datetime import datetime
from textual.app import ComposeResult
from textual.widgets import Static, RichLog
from textual.containers import Container
from rich.text import Text


class ReasoningTrace(Container):
    """
    A live-updating panel that exposes the AI agent's reasoning process.

    Displays:
    - Timestamps for each reasoning step
    - Model outputs and confidence scores
    - API calls and responses
    - Decision points in the agentic workflow
    """

    DEFAULT_CSS = """
    ReasoningTrace {
        height: 12;
        border: solid $accent;
        background: $surface;
    }

    ReasoningTrace > RichLog {
        height: 1fr;
        background: $surface;
        color: $text;
        scrollbar-size: 1 1;
    }

    ReasoningTrace > .trace-header {
        height: 1;
        background: $accent;
        color: $text;
        content-align: center middle;
        text-style: bold;
    }
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.trace_log = RichLog(
            highlight=True,
            markup=True,
            wrap=True,
            auto_scroll=True,
        )

    def compose(self) -> ComposeResult:
        """Compose the reasoning trace widget"""
        yield Static("[ REASONING TRACE :: GLASS BOX MODE ]", classes="trace-header")
        yield self.trace_log

    def log_step(
        self,
        step: str,
        level: str = "info",
        confidence: float | None = None,
        metadata: dict | None = None,
    ):
        """
        Log a reasoning step with timestamp and optional metadata.

        Args:
            step: The reasoning step description
            level: Log level (info, warning, error, api_call)
            confidence: Optional confidence score (0.0-1.0)
            metadata: Optional metadata dictionary to expose
        """
        timestamp = datetime.now().strftime("%H:%M:%S")

        # Color coding based on level (minimal, monochrome-friendly)
        level_styles = {
            "info": "white",
            "warning": "yellow",
            "error": "red",
            "api_call": "cyan",
            "decision": "magenta",
        }
        style = level_styles.get(level, "white")

        # Build the log line
        line = Text()
        line.append(f"[{timestamp}] ", style="dim")
        line.append(step, style=style)

        # Add confidence if provided
        if confidence is not None:
            confidence_bar = self._render_confidence(confidence)
            line.append(f" {confidence_bar} ", style="dim")
            line.append(f"{confidence:.2f}", style=style)

        self.trace_log.write(line)

        # If metadata is provided, show it in collapsed form
        if metadata:
            meta_text = Text()
            meta_text.append("    └─ Metadata: ", style="dim")
            meta_text.append(str(metadata), style="dim italic")
            self.trace_log.write(meta_text)

    def log_api_call(self, service: str, endpoint: str, status_code: int | None = None):
        """
        Log an API call for transparency.

        Example:
            log_api_call("Gemini", "generateContent", 200)
        """
        if status_code:
            self.log_step(
                f"API → {service}.{endpoint} (HTTP {status_code})",
                level="api_call",
            )
        else:
            self.log_step(
                f"API → {service}.{endpoint} (pending...)",
                level="api_call",
            )

    def log_decision(self, decision: str, reason: str, confidence: float):
        """
        Log an agentic decision point.

        Example:
            log_decision(
                "Rendering SpeakerTimeline component",
                "Detected 3 speakers with high confidence",
                0.89
            )
        """
        self.log_step(
            f"DECISION: {decision}",
            level="decision",
            confidence=confidence,
        )
        self.log_step(f"  Reason: {reason}", level="info")

    def clear(self):
        """Clear the reasoning trace"""
        self.trace_log.clear()

    @staticmethod
    def _render_confidence(confidence: float) -> str:
        """
        Render confidence as ASCII bar (brutalist visualization)

        Args:
            confidence: Score from 0.0 to 1.0

        Returns:
            ASCII bar like "████░░░░░░" (10 chars total)
        """
        filled = int(confidence * 10)
        empty = 10 - filled
        return "█" * filled + "░" * empty


class UIContext:
    """
    Context object that captures reasoning steps and can be injected
    into existing tools for transparency.

    This wraps the existing Context class and adds UI-specific logging.
    """

    def __init__(self, reasoning_trace: ReasoningTrace | None = None):
        self.reasoning_trace = reasoning_trace
        self._steps = []

    def log(self, step: str, **kwargs):
        """Log a reasoning step"""
        self._steps.append({"step": step, "timestamp": datetime.now(), **kwargs})
        if self.reasoning_trace:
            self.reasoning_trace.log_step(step, **kwargs)

    def log_api_call(self, service: str, endpoint: str, status_code: int | None = None):
        """Log API call"""
        if self.reasoning_trace:
            self.reasoning_trace.log_api_call(service, endpoint, status_code)

    def log_decision(self, decision: str, reason: str, confidence: float):
        """Log agentic decision"""
        if self.reasoning_trace:
            self.reasoning_trace.log_decision(decision, reason, confidence)

    def get_trace(self) -> list:
        """Get all reasoning steps for export"""
        return self._steps

    def report_progress(self, message: str):
        """
        Compatibility method for existing tools.
        Maps to log() for UI context.
        """
        self.log(message, level="info")
