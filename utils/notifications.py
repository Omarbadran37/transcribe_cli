"""
Notification utilities for batch transcription monitoring.

Provides multiple notification methods for alerting users when batch jobs complete:
- File-based notifications (default)
- macOS terminal notifications
- Webhook notifications
- Sound alerts
"""

import json
import subprocess
import httpx
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any


NOTIFICATION_DIR = Path.home() / '.cache' / 'transcribe_mcp' / 'notifications'


def ensure_notification_dir() -> Path:
    """Ensure notification directory exists."""
    NOTIFICATION_DIR.mkdir(parents=True, exist_ok=True)
    return NOTIFICATION_DIR


async def notify_file(
    job_name: str,
    status: Dict[str, Any],
    title: str = "Batch Transcription Complete"
) -> bool:
    """
    Save completion notification to file.

    Args:
        job_name: Batch job name
        status: Job status dict
        title: Notification title

    Returns:
        True if successful
    """
    try:
        ensure_notification_dir()

        safe_name = job_name.replace('/', '_').replace('\\', '_')
        notification_file = NOTIFICATION_DIR / f"{safe_name}_complete.json"

        notification_data = {
            'job_name': job_name,
            'title': title,
            'status': status['status'],
            'progress': f"{status.get('completed', 0)}/{status.get('total', 0)}",
            'completed_at': datetime.now().isoformat(),
            'results_ready': status['status'] == 'SUCCEEDED'
        }

        with open(notification_file, 'w') as f:
            json.dump(notification_data, f, indent=2)

        return True
    except Exception as e:
        print(f"Error saving file notification: {e}")
        return False


async def notify_terminal(
    job_name: str,
    status: Dict[str, Any],
    title: str = "Batch Transcription Complete"
) -> bool:
    """
    Send macOS terminal notification.

    Args:
        job_name: Batch job name
        status: Job status dict
        title: Notification title

    Returns:
        True if successful
    """
    try:
        message = f"Job {job_name}: {status['status']}"

        # macOS notification via osascript
        subprocess.run([
            'osascript', '-e',
            f'display notification "{message}" with title "{title}"'
        ], check=True, capture_output=True)

        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        # osascript not available (not macOS or notification failed)
        return False
    except Exception as e:
        print(f"Error sending terminal notification: {e}")
        return False


async def notify_sound() -> bool:
    """
    Play system sound alert.

    Returns:
        True if successful
    """
    try:
        # macOS system sound
        subprocess.run([
            'afplay',
            '/System/Library/Sounds/Glass.aiff'
        ], check=True, capture_output=True, timeout=2)

        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        # afplay not available (not macOS)
        return False
    except Exception as e:
        print(f"Error playing sound: {e}")
        return False


async def notify_webhook(
    job_name: str,
    status: Dict[str, Any],
    webhook_url: str,
    timeout: float = 10.0
) -> bool:
    """
    Send webhook notification.

    Args:
        job_name: Batch job name
        status: Job status dict
        webhook_url: Webhook URL to POST to
        timeout: Request timeout in seconds

    Returns:
        True if successful
    """
    try:
        payload = {
            'event': 'batch_complete',
            'job_name': job_name,
            'status': status['status'],
            'progress': f"{status.get('completed', 0)}/{status.get('total', 0)}",
            'timestamp': datetime.now().isoformat(),
            'results_ready': status['status'] == 'SUCCEEDED'
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(
                webhook_url,
                json=payload,
                timeout=timeout
            )
            return response.status_code < 400

    except httpx.TimeoutException:
        print(f"Webhook timeout: {webhook_url}")
        return False
    except Exception as e:
        print(f"Error sending webhook notification: {e}")
        return False


async def notify_all(
    job_name: str,
    status: Dict[str, Any],
    methods: list[str],
    webhook_url: Optional[str] = None,
    title: str = "Batch Transcription Complete"
) -> Dict[str, bool]:
    """
    Send notifications using specified methods.

    Args:
        job_name: Batch job name
        status: Job status dict
        methods: List of notification methods ('file', 'terminal', 'sound', 'webhook')
        webhook_url: Webhook URL (required if 'webhook' in methods)
        title: Notification title

    Returns:
        Dict mapping method name to success boolean
    """
    results = {}

    for method in methods:
        if method == 'file':
            results['file'] = await notify_file(job_name, status, title)
        elif method == 'terminal':
            results['terminal'] = await notify_terminal(job_name, status, title)
        elif method == 'sound':
            results['sound'] = await notify_sound()
        elif method == 'webhook' and webhook_url:
            results['webhook'] = await notify_webhook(job_name, status, webhook_url)

    return results
