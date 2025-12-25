# Dynamic Brutalist Transcription UI - Architecture Document

## Philosophy: "Glass Box" Transparency

This UI embodies brutalist design principles applied to AI-powered transcription:

1. **Truth to Data** - Never hide uncertainty or model confidence
2. **Exposed Mechanisms** - Show reasoning traces, API calls, processing steps
3. **No Decoration** - Minimal styling, focus on information density
4. **User Agency** - Always provide escape hatches ("View Raw JSON")

## User Flow

```
┌─────────────────────────────────────────────────────────────┐
│ 1. DISCOVER                                                 │
│    └─> Search podcast by name (Spotify/RSS)                │
│    └─> Browse recent episodes                              │
│    └─> View metadata (duration, file size, speakers est.)  │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│ 2. TRANSCRIBE                                               │
│    └─> Real-time progress (bytes uploaded, chunks processed)│
│    └─> Model reasoning exposed ("Detected 3 speakers...")  │
│    └─> Cost estimate visible ($0.02/min)                   │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│ 3. INTERACT                                                 │
│    └─> Multi-view transcript:                              │
│        • Speaker Timeline (ASCII Gantt chart)              │
│        • Confidence Heatmap (grayscale intensity)          │
│        • Topic Segments (auto-detected)                    │
│        • Raw Text (always accessible)                      │
│    └─> Query interface: "Show me where they argued"       │
│    └─> Export options (Markdown, JSON, subtitles)         │
└─────────────────────────────────────────────────────────────┘
```

## Component Catalog (Whitelisted UI Elements)

### Core Components

```python
COMPONENT_CATALOG = {
    # Discovery Phase
    "PodcastSearchResults": {
        "fields": ["title", "author", "rss_url", "last_updated"],
        "actions": ["select", "preview_episodes"],
        "transparency": "show_api_source"  # Spotify vs RSS
    },

    "EpisodeCard": {
        "fields": ["title", "duration", "publish_date", "audio_url", "file_size_mb"],
        "actions": ["transcribe", "view_raw_rss"],
        "transparency": "show_download_estimate"
    },

    # Transcription Phase
    "TranscriptionProgress": {
        "fields": ["status", "progress_pct", "bytes_uploaded", "chunks_processed", "estimated_cost"],
        "actions": ["cancel"],
        "transparency": "show_api_calls"  # Display actual Gemini API requests
    },

    "ReasoningTrace": {
        "fields": ["timestamp", "step", "model_output", "confidence"],
        "actions": ["expand", "copy"],
        "transparency": "always_visible"  # Core brutalist feature
    },

    # Interaction Phase
    "TranscriptSegment": {
        "fields": ["speaker", "timestamp", "text", "confidence_score", "duration_sec"],
        "actions": ["jump_to_audio", "edit", "flag_error"],
        "transparency": "show_confidence_color"  # Grayscale opacity
    },

    "SpeakerTimeline": {
        "fields": ["speakers", "segments", "total_duration"],
        "render": "ascii_gantt",  # Pure ASCII art
        "actions": ["click_segment", "filter_speaker"],
        "transparency": "show_diarization_uncertainty"
    },

    "TopicCluster": {
        "fields": ["topic_name", "segment_ids", "embedding_distance"],
        "render": "tree_view",
        "actions": ["jump_to_segment", "view_embedding"],
        "transparency": "show_clustering_algorithm"
    },

    "ConfidenceHeatmap": {
        "fields": ["segment_confidences"],
        "render": "ascii_heatmap",  # █▓▒░ characters for confidence levels
        "actions": ["filter_low_confidence"],
        "transparency": "show_threshold_settings"
    }
}
```

## Dynamic UI State Machine

The UI adapts based on content analysis:

```python
def determine_ui_layout(transcript_metadata):
    """
    Agentic decision: UI structure adapts to content
    """
    num_speakers = transcript_metadata["speaker_count"]
    duration_min = transcript_metadata["duration_minutes"]
    has_music = transcript_metadata["has_background_music"]

    layout = {
        "primary_view": None,
        "secondary_panels": [],
        "warnings": []
    }

    # Decision tree for layout generation
    if num_speakers == 1:
        layout["primary_view"] = "SimpleTranscript"
        layout["secondary_panels"] = ["Timestamps"]

    elif 2 <= num_speakers <= 5:
        layout["primary_view"] = "SpeakerTimeline"
        layout["secondary_panels"] = ["TranscriptSegments", "SpeakerStats"]

    elif num_speakers > 5:
        layout["primary_view"] = "ChaosIndicator"  # Visual warning
        layout["secondary_panels"] = ["ClusteredSpeakers", "TranscriptSegments"]
        layout["warnings"].append("High speaker count may reduce diarization accuracy")

    # Duration-based adaptations
    if duration_min > 120:
        layout["secondary_panels"].append("TopicSegmentation")
        layout["warnings"].append("Long episode: Auto-generating chapter markers")

    # Background noise adaptations
    if has_music:
        layout["warnings"].append("Background music detected: Confidence scores may be lower")
        layout["secondary_panels"].append("ConfidenceHeatmap")

    return layout
```

## Glass Box Transparency Features

### 1. Reasoning Traces (Always Visible)
```
┌─ GEMINI REASONING ────────────────────────────────────────┐
│ [00:02] Analyzing audio...                                │
│ [00:03] Detected 2 distinct voice patterns (confidence: 0.89) │
│ [00:04] Speaker A: Male voice, 140-160 Hz fundamental    │
│ [00:05] Speaker B: Female voice, 220-240 Hz fundamental  │
│ [00:06] Processing 47 speaker transitions...             │
│ [00:12] Transcription complete. 3,847 words detected.    │
└───────────────────────────────────────────────────────────┘
```

### 2. Confidence Visualization
```
Speaker A [00:00:00]: Welcome to the podcast █████████ 0.95
Speaker B [00:00:03]: Thanks for having me ███████░░ 0.78
Speaker A [00:00:05]: Let's talk about AI ██████░░░ 0.73
                                           ↑
                                    (Low confidence:
                                     possible crosstalk)
```

### 3. Data Inspection (Keyboard Shortcuts)
- `Ctrl+R` - View Raw JSON of current segment
- `Ctrl+E` - Export reasoning trace
- `Ctrl+D` - Dump full model metadata
- `Ctrl+S` - Show API call logs

## TUI Layout (Textual Framework)

```
╔══════════════════════════════════════════════════════════════════╗
║ TRANSCRIBE_CLI :: Brutalist Interface                    [? Help]║
╠══════════════════════════════════════════════════════════════════╣
║ MODE: Discovery                                                  ║
╠══════════════════════════════════════════════════════════════════╣
║                                                                  ║
║  Search: [lex fridman podcast                        ] [Search] ║
║                                                                  ║
║  Results (2 found):                                              ║
║  ┌────────────────────────────────────────────────────────────┐ ║
║  │ [1] Lex Fridman Podcast                                    │ ║
║  │     Source: Spotify API                                    │ ║
║  │     Episodes: 412 | Last Updated: 2025-12-24               │ ║
║  │     RSS: https://lexfridman.com/feed/podcast/              │ ║
║  │     [Browse Episodes] [View Raw JSON]                      │ ║
║  └────────────────────────────────────────────────────────────┘ ║
║  ┌────────────────────────────────────────────────────────────┐ ║
║  │ [2] Lex Clips                                              │ ║
║  │     Source: RSS Discovery                                  │ ║
║  │     Episodes: 89 | Last Updated: 2025-12-20                │ ║
║  │     [Browse Episodes]                                      │ ║
║  └────────────────────────────────────────────────────────────┘ ║
║                                                                  ║
╠══════════════════════════════════════════════════════════════════╣
║ [D]iscover | [T]ranscribe | [I]nteract | [Q]uit                 ║
╚══════════════════════════════════════════════════════════════════╝

REASONING TRACE:
[12:45:23] User query: "lex fridman podcast"
[12:45:24] Searching Spotify API...
[12:45:25] Found 1 result (confidence: 0.98)
[12:45:25] Searching RSS directories...
[12:45:26] Found 1 additional result (confidence: 0.76)
[12:45:26] Total results: 2
```

## Technical Stack

### Core Framework
- **Textual** (0.48+) - Modern Python TUI framework
  - Reactive programming model
  - CSS-like styling (minimal, monochrome)
  - Rich text rendering
  - Async-native (compatible with existing codebase)

### Visualization
- **Rich** (for ASCII charts and formatting)
- **plotext** (terminal-based plotting for speaker timelines)

### State Management
- **Pydantic models** (already in codebase)
- **Reactive data bindings** (Textual's reactive system)

## Integration with Existing Codebase

The TUI wraps existing tools without modification:

```python
# ui/app.py
from textual.app import App
from tools.podcast_rss import find_podcast_rss
from tools.podcast_transcribe import transcribe_podcast

class TranscribeApp(App):
    async def on_search_submit(self, query: str):
        # Wrap existing tool
        results = await find_podcast_rss(query, context=self.ui_context)

        # Render with Component Catalog
        self.render_component("PodcastSearchResults", data=results)

        # Show reasoning trace
        self.reasoning_panel.update(self.ui_context.get_trace())
```

## MCP Server Integration (Future Phase)

The TUI can expose an MCP server for agent orchestration:

```python
# mcp_server/transcribe_server.py
from mcp import Server

server = Server("transcribe-cli")

@server.tool()
async def analyze_speakers(transcript_id: str) -> dict:
    """
    Returns speaker statistics and A2UI-compatible visualization data
    """
    stats = calculate_speaker_stats(transcript_id)

    # Return A2UI-like JSON
    return {
        "speakers": stats,
        "ui_hint": {
            "component": "SpeakerTimeline",
            "layout": "gantt"
        }
    }
```

## Success Metrics

1. **Transparency Score**: Can user answer "How did the AI make this decision?" for every UI element?
2. **Interaction Efficiency**: Time to find specific information (vs. Ctrl+F in text file)
3. **Cognitive Load**: Reduced need to "mentally parse" transcript structure
4. **Trust**: User confidence in transcription accuracy through exposed uncertainty

## Implementation Phases

### Phase 1: Core TUI (Days 1-2)
- Basic Textual app with Discovery/Transcribe/Interact modes
- Integration with existing CLI tools
- Reasoning trace panel
- Raw data inspection (Ctrl+R)

### Phase 2: Dynamic Layouts (Days 3-4)
- Agentic UI state machine
- Speaker timeline visualization
- Confidence heatmaps
- Topic segmentation UI

### Phase 3: Polish & Documentation (Day 5)
- Keyboard shortcuts
- Error handling with transparency
- User guide
- Video demo

## Files to Create

```
transcribe_cli/
├── ui/
│   ├── __init__.py
│   ├── app.py              # Main Textual application
│   ├── components/
│   │   ├── __init__.py
│   │   ├── podcast_card.py
│   │   ├── transcript_viewer.py
│   │   ├── speaker_timeline.py
│   │   ├── reasoning_trace.py
│   │   └── confidence_heatmap.py
│   ├── screens/
│   │   ├── __init__.py
│   │   ├── discovery.py
│   │   ├── transcribe.py
│   │   └── interact.py
│   └── styles/
│       └── brutalist.tcss   # Textual CSS (minimal)
├── requirements-ui.txt
└── run_ui.py               # Entry point for UI mode
```

---

**Next Steps**: Implement Phase 1 - Core TUI with Discovery screen and Reasoning Trace panel.
