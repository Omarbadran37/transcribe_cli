# Brutalist Transcription UI - User Guide

## Overview

This is a **glass-box** terminal user interface (TUI) for podcast transcription, built on brutalist design principles. Unlike traditional UIs that hide complexity, this interface **exposes** AI reasoning, model confidence, and data structures for radical transparency.

## Installation

1. **Install base dependencies** (if not already installed):
   ```bash
   pip install -r requirements.txt
   ```

2. **Install UI dependencies**:
   ```bash
   pip install -r requirements-ui.txt
   ```

3. **Set up API keys**:
   ```bash
   export GOOGLE_API_KEY="your_gemini_api_key"
   export SPOTIFY_CLIENT_ID="your_spotify_id"  # Optional
   export SPOTIFY_CLIENT_SECRET="your_spotify_secret"  # Optional
   ```

## Running the UI

```bash
python run_ui.py
```

Or make it executable:
```bash
chmod +x run_ui.py
./run_ui.py
```

## User Flow

### 1. **DISCOVER** - Find Podcasts

The discovery screen lets you search for podcasts using multiple data sources:

- **Spotify API** (proprietary, comprehensive catalog)
- **RSS Directories** (open, federated)

**Features:**
- Transparent data source indicators
- Raw metadata inspection via "View Raw JSON" buttons
- Confidence scores for search results
- API call logging in the reasoning trace

**How to use:**
1. Enter a podcast name in the search box
2. Press `Enter` or click "Search"
3. Browse results (each shows source, episode count, RSS URL)
4. Click "Browse Episodes" to see episode list
5. Click "View Raw JSON" to inspect raw API responses

### 2. **TRANSCRIBE** - Process Audio

*Coming soon - next phase of implementation*

This mode will:
- Show real-time transcription progress
- Display estimated costs (Gemini API pricing)
- Expose model reasoning ("Detected 3 speakers...")
- Provide transparent error messages

### 3. **INTERACT** - Explore Transcripts

The interact screen provides multiple visualizations of transcribed audio:

#### **Speaker Timeline (ASCII Gantt Chart)**
```
Time:     0min ──────────── 30min ──────────── 60min
Speaker A ███████████░░░░░░░░░░░░░░░░░░░░░░░░░░
Speaker B ░░░░░░░░░░░███████████████░░░░░░░░░░░
Speaker C ░░░░░░░░░░░░░░░░░░░░░░░░░░███████████
```

- Shows who spoke when
- Confidence indicated by █ (high) vs ▓ (lower)
- Click segments to jump to timestamp

#### **Confidence Heatmap**
```
█ >0.9  ▓ 0.7-0.9  ▒ 0.5-0.7  ░ <0.5

███▓▓▓░░░███████▓▓▓▓████████░░░▓▓▓▓███
```

- Visualizes transcription confidence across the entire audio
- Easily spot low-confidence sections that may need review
- Color-coded: Green (high), White (medium), Yellow (low), Red (very low)

#### **Transcript Segments**
Each segment shows:
- `[HH:MM:SS] Speaker Name [██████████] 0.95`
  - Timestamp (clickable to jump to audio)
  - Speaker identity
  - Confidence bar (ASCII)
  - Confidence score

- Segment text (opacity varies with confidence)
- Metadata: `confidence: 0.950 | duration: 12.3s | speaker_id: Speaker A`

## Brutalist Design Principles

### 1. **Glass Box Transparency**
Every AI decision is exposed in the **Reasoning Trace** panel (bottom of screen):

```
[ REASONING TRACE :: GLASS BOX MODE ]
[12:45:23] User query: "lex fridman podcast"
[12:45:24] API → Spotify.search/show (pending...)
[12:45:25] API → Spotify.search/show (HTTP 200)
[12:45:26] Found 1 result ██████████ 0.98
[12:45:27] Searching RSS directories...
[12:45:28] DECISION: Rendering PodcastCard component ████████░░ 0.85
  Reason: High confidence match from Spotify
```

### 2. **Truth to Data**
- **No hiding uncertainty**: Low confidence is shown with dimmed text, warning colors, and visual indicators
- **Raw data access**: "View Raw JSON" buttons on every component
- **Exposed sources**: Labels like "Spotify API (proprietary)" vs "RSS Discovery (open)"

### 3. **Minimal Decoration**
- Monochrome color scheme (white on black)
- No gradients, shadows, or rounded corners
- ASCII art instead of complex graphics
- Sharp borders, exposed structure

### 4. **User Agency**
- All keyboard shortcuts listed in help (`?`)
- Export options for reasoning traces
- Debug mode to see raw API payloads
- Never forced into a single view

## Keyboard Shortcuts

### Global
- `Ctrl+C` or `q` - Quit application
- `Ctrl+T` - Toggle reasoning trace visibility
- `Ctrl+R` - Export reasoning trace to file
- `Ctrl+D` - Debug mode (show raw API payloads)
- `?` - Help screen

### Mode Switching
- `d` - Discovery mode
- `t` - Transcribe mode
- `i` - Interact mode (view transcripts)

### Discovery Mode
- `Enter` - Submit search
- `Tab` - Navigate between results
- `Enter` on card - Select podcast

## Component Catalog

The UI is built from a **whitelisted** set of components (security boundary):

1. **PodcastCard** - Display podcast metadata
2. **EpisodeCard** - Display episode details with cost estimates
3. **ReasoningTrace** - Show AI reasoning steps
4. **TranscriptViewer** - Main transcript interface
5. **TranscriptSegment** - Individual utterance with confidence
6. **SpeakerTimeline** - ASCII Gantt chart of speakers
7. **ConfidenceHeatmap** - Visual confidence map

The AI agent cannot render anything outside this catalog, ensuring security and predictability.

## Dynamic UI Adaptation (Agentic Features)

The UI **adapts** based on content analysis:

| Content Analysis | UI Adaptation |
|-----------------|---------------|
| 1 speaker detected | Simple transcript view only |
| 2-5 speakers | Speaker timeline + diarization panel |
| 6+ speakers | Clustered view + "chaos indicator" warning |
| Episode >2 hours | Auto-generate topic segmentation |
| Background music detected | Show confidence heatmap + warning |
| Low average confidence (<0.7) | Highlight problematic segments |

This is the **agentic paradigm**: the interface is not hard-coded but generated based on semantic content analysis.

## Advanced Features

### Reasoning Trace Export
```bash
# Press Ctrl+R to export
# Saves to: reasoning_trace_YYYYMMDD_HHMMSS.json
```

### Debug Mode
```bash
# Press Ctrl+D to enable
# Shows:
# - Full API request/response payloads
# - Model parameters (temperature, top_p)
# - Token counts and costs
# - Internal state transitions
```

### Raw Data Inspection
Click "View Raw JSON" on any component to see the underlying data structure:
```json
{
  "title": "Lex Fridman Podcast",
  "author": "Lex Fridman",
  "rss_url": "https://lexfridman.com/feed/podcast/",
  "episode_count": 412,
  "data_source": "spotify",
  "confidence": 0.98,
  "api_response": { ... }
}
```

## Troubleshooting

### UI doesn't start
```bash
# Check dependencies
pip install -r requirements-ui.txt

# Verify Python version (3.11+ required)
python --version
```

### "No module named 'textual'"
```bash
pip install textual>=0.48.0
```

### Search returns no results
- Check API keys are set (`echo $GOOGLE_API_KEY`)
- Check internet connection
- Look at reasoning trace for API error details
- Try debug mode (`Ctrl+D`) to see full API response

### Reasoning trace is too verbose
- Press `Ctrl+T` to hide it temporarily
- It will still log in background for export

## Philosophy: Why Brutalist?

Traditional UIs hide complexity to create the illusion of simplicity. This is **deceptive** when working with probabilistic AI systems that can hallucinate or make errors.

A brutalist UI prioritizes **honesty**:
- If the AI is uncertain → show it visually
- If data comes from a proprietary API → label it
- If a decision was made → explain why

This builds **trust** through transparency, not through cosmetic polish.

## Next Steps

1. **Explore the codebase**: Read `UI_ARCHITECTURE.md` for technical details
2. **Customize components**: Edit `ui/components/*.py` to add features
3. **Extend the catalog**: Add new whitelisted components
4. **Implement MCP server**: Enable agent-to-agent communication

## Contributing

This UI is designed to be **extended** not replaced. Add new components to the catalog while maintaining brutalist principles:

✅ **Do:**
- Expose uncertainty visually
- Provide raw data access
- Log reasoning steps
- Use ASCII art for visualizations
- Keep styling minimal

❌ **Don't:**
- Hide errors or warnings
- Use complex color schemes
- Add decorative elements
- Implement features without transparency
- Skip reasoning trace logging

---

**Built with radical transparency for AI-powered transcription.**
