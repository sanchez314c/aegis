"""Parse Claude Code session markdown into structured text chunks."""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass
class TextChunk:
    """A single message extracted from a session transcript."""

    text: str
    role: str  # "user" | "assistant"
    timestamp: str | None = None
    source_id: str = ""
    line_start: int = 0
    line_end: int = 0


# Matches "## User *2026-03-07 22:23:38 EST*" or "## Assistant *...*"
_HEADER_RE = re.compile(
    r"^##\s+(User|Assistant)\s*\*([^*]*)\*\s*$",
    re.IGNORECASE,
)

# Lines that are tool invocations — strip these
_TOOL_CALL_RE = re.compile(r"^\s*>\s*Called\s+\w+")

# XML/system tags to strip entirely (session export artifacts)
_XML_BLOCK_RE = re.compile(
    r"<(local-command-caveat|command-name|command-message|command-args|"
    r"local-command-stdout|local-command-stderr|system-reminder|"
    r"task-notification|new-diagnostics|antml:)[^>]*>.*?</\1[^>]*>",
    re.DOTALL,
)
_XML_SELF_CLOSING_RE = re.compile(r"<[^>]+/>")
_XML_TAG_RE = re.compile(r"</?[a-z][a-z0-9_-]*[^>]*>", re.IGNORECASE)

# Raw terminal output patterns
_TERMINAL_NOISE_RE = re.compile(
    r"(?i)(^Windows PowerShell|^Copyright \(C\) Microsoft|"
    r"^PS [A-Z]:\\|^\$\s|^C:\\|^root@|^heathen-admin@|"
    r"^\s*\[Y\] Yes|^\s*\[A\] Yes to All|"
    r"Install-Module|Set-ExecutionPolicy|"
    r"^\s*\d+\s+\d+\s+\d+\s|"  # ls-style tabular output
    r"^total \d+\s*$|"
    r"^drwx|^-rw)"
)

# Request-interrupted markers
_INTERRUPTED_RE = re.compile(r"\[Request interrupted by user\]", re.IGNORECASE)

# Noise patterns to strip entire blocks
_NOISE_BLOCK_PATTERNS = [
    re.compile(r"Session Tracker:.*$", re.MULTILINE | re.DOTALL),
    re.compile(r"^---\s*$", re.MULTILINE),
    re.compile(r"^\s*END OF LINE\.?\s*$", re.MULTILINE),
    re.compile(r"^\s*PROTOCOL COMPLETE\s*$", re.MULTILINE),
]

# Lines from session compaction summaries (boilerplate, not insights)
_SUMMARY_BOILERPLATE_RE = re.compile(
    r"(?i)(^This is critical feedback directing|"
    r"^EXECUTION RULES\b|"
    r"^## EXECUTION RULES|"
    r"^\d+\.\s+Key Technical Concepts:|"
    r"^\d+\.\s+Primary Request|"
    r"^\d+\.\s+Files and Code Sections:|"
    r"^\d+\.\s+Errors and Fixes:|"
    r"^\d+\.\s+Problem Solving:|"
    r"^\d+\.\s+All User Messages:|"
    r"^\d+\.\s+Current Work:|"
    r"^\d+\.\s+Pending Tasks:|"
    r"^\d+\.\s+Optional Next Step:|"
    r"^If you need specific details from before compaction|"
    r"^Continue the conversation from where it left off|"
    r"^Summary:$)"
)

# Lines that are raw data noise (order details, tracking, SKUs, hashes)
_DATA_NOISE_RE = re.compile(
    r"(?i)(tracking:\s*\d|SKU[:\s]|order\s+details?\s+\d|"
    r"View\s+order\s+details|Shipped\s+Carrier\s+scan|"
    r"Custom\s+label\s+\(SKU\)|Edit\s+ZIP\s+code|"
    r"shipping\s+\$[\d.]+|^\s*\d{2}-\d{5}-\d{5}\b|"
    r"^\s*[a-f0-9]{32,}\s*$)"
)

# Minimum useful text length after stripping
_MIN_CHUNK_LENGTH = 50


class SessionParser:
    """Splits Claude session markdown into TextChunk objects."""

    def parse(self, content: str, source_id: str) -> list[TextChunk]:
        """Parse session markdown into chunks.

        1. Split on ## User / ## Assistant headers
        2. Extract timestamp from *<timestamp>* pattern
        3. Strip lines starting with '> Called' (tool invocations)
        4. Strip '[Request interrupted by user]' markers
        5. Discard blocks shorter than 20 characters (after stripping)
        6. Return TextChunk objects
        """
        lines = content.split("\n")
        chunks: list[TextChunk] = []

        current_role: str | None = None
        current_timestamp: str | None = None
        current_lines: list[str] = []
        block_start: int = 0

        def _flush() -> None:
            if current_role is None:
                return
            body = self._clean_body(current_lines)
            if len(body) >= _MIN_CHUNK_LENGTH:
                chunks.append(
                    TextChunk(
                        text=body,
                        role=current_role.lower(),
                        timestamp=current_timestamp,
                        source_id=source_id,
                        line_start=block_start,
                        line_end=block_start + len(current_lines) - 1,
                    )
                )

        for line_idx, line in enumerate(lines):
            header_match = _HEADER_RE.match(line)
            if header_match:
                _flush()
                current_role = header_match.group(1).lower()
                raw_ts = header_match.group(2).strip()
                current_timestamp = raw_ts if raw_ts else None
                current_lines = []
                block_start = line_idx + 1  # body starts next line
                continue

            # Accumulate body lines only when inside a role block
            if current_role is not None:
                current_lines.append(line)

        # Flush final block
        _flush()

        return chunks

    @staticmethod
    def _clean_body(lines: list[str]) -> str:
        """Strip tool calls, interruption markers, code blocks, XML, and data noise."""
        cleaned: list[str] = []
        in_code_block = False
        for line in lines:
            # Skip code blocks entirely
            if line.strip().startswith("```"):
                in_code_block = not in_code_block
                continue
            if in_code_block:
                continue
            # Drop tool invocation lines
            if _TOOL_CALL_RE.match(line):
                continue
            # Drop raw data noise lines
            if _DATA_NOISE_RE.search(line):
                continue
            # Drop raw terminal output
            if _TERMINAL_NOISE_RE.search(line):
                continue
            # Drop session compaction boilerplate
            if _SUMMARY_BOILERPLATE_RE.search(line):
                continue
            # Strip interruption markers from the line
            line = _INTERRUPTED_RE.sub("", line)
            cleaned.append(line)

        text = "\n".join(cleaned).strip()
        # Strip XML blocks and tags (session export artifacts)
        text = _XML_BLOCK_RE.sub("", text)
        text = _XML_SELF_CLOSING_RE.sub("", text)
        text = _XML_TAG_RE.sub("", text)
        # Strip noise blocks
        for pattern in _NOISE_BLOCK_PATTERNS:
            text = pattern.sub("", text)
        # Collapse runs of 3+ newlines to double newlines
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()
