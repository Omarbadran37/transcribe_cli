import sys
from typing import Optional

class Context:
    """
    A mock context class to replace mcp.server.fastmcp.Context for CLI usage.
    Prints progress updates to stderr.
    """
    
    async def report_progress(self, progress: float, message: Optional[str] = None) -> None:
        """
        Report progress to the user via stderr.
        """
        msg = message or ""
        print(f"[Progress {progress*100:.0f}%] {msg}", file=sys.stderr)

    async def log(self, level: str, message: str) -> None:
         print(f"[{level.upper()}] {message}", file=sys.stderr)
