"""Parse raw Claude JSONL session files into structured text chunks."""

from __future__ import annotations

import json
from pathlib import Path

from social_cove.ingest.session_parser import TextChunk

# Maximum file size to load fully into memory (5 MB)
_MAX_EAGER_BYTES = 5 * 1024 * 1024

# Minimum useful text length after stripping
_MIN_CHUNK_LENGTH = 20

# Message types that carry user or assistant conversation content
_CONVERSATION_TYPES = {"user", "assistant"}

# Content block types to skip (tool invocations are noise for atom extraction)
_SKIP_CONTENT_TYPES = {"tool_use", "tool_result"}

# Chunk grouping size: consecutive messages grouped into a single TextChunk
_GROUP_SIZE = 4


class JSONLSessionParser:
    """Parse raw Claude JSONL sessions from ~/.claude/projects/*/."""

    def parse(self, filepath: Path) -> list[TextChunk]:
        """Parse a JSONL session file into grouped TextChunks.

        JSONL format (one JSON object per line):
        - type: "user" | "assistant" | "attachment" | "system" | ...
        - For "user": message.role="user", message.content=str
        - For "assistant": message.role="assistant", message.content=list[{type, text}]
          (may include tool_use blocks which are skipped)

        Groups consecutive messages into chunks of ~GROUP_SIZE for context.
        Skips tool_use, tool_result, and non-conversation types.
        """
        source_id = filepath.name

        messages = self._extract_messages(filepath)

        # Group consecutive messages into chunks
        chunks: list[TextChunk] = []
        for i in range(0, len(messages), _GROUP_SIZE):
            group = messages[i : i + _GROUP_SIZE]
            if not group:
                continue

            combined_lines: list[str] = []
            first_ts = None
            last_role = "user"

            for role, text, ts in group:
                prefix = "User" if role == "user" else "Assistant"
                combined_lines.append(f"[{prefix}]: {text}")
                if first_ts is None and ts:
                    first_ts = ts
                last_role = role

            combined_text = "\n\n".join(combined_lines).strip()
            if len(combined_text) < _MIN_CHUNK_LENGTH:
                continue

            chunks.append(TextChunk(
                text=combined_text,
                role=last_role,
                timestamp=first_ts,
                source_id=source_id,
                line_start=i,
                line_end=i + len(group) - 1,
            ))

        return chunks

    def _extract_messages(
        self, filepath: Path
    ) -> list[tuple[str, str, str | None]]:
        """Extract (role, text, timestamp) tuples from a JSONL file.

        Handles large files by streaming line-by-line.
        Skips malformed lines, tool_use/tool_result content, and
        non-conversation message types.
        """
        messages: list[tuple[str, str, str | None]] = []
        file_size = filepath.stat().st_size

        if file_size <= _MAX_EAGER_BYTES:
            lines = filepath.read_text(encoding="utf-8", errors="replace").splitlines()
            for line in lines:
                result = self._parse_line(line)
                if result is not None:
                    messages.append(result)
        else:
            # Stream large files line by line
            with filepath.open("r", encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    result = self._parse_line(line)
                    if result is not None:
                        messages.append(result)

        return messages

    def _parse_line(self, line: str) -> tuple[str, str, str | None] | None:
        """Parse a single JSONL line into (role, text, timestamp) or None.

        Returns None for non-conversation types, malformed JSON, or
        messages with no substantive text content.
        """
        line = line.strip()
        if not line:
            return None

        try:
            obj = json.loads(line)
        except (json.JSONDecodeError, ValueError):
            return None

        if not isinstance(obj, dict):
            return None

        msg_type = obj.get("type")
        if msg_type not in _CONVERSATION_TYPES:
            return None

        timestamp = obj.get("timestamp")
        message = obj.get("message", {})
        if not isinstance(message, dict):
            return None

        role = message.get("role", msg_type)
        content = message.get("content")

        text = self._extract_text(content)
        if not text or len(text) < _MIN_CHUNK_LENGTH:
            return None

        return (role, text, timestamp)

    @staticmethod
    def _extract_text(content) -> str:
        """Extract plain text from a message content field.

        Content can be:
        - str: return as-is
        - list[dict]: extract text from {type: "text", text: "..."} blocks,
          skipping tool_use and tool_result blocks
        """
        if isinstance(content, str):
            return content.strip()

        if isinstance(content, list):
            parts: list[str] = []
            for block in content:
                if not isinstance(block, dict):
                    continue
                block_type = block.get("type", "")
                if block_type in _SKIP_CONTENT_TYPES:
                    continue
                if block_type == "text":
                    text = block.get("text", "").strip()
                    if text:
                        parts.append(text)
            return "\n".join(parts).strip()

        return ""

    def scan_directory(self, dir_path: Path) -> list[Path]:
        """Find all .jsonl session files in a directory tree.

        Searches recursively. Returns sorted list of paths.
        """
        if not dir_path.is_dir():
            return []

        paths = sorted(dir_path.rglob("*.jsonl"))
        return paths
