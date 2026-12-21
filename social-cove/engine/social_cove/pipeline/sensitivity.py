"""Sensitivity classifier: labels atoms as PUBLIC, CAUTION, or BLOCKED."""

from __future__ import annotations

import re

from social_cove.models.atom import Sensitivity


class SensitivityClassifier:
    """Classify atom sensitivity based on secret patterns and entity detection."""

    SECRET_PATTERNS = [
        re.compile(
            r"(?i)(api[_-]?key|secret[_-]?key|access[_-]?token|password|auth[_-]?token)\s*[=:]\s*\S+"
        ),
        re.compile(r"(?i)(sk-|pk-|ghp_|gho_|github_pat_|gsk_|nvapi-|xai-|glm-)\S{20,}"),
        re.compile(r"-----BEGIN (RSA |EC )?PRIVATE KEY-----"),
        re.compile(r"(?i)bearer\s+[A-Za-z0-9\-._~+/]+=*"),
        re.compile(r"(?i)(mistral|groq|nvidia|moonshot|openai|anthropic|cohere|fireworks|together)\s+[A-Za-z0-9_\-]{20,}"),
    ]

    def __init__(self, employer_names: list[str] | None = None) -> None:
        self.employer_names = [n.lower() for n in (employer_names or [])]
        import spacy

        self.nlp = spacy.load("en_core_web_sm")

    def classify(self, atom) -> str:
        """Classify an atom's sensitivity level.

        1. BLOCKED: content matches secret/credential patterns
        2. CAUTION: mentions employer names, or contains ORG/PERSON entities
        3. PUBLIC: everything else

        Returns the Sensitivity enum value string.
        """
        text = atom.content

        # Check for secrets/credentials — these are BLOCKED unconditionally
        for pattern in self.SECRET_PATTERNS:
            if pattern.search(text):
                return Sensitivity.BLOCKED.value

        # Check for employer name mentions
        text_lower = text.lower()
        for name in self.employer_names:
            if name in text_lower:
                return Sensitivity.CAUTION.value

        # Check for ORG and PERSON entities via spaCy
        doc = self.nlp(text)
        for ent in doc.ents:
            if ent.label_ in ("ORG", "PERSON"):
                return Sensitivity.CAUTION.value

        return Sensitivity.PUBLIC.value
