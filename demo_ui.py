#!/usr/bin/env python3
"""
Demo script for the Brutalist Transcription UI

This demonstrates the UI features with mock data (no API calls required).
"""

from textual.app import App
from textual.widgets import Header, Footer, Static
from textual.containers import Container, ScrollableContainer
from rich.text import Text

from ui.components import (
    ReasoningTrace,
    UIContext,
    PodcastCard,
    EpisodeCard,
    TranscriptViewer,
    SpeakerTimeline,
    ConfidenceHeatmap,
)


class DemoApp(App):
    """Demo app showcasing brutalist components"""

    TITLE = "Brutalist UI Demo :: Component Showcase"
    CSS_PATH = "ui/styles/brutalist.tcss"

    def compose(self):
        yield Header()

        with ScrollableContainer():
            # Title
            title = Text()
            title.append("BRUTALIST TRANSCRIPTION UI - COMPONENT DEMO\n", style="bold white")
            title.append("Showcasing glass-box transparency and dynamic visualizations\n\n", style="dim")
            yield Static(title)

            # Demo 1: Reasoning Trace
            yield Static("[ COMPONENT 1: REASONING TRACE ]", style="bold white")
            reasoning_trace = ReasoningTrace()
            ui_context = UIContext(reasoning_trace=reasoning_trace)

            # Add some demo reasoning steps
            ui_context.log("Demo application initialized", level="info")
            ui_context.log_api_call("Gemini", "transcribe", 200)
            ui_context.log_decision(
                "Rendering SpeakerTimeline component",
                "Detected 3 speakers with high confidence",
                0.89,
            )
            ui_context.log("Processing completed successfully", level="info", confidence=0.95)
            yield reasoning_trace
            yield Static("\n")

            # Demo 2: Podcast Cards
            yield Static("[ COMPONENT 2: PODCAST CARD ]", style="bold white")
            demo_podcast = PodcastCard(
                title="The Brutalist Tech Podcast",
                author="Jane Doe & AI Assistant",
                rss_url="https://example.com/brutalist/feed.xml",
                episode_count=42,
                last_updated="2025-12-24",
                data_source="spotify",
                confidence=0.92,
            )
            yield demo_podcast
            yield Static("\n")

            # Demo 3: Episode Card
            yield Static("[ COMPONENT 3: EPISODE CARD ]", style="bold white")
            demo_episode = EpisodeCard(
                title="Episode 001: The Last Mile of Intelligence",
                duration_minutes=87,
                publish_date="2025-12-20",
                audio_url="https://example.com/audio/ep001.mp3",
                file_size_mb=125.4,
            )
            yield demo_episode
            yield Static("\n")

            # Demo 4: Speaker Timeline
            yield Static("[ COMPONENT 4: SPEAKER TIMELINE ]", style="bold white")
            demo_segments = [
                {"speaker": "Speaker A", "start_time": 0, "end_time": 600, "confidence": 0.95},
                {"speaker": "Speaker B", "start_time": 600, "end_time": 1200, "confidence": 0.88},
                {"speaker": "Speaker A", "start_time": 1200, "end_time": 1500, "confidence": 0.92},
                {"speaker": "Speaker C", "start_time": 1500, "end_time": 2400, "confidence": 0.78},
                {"speaker": "Speaker B", "start_time": 2400, "end_time": 3000, "confidence": 0.85},
                {"speaker": "Speaker A", "start_time": 3000, "end_time": 3600, "confidence": 0.91},
            ]
            demo_timeline = SpeakerTimeline(demo_segments, total_duration_min=60)
            yield demo_timeline
            yield Static("\n")

            # Demo 5: Confidence Heatmap
            yield Static("[ COMPONENT 5: CONFIDENCE HEATMAP ]", style="bold white")
            import random
            random.seed(42)
            # Generate mock confidence scores (some low to show brutalist honesty)
            demo_confidences = [
                random.uniform(0.85, 0.98) if i % 7 != 0 else random.uniform(0.4, 0.7)
                for i in range(120)
            ]
            demo_heatmap = ConfidenceHeatmap(demo_confidences)
            yield demo_heatmap
            yield Static("\n")

            # Demo 6: Full Transcript Viewer
            yield Static("[ COMPONENT 6: TRANSCRIPT VIEWER ]", style="bold white")
            demo_transcript_segments = [
                {
                    "speaker": "Speaker A",
                    "timestamp": "00:00:00",
                    "text": "Welcome to the Brutalist Tech Podcast. Today we're discussing the last mile problem in AI interfaces.",
                    "confidence": 0.95,
                    "start_time": 0,
                    "end_time": 8,
                },
                {
                    "speaker": "Speaker B",
                    "timestamp": "00:00:08",
                    "text": "Thanks for having me. The key issue is that we've solved data generation, but not data delivery.",
                    "confidence": 0.88,
                    "start_time": 8,
                    "end_time": 15,
                },
                {
                    "speaker": "Speaker A",
                    "timestamp": "00:00:15",
                    "text": "Exactly. Let's talk about Google's A2UI protocol and how it addresses this.",
                    "confidence": 0.92,
                    "start_time": 15,
                    "end_time": 21,
                },
                {
                    "speaker": "Speaker C",
                    "timestamp": "00:00:21",
                    "text": "A2UI treats the interface as declarative data, not code. This is a fundamental shift.",
                    "confidence": 0.78,  # Intentionally lower confidence
                    "start_time": 21,
                    "end_time": 28,
                },
                {
                    "speaker": "Speaker B",
                    "timestamp": "00:00:28",
                    "text": "And brutalist design ensures we never hide that uncertainty from the user.",
                    "confidence": 0.85,
                    "start_time": 28,
                    "end_time": 34,
                },
            ]
            demo_viewer = TranscriptViewer(
                title="The Last Mile of Intelligence - Episode 001",
                segments=demo_transcript_segments,
                total_duration_min=0.6,  # 34 seconds = 0.57 minutes
            )
            yield demo_viewer

        yield Footer()


if __name__ == "__main__":
    app = DemoApp()
    app.run()
