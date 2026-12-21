"""Semantic segmenter: splits text chunks into classified segments via embedding shifts."""

from __future__ import annotations

import re
from dataclasses import dataclass

import numpy as np

from social_cove.ingest.session_parser import TextChunk


@dataclass
class Segment:
    """A classified segment of text from a session."""

    text: str
    classification: str  # TECHNICAL | NARRATIVE | META | NOISE
    source_chunk: TextChunk | None = None
    embedding: list[float] | None = None


# Common abbreviations that should NOT trigger sentence splits
_ABBREVS = {"vs", "etc", "dr", "mr", "mrs", "ms", "jr", "sr", "prof", "inc", "ltd", "corp",
            "approx", "fig", "vol", "no", "i.e", "e.g"}

# Classification patterns
_TECHNICAL_PATTERNS = [
    re.compile(r"`[^`]+`"),                           # inline code
    re.compile(r"```"),                                # code blocks
    re.compile(r"->|=>|::|&&|\|\|"),                   # operators
    re.compile(r"[{}\[\]()]{2,}"),                     # bracket clusters
    re.compile(r"/[\w./-]+\.\w{1,5}\b"),               # file paths
    re.compile(r"\b\w+\.(py|ts|js|tsx|jsx|rs|go|rb|java|json|yaml|yml|toml|sql|sh|css|html)\b"),
    re.compile(r"\b(error|exception|traceback|stack trace|segfault|panic|crash)\b", re.I),
    re.compile(r"\b(npm|pip|cargo|brew|apt|docker|kubectl|git|curl|wget)\b", re.I),
    re.compile(r"\b(function|class|def |import |from |const |let |var |async |await )\b"),
    re.compile(r"\b(localhost|127\.0\.0\.1|0\.0\.0\.0)\b"),
    re.compile(r"\b(api|endpoint|route|handler|middleware|schema|migration)\b", re.I),
]

_NARRATIVE_PATTERNS = [
    re.compile(r"\b(because|since|so that|in order to)\b", re.I),
    re.compile(r"\b(switched|chose|decided|picked|opted|went with|moved to|migrated)\b", re.I),
    re.compile(r"\b(instead of|rather than|over|tradeoff|trade-off)\b", re.I),
    re.compile(r"\b(should|shouldn't|must|never|always|better|worse|best|worst)\b", re.I),
    re.compile(r"\b(recommend|avoid|prefer|think|believe|feel)\b", re.I),
    re.compile(r"\b(experience|lesson|learned|realized|discovered|found that)\b", re.I),
    re.compile(r"\b(mistake|problem|solution|approach|strategy|pattern)\b", re.I),
]

_META_PATTERNS = [
    re.compile(r"\b(let me check|I'll check|I'll look at|let me search|let me find|let me read)\b", re.I),
    re.compile(r"\b(looking at the file|reading the file|checking the output)\b", re.I),
]

_NOISE_WORDS = {
    "ok", "okay", "thanks", "thank you", "got it", "sure", "yes", "no", "yep",
    "nope", "right", "correct", "exactly", "done", "good", "great", "nice",
    "cool", "understood", "acknowledged", "perfect", "alright", "noted",
}

_MIN_SEGMENT_LENGTH = 40
_MAX_SEGMENT_LENGTH = 500


def _cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """Cosine similarity between two vectors."""
    dot = np.dot(a, b)
    norm_a = np.linalg.norm(a)
    norm_b = np.linalg.norm(b)
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return float(dot / (norm_a * norm_b))


def _split_sentences(text: str) -> list[str]:
    """Split text into sentences. Handles abbreviations, double-newline paragraph breaks."""
    # First split on double-newlines (paragraph breaks)
    paragraphs = text.split("\n\n")
    sentences: list[str] = []

    for para in paragraphs:
        para = para.strip()
        if not para:
            continue
        # Split on sentence-ending punctuation followed by whitespace
        # Use finditer to track positions, then verify the period isn't an abbreviation
        parts: list[str] = []
        last = 0
        for m in re.finditer(r"[.!?]\s+", para):
            end_pos = m.start() + 1  # position after the punctuation mark
            # Check if the word before the period is an abbreviation
            preceding = para[last:m.start()].rstrip()
            last_word = preceding.split()[-1].lower().rstrip(".") if preceding.split() else ""
            if last_word in _ABBREVS:
                continue
            parts.append(para[last:end_pos].strip())
            last = m.end()

        # Remaining text after last split
        tail = para[last:].strip()
        if tail:
            if parts:
                parts.append(tail)
            else:
                parts = [para.strip()]

        sentences.extend(p for p in parts if p)

    return sentences


def _classify_text(text: str) -> str:
    """Classify a text segment as TECHNICAL, NARRATIVE, META, or NOISE."""
    stripped = text.strip()

    # Check NOISE first (very short or purely conversational)
    if len(stripped) < _MIN_SEGMENT_LENGTH:
        return "NOISE"
    if stripped.lower().rstrip(".!?,") in _NOISE_WORDS:
        return "NOISE"

    tech_hits = sum(1 for p in _TECHNICAL_PATTERNS if p.search(text))
    narr_hits = sum(1 for p in _NARRATIVE_PATTERNS if p.search(text))
    meta_hits = sum(1 for p in _META_PATTERNS if p.search(text))

    # Tie-breaking: TECHNICAL > NARRATIVE > META > NOISE
    if tech_hits >= narr_hits and tech_hits >= meta_hits and tech_hits > 0:
        return "TECHNICAL"
    if narr_hits >= meta_hits and narr_hits > 0:
        return "NARRATIVE"
    if meta_hits > 0:
        return "META"

    # No signal detected — require code-like chars or substantial length
    if re.search(r"[`{}()\[\]=>]", text):
        return "TECHNICAL"
    if len(stripped) >= 100:
        return "NARRATIVE"
    return "NOISE"


class Segmenter:
    """Split text chunks into semantically coherent, classified segments."""

    def __init__(self, encoder, shift_threshold: float = 0.45) -> None:
        self.encoder = encoder
        self.shift_threshold = shift_threshold

    def segment(self, chunks: list[TextChunk]) -> list[Segment]:
        """Segment chunks using embedding-based topic shift detection.

        1. For each chunk, split into sentences
        2. Create overlapping 3-sentence windows
        3. Embed each window
        4. Compute cosine similarity between consecutive windows
        5. Where similarity drops below shift_threshold, insert segment boundary
        6. Classify each segment: TECHNICAL, NARRATIVE, META, NOISE
        7. Drop NOISE segments
        """
        if not chunks:
            return []

        results: list[Segment] = []

        for chunk in chunks:
            sentences = _split_sentences(chunk.text)
            if not sentences:
                continue

            # Single sentence — classify directly, no windowing needed
            if len(sentences) == 1:
                classification = _classify_text(sentences[0])
                if classification != "NOISE":
                    results.append(
                        Segment(
                            text=sentences[0],
                            classification=classification,
                            source_chunk=chunk,
                        )
                    )
                continue

            # Build overlapping 3-sentence windows
            window_size = 3
            windows: list[str] = []
            for i in range(len(sentences)):
                end = min(i + window_size, len(sentences))
                window_text = " ".join(sentences[i:end])
                windows.append(window_text)

            # Embed all windows in batch
            embeddings = self.encoder.encode(windows)
            emb_array = np.array(embeddings)

            # Find segment boundaries via cosine similarity drops
            boundaries: list[int] = [0]  # always start at 0
            for i in range(1, len(emb_array)):
                sim = _cosine_similarity(emb_array[i - 1], emb_array[i])
                if sim < self.shift_threshold:
                    boundaries.append(i)

            # Build segments from boundary-delimited sentence ranges
            for b_idx in range(len(boundaries)):
                start = boundaries[b_idx]
                end = boundaries[b_idx + 1] if b_idx + 1 < len(boundaries) else len(sentences)
                segment_text = " ".join(sentences[start:end]).strip()

                if not segment_text:
                    continue

                classification = _classify_text(segment_text)

                # Demote short segments to NOISE
                if len(segment_text) < _MIN_SEGMENT_LENGTH:
                    classification = "NOISE"

                if classification == "NOISE":
                    continue

                # Cap segment length to keep atoms focused
                if len(segment_text) > _MAX_SEGMENT_LENGTH:
                    segment_text = segment_text[:_MAX_SEGMENT_LENGTH].rsplit(" ", 1)[0]

                # Compute segment embedding as the mean of its window embeddings
                seg_embs = emb_array[start:end]
                seg_embedding = np.mean(seg_embs, axis=0).tolist() if len(seg_embs) > 0 else None

                results.append(
                    Segment(
                        text=segment_text,
                        classification=classification,
                        source_chunk=chunk,
                        embedding=seg_embedding,
                    )
                )

        return results
