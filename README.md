# Transcribe CLI

A powerful CLI tool for transcribing podcasts and YouTube videos using Google's Gemini Flash 2.5 model. It supports standard transcription, speaker diarization, and cost-effective batch processing.

**NEW: Brutalist UI Mode** - A glass-box terminal interface with dynamic visualizations for podcast discovery and transcript exploration. See [UI_README.md](UI_README.md) for details.

## Features

- **YouTube Transcription**: Extract transcripts from YouTube videos.
- **Podcast Discovery**: Find RSS feeds and parse episodes.
- **Audio Transcription**: Transcribe audio files from URLs with high accuracy.
- **Batch Processing**: Submit large batches of episodes for 50% cost savings (24h turnaround).
- **Speaker Diarization**: Automatically identify and label different speakers.
- **Formatting**: Auto-format transcripts into readable Markdown.
- **🆕 Brutalist UI**: Interactive terminal interface with real-time reasoning traces, speaker timelines, and confidence visualizations.

## Prerequisites

- Python 3.11+
- Google Cloud Project with Gemini API enabled
- Google Cloud API Key

## Installation

1.  **Clone the repository:**
    ```bash
    git clone <repository-url>
    cd transcribe_cli
    ```

2.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

## Configuration

1.  **Get a Google Gemini API Key:**
    - Go to [Google AI Studio](https://aistudio.google.com/) or Google Cloud Console.
    - Create an API key.

2.  **Set up environment variables:**
    Create a `.env` file in the project root:
    ```bash
    GOOGLE_API_KEY=your_api_key_here
    ```

## Usage

### Interactive UI Mode (Recommended)

Launch the brutalist terminal interface for an interactive experience:

```bash
# Install UI dependencies first
pip install -r requirements-ui.txt

# Run the UI
python run_ui.py

# Or try the demo (no API keys required)
python demo_ui.py
```

See [UI_README.md](UI_README.md) for full UI documentation and [UI_ARCHITECTURE.md](UI_ARCHITECTURE.md) for technical details.

### Command-Line Mode

The CLI is accessed via `main.py`.

### 1. Find & Parse Podcasts

Find a podcast's RSS feed:
```bash
python3 main.py rss-find "Planet Money"
```

List episodes from an RSS feed:
```bash
python3 main.py rss-parse "https://feeds.npr.org/510289/podcast.xml" --limit 5
```

### 2. Transcribe Single Episode

Transcribe an episode from a URL:
```bash
python3 main.py transcribe "https://example.com/episode.mp3" --show "My Podcast" --title "Episode 1"
```

### 3. YouTube Transcription

Get a transcript for a YouTube video:
```bash
python3 main.py youtube "https://www.youtube.com/watch?v=VIDEO_ID"
```

### 4. Batch Processing (50% Cheaper)

Submit a batch of episodes (e.g., last 3 episodes):
```bash
python3 main.py batch-submit --rss "RSS_URL" --show "Show Name" --limit 3
```

Check batch status:
```bash
python3 main.py batch-status "batches/job_id_here"
```

Get batch results (once completed):
```bash
python3 main.py batch-results "batches/job_id_here" --show "Show Name"
```

### 5. Utilities

Search for guests on Spotify: (coming soon)
```bash
python3 main.py spotify "Guest Name"
```

Format an existing raw transcript:
```bash
python3 main.py format "path/to/raw_transcript.txt"
```

## Output

- **Transcripts**: Saved in `transcripts/` directory.
- **Logs**: Written to `transcription.log`.
- **Cache**: Cached data stored in `cache/` to avoid redundant processing.
