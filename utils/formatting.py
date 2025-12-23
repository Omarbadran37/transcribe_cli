"""
Transcript formatting and enhancement utilities.
"""

import re
from typing import List, Optional, Set
from datetime import datetime
import os

# Format version for tracking formatting algorithm changes
# Increment this when formatting logic is updated to trigger re-formatting of cached transcripts
FORMAT_VERSION = "2.1"


def clean_transcript_text(text: str) -> str:
    """
    Clean transcript text by removing filler words and improving readability.

    Args:
        text: Raw transcript text

    Returns:
        Cleaned text with improved grammar
    """
    # Filler words and patterns to remove
    filler_patterns = [
        (r'\b(um|uh|er|ah|hmm)\b\s*', ''),  # Remove filler words
        (r'\b(like|you know|basically|actually)\s+', ''),  # Remove common fillers
        (r'(\w)\s{2,}(\w)', r'\1 \2'),  # Fix multiple spaces
        (r'\n\s*\n', '\n'),  # Remove excessive blank lines
    ]

    cleaned = text
    for pattern, replacement in filler_patterns:
        cleaned = re.sub(pattern, replacement, cleaned, flags=re.IGNORECASE)

    return cleaned.strip()


def identify_speakers(transcript: str) -> Set[str]:
    """
    Identify unique speakers in transcript by looking for speaker labels.

    Args:
        transcript: Raw transcript text

    Returns:
        Set of identified speaker names/labels
    """
    # Match patterns like "Speaker A:", "[00:00] Speaker A:", "Alex:", etc.
    speaker_pattern = r'(?:^|\n|\[[\d:]+\]\s*)([A-Za-z\s]+?):\s'
    speakers = set(re.findall(speaker_pattern, transcript, re.MULTILINE))
    return {s.strip() for s in speakers if len(s.strip()) > 0}


def detect_section_headings(transcript: str) -> List[tuple]:
    """
    Detect potential section boundaries based on content analysis.

    Args:
        transcript: Raw transcript text

    Returns:
        List of (position, suggested_heading) tuples
    """
    sections = []

    # Common section patterns
    section_patterns = [
        (r'(?:^|\n)(introduction|opening|welcome|let.?s start)', 'Introduction'),
        (r'(?:^|\n)(background|history|origin|how .* started)', 'Background'),
        (r'(?:^|\n)(discussion|talk about|let.?s discuss)', 'Main Discussion'),
        (r'(?:^|\n)(conclusion|wrap|final thoughts|thank you)', 'Conclusion'),
        (r'(?:^|\n)(question|q&a|audience|listener)', 'Q&A'),
    ]

    for pattern, heading in section_patterns:
        matches = re.finditer(pattern, transcript, re.IGNORECASE)
        for match in matches:
            sections.append((match.start(), heading))

    # Sort by position and remove duplicates
    return sorted(set(sections), key=lambda x: x[0])


def format_transcript_professional(
    transcript: str,
    title: str = "Interview Transcript",
    speakers: Optional[List[str]] = None,
    include_timestamps: bool = True
) -> str:
    """
    Format raw transcript into clean, professional, readable document.

    Args:
        transcript: Raw transcript text
        title: Title for the transcript
        speakers: List of speakers (auto-detected if None)
        include_timestamps: Whether to preserve timestamps

    Returns:
        Professionally formatted transcript
    """
    # Clean the transcript
    cleaned = clean_transcript_text(transcript)

    # Identify speakers if not provided
    if not speakers:
        speakers = sorted(list(identify_speakers(cleaned)))

    # Detect section headings
    sections = detect_section_headings(cleaned)

    # Build formatted output
    lines = [
        f"# {title}",
        "",
        f"**Speakers:** {', '.join(speakers) if speakers else 'Multiple'}",
        f"**Format:** Interview/Podcast Transcript",
        "",
        "---",
        ""
    ]

    # Split by lines and reformat
    transcript_lines = cleaned.split('\n')
    current_section = None

    for i, line in enumerate(transcript_lines):
        if not line.strip():
            continue

        # Check if this line should have a section heading
        for section_pos, section_name in sections:
            # Approximate matching (within a few characters)
            if abs(len('\n'.join(transcript_lines[:i])) - section_pos) < 50:
                if current_section != section_name:
                    lines.append(f"\n## **{section_name}**\n")
                    current_section = section_name
                break

        # Format dialogue lines
        # Match "Speaker Name:" or "[timestamp] Speaker Name:" patterns
        match = re.match(r'^(\[[\d:]+\])?\s*([A-Za-z\s]+?):\s*(.+)$', line.strip())

        if match:
            timestamp = match.group(1) or ""
            speaker = match.group(2).strip()
            text = match.group(3).strip()

            # Format as bullet point with speaker name in bold
            if include_timestamps and timestamp:
                lines.append(f"* {timestamp} **{speaker}:** {text}")
            else:
                lines.append(f"* **{speaker}:** {text}")
        else:
            # Regular text line (not dialogue)
            if line.strip():
                lines.append(f"* {line.strip()}")

    # Add footer
    lines.extend([
        "",
        "---",
        "",
        f"*Transcript formatted: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*"
    ])

    return '\n'.join(lines)


def format_transcript_standard(
    transcript: str,
    title: Optional[str] = None,
    api_key: Optional[str] = None
) -> str:
    """
    Format transcript using standardized AI-powered editing prompt.

    Uses Gemini to reformat raw transcripts into clean, professional documents
    with the following structure:
    - Concise descriptive title
    - Bullet-point dialogue with timestamps: * **[HH:MM:SS] Speaker:** text
    - Section headings: ## **Topic Name**
    - Grammar/spelling corrections
    - Filler word removal

    Args:
        transcript: Raw transcript text
        title: Optional title override (otherwise AI generates one)
        api_key: Google Gemini API key (uses env GOOGLE_API_KEY if not provided)

    Returns:
        Professionally formatted transcript in standardized format
    """
    # Get API key
    if not api_key:
        api_key = os.getenv('GOOGLE_API_KEY')

    if not api_key:
        raise ValueError("GOOGLE_API_KEY not found in environment")

    # Lazy import google.genai (deferred to avoid blocking on server startup)
    from google import genai
    from google.genai import types

    # Create Gemini client
    client = genai.Client(api_key=api_key)

    # Build formatting prompt
    formatting_prompt = f"""Please act as an editor and reformat the provided raw transcript into a clean, readable, and well-structured document. Here are the specific instructions:

1. **Title:** Create a concise and descriptive title for the conversation.

2. **Speaker Identification:**
   * CRITICAL: Identify all speakers by their REAL NAMES (e.g., Alex, Michael, John).
   * Search the transcript carefully for when speakers introduce themselves or are introduced by others.
   * For the HOST: Search the transcript for the host's name. If not mentioned in the transcript, use the podcast title "{title if title else "the show title"}" to infer the host's name. Common podcast naming patterns:
     - "The [Host Name] Show" → Host is [Host Name]
     - "The Diary of a CEO" → Host is Steven Bartlett
     - "[Host Name] Podcast" → Host is [Host Name]
   * For GUESTS: Look for introductions, mentions of their work, or when they refer to themselves.
   * NEVER use generic labels like "Host", "Guest", "Speaker A" - always use real names.
   * If you cannot find a real name after thorough search, use descriptive labels like "Interviewer" or "Expert" as a last resort.

3. **Dialogue Formatting:**
   * Start each line of dialogue on a new bullet point.
   * Prefix each line with the speaker's REAL NAME in bold, followed by a colon.
   * Example: `* **Steven:** This is the text of what I said.`
   * Example: `* **Brené:** This is what the guest said.`

4. **Section Headings:** Analyze the flow of the conversation and insert logical section headings in bold to group related topics. Examples might be "**Introduction**", "**What is MCP?**", "**Future of MCP**", etc.

5. **Editing & Cleanup:**
   * Correct all spelling, grammar, and punctuation mistakes.
   * Remove filler words (like "um," "uh," "you know") and repeated words to improve clarity, but do not change the original meaning or the speaker's tone.

6. **Timestamps:** Preserve or add timestamps in HH:MM:SS format (e.g., [00:05:23]). Ensure all timestamps are valid (seconds 00-59, minutes 00-59).

Ensure consistent formatting throughout the document.

Here is the raw transcript to format:

{transcript}"""

    # Call Gemini API to format the transcript
    try:
        response = client.models.generate_content(
            model="gemini-flash-latest",
            contents=[formatting_prompt]
        )

        formatted_transcript = response.text

        # Clean up any markdown code blocks if Gemini wrapped the response
        formatted_transcript = formatted_transcript.strip()
        if formatted_transcript.startswith('```markdown'):
            formatted_transcript = formatted_transcript[len('```markdown'):].strip()
        if formatted_transcript.startswith('```'):
            formatted_transcript = formatted_transcript[3:].strip()
        if formatted_transcript.endswith('```'):
            formatted_transcript = formatted_transcript[:-3].strip()

        return formatted_transcript

    except Exception as e:
        raise Exception(f"Failed to format transcript with Gemini: {str(e)}")
