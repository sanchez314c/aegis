"""Two-pass draft generator: editorial voice filtering + LLM generation + surface style."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from social_cove.llm.client import LLMUnavailableError, OllamaClient
from social_cove.llm.templates import DraftTemplate, TEMPLATES, select_template
from social_cove.models.atom import Atom, AtomType
from social_cove.models.collection import (
    ArcType,
    Collection,
    get_collection_atoms,
    list_collections,
)
from social_cove.models.draft import Draft, list_drafts, save_draft
from social_cove.models.voice import (
    EditorialVoice,
    SurfaceStyle,
    get_editorial_voice,
    get_surface_style,
)

# Contractions map for expanding or contracting
_CONTRACTIONS: list[tuple[str, str]] = [
    ("can't", "cannot"),
    ("won't", "will not"),
    ("shouldn't", "should not"),
    ("wouldn't", "would not"),
    ("couldn't", "could not"),
    ("doesn't", "does not"),
    ("don't", "do not"),
    ("isn't", "is not"),
    ("aren't", "are not"),
    ("wasn't", "was not"),
    ("weren't", "were not"),
    ("haven't", "have not"),
    ("hasn't", "has not"),
    ("hadn't", "had not"),
    ("didn't", "did not"),
    ("it's", "it is"),
    ("that's", "that is"),
    ("there's", "there is"),
    ("here's", "here is"),
    ("what's", "what is"),
    ("who's", "who is"),
    ("let's", "let us"),
    ("we've", "we have"),
    ("they've", "they have"),
    ("I've", "I have"),
    ("you've", "you have"),
    ("we're", "we are"),
    ("they're", "they are"),
    ("you're", "you are"),
    ("I'm", "I am"),
    ("he's", "he is"),
    ("she's", "she is"),
]

_SLOP_PHRASES = [
    "leverage",
    "utilize",
    "streamline",
    "robust",
    "seamless",
    "cutting-edge",
    "comprehensive",
    "furthermore",
    "moreover",
    "in order to",
    "it's worth noting",
    "delve",
    "dive into",
    "landscape",
    "ecosystem",
    "paradigm",
    "synergy",
    "best-in-class",
    "end-to-end",
    "state-of-the-art",
]

_SYSTEM_PROMPT_BASE = """You are a content drafting engine. Your job is to compose a social media post from the provided atoms (knowledge fragments).

HARD RULES:
- Use ONLY information from the provided atoms. Do not add claims, facts, or details not supported by the atoms.
- No em dashes. Use commas, periods, or rewrite the sentence.
- BANNED WORDS: leverage, utilize, streamline, robust, seamless, cutting-edge, comprehensive, furthermore, moreover, in order to, it's worth noting, delve, dive into, paradigm, synergy, best-in-class, end-to-end, state-of-the-art.
- Write like a developer talking to other developers, not a press release.
- Use contractions naturally (don't, it's, we've, can't).
- Be specific and direct. Name actual tools, numbers, and techniques.
- No triple adjective stacks. Pick one.
"""


class DraftGenerator:
    """Two-pass content generator: voice-filter atoms, LLM-generate, style-polish."""

    def __init__(self, llm: OllamaClient, db_conn) -> None:
        self.llm = llm
        self.db_conn = db_conn

    async def generate(
        self,
        collection: Collection,
        atoms: list[Atom],
        voice: EditorialVoice | None = None,
        style: SurfaceStyle | None = None,
    ) -> Draft:
        """Generate a draft from a collection's atoms.

        Pass 1: editorial voice filtering (amplify/suppress atom types).
        Pass 2: LLM generation via template + surface style post-processing.
        """
        filtered_atoms = list(atoms)

        # --- Pass 1: Editorial voice ---
        if voice:
            filtered_atoms = self._apply_editorial_voice(filtered_atoms, voice)

        # --- Template selection ---
        template = select_template(collection, filtered_atoms)

        # Cap to template max
        if len(filtered_atoms) > template.max_atoms:
            filtered_atoms = filtered_atoms[: template.max_atoms]

        # --- LLM generation ---
        system_prompt = self._build_system_prompt(template, voice, style)
        user_prompt = self._build_user_prompt(filtered_atoms, template)

        now = datetime.now(timezone.utc).isoformat()

        try:
            content = await self.llm.generate(
                prompt=user_prompt,
                system=system_prompt,
                temperature=0.7,
            )
        except LLMUnavailableError:
            return Draft(
                id=str(uuid4()),
                collection_id=collection.id,
                version=1,
                content="",
                template_id=template.id,
                platform="generic",
                status="pending_llm",
                created_at=now,
                updated_at=now,
            )

        # --- Pass 2: Surface style ---
        if style:
            content = self._apply_surface_style(content, style)

        return Draft(
            id=str(uuid4()),
            collection_id=collection.id,
            version=1,
            content=content,
            template_id=template.id,
            platform="generic",
            status="draft",
            created_at=now,
            updated_at=now,
        )

    async def generate_for_ripe(
        self,
        db_conn,
        min_ripeness: float = 0.6,
    ) -> list[Draft]:
        """Generate drafts for all collections at or above ripeness threshold.

        Skips collections that already have a 'draft' or 'approved' draft.
        """
        from social_cove.models.atom import get_atom

        collections = list_collections(db_conn)
        ripe = [c for c in collections if c.ripeness_score >= min_ripeness]

        new_drafts: list[Draft] = []
        for coll in ripe:
            # Skip if already has a usable draft
            existing = list_drafts(db_conn, collection_id=coll.id)
            has_active = any(d.status in ("draft", "approved") for d in existing)
            if has_active:
                continue

            # Get atom IDs, then load full Atom objects
            atom_ids = get_collection_atoms(db_conn, coll.id)
            atom_objects: list[Atom] = []
            for aid in atom_ids:
                atom_obj = get_atom(db_conn, aid)
                if atom_obj is not None:
                    atom_objects.append(atom_obj)

            if not atom_objects:
                continue

            # Load voice/style from DB
            voice = get_editorial_voice(db_conn)
            style = get_surface_style(db_conn)

            draft = await self.generate(
                collection=coll,
                atoms=atom_objects,
                voice=voice,
                style=style,
            )
            save_draft(db_conn, draft)
            new_drafts.append(draft)

        return new_drafts

    def _apply_editorial_voice(
        self,
        atoms: list[Atom],
        voice: EditorialVoice,
    ) -> list[Atom]:
        """Filter and reorder atoms per editorial voice preferences.

        Amplified types move to front. Suppressed types are removed unless
        they're the only atoms remaining.
        """
        amplified: list[Atom] = []
        normal: list[Atom] = []
        suppressed: list[Atom] = []

        for atom in atoms:
            type_key = atom.atom_type.value
            if type_key in voice.amplified_types:
                amplified.append(atom)
            elif type_key in voice.suppressed_types:
                suppressed.append(atom)
            else:
                normal.append(atom)

        # Amplified first, then normal
        result = amplified + normal

        # Only keep suppressed if they're the only atoms
        if not result:
            result = suppressed

        return result

    def _build_system_prompt(
        self,
        template: DraftTemplate,
        voice: EditorialVoice | None,
        style: SurfaceStyle | None,
    ) -> str:
        """Construct the system prompt for the LLM."""
        parts = [_SYSTEM_PROMPT_BASE]

        parts.append(f"\nTEMPLATE: {template.name}")
        parts.append(f"STRUCTURE:\n{template.structure}")
        parts.append(f"TONE: {template.tone_directive}")

        if voice:
            if voice.amplified_types:
                types = ", ".join(voice.amplified_types.keys())
                parts.append(f"\nEMPHASIZE content from these atom types: {types}")
            if voice.suppressed_types:
                types = ", ".join(voice.suppressed_types.keys())
                parts.append(f"DE-EMPHASIZE content from these atom types: {types}")

        if style:
            parts.append(
                f"\nTarget average sentence length: ~{style.avg_sentence_length} words."
            )
            if style.contraction_rate > 0.6:
                parts.append("Use contractions freely.")
            elif style.contraction_rate < 0.3:
                parts.append("Minimize contractions. Prefer expanded forms.")
            if style.forbidden_phrases:
                joined = ", ".join(f'"{p}"' for p in style.forbidden_phrases)
                parts.append(f"NEVER use these phrases: {joined}")

        return "\n".join(parts)

    def _build_user_prompt(
        self,
        atoms: list[Atom],
        template: DraftTemplate,
    ) -> str:
        """Format atom contents into the user prompt for the LLM."""
        parts = [
            "Compose a post using ONLY the following atoms as source material.",
            f"Follow the {template.name} template structure.\n",
            "ATOMS:",
        ]
        for i, atom in enumerate(atoms, 1):
            parts.append(f"[{atom.atom_type.value}] {atom.content}")

        parts.append(
            "\nWrite the post now. Output ONLY the post text, no meta-commentary."
        )
        return "\n".join(parts)

    def _apply_surface_style(self, content: str, style: SurfaceStyle) -> str:
        """Post-process generated content for surface style conformance.

        Removes forbidden phrases and adjusts contraction usage.
        """
        result = content

        # Remove forbidden phrases (case-insensitive)
        for phrase in style.forbidden_phrases:
            pattern = re.compile(re.escape(phrase), re.IGNORECASE)
            result = pattern.sub("", result)

        # Also strip built-in slop phrases the LLM might sneak in
        for phrase in _SLOP_PHRASES:
            pattern = re.compile(re.escape(phrase), re.IGNORECASE)
            result = pattern.sub("", result)

        # Adjust contractions based on target rate
        if style.contraction_rate < 0.3:
            # Expand contractions
            for contracted, expanded in _CONTRACTIONS:
                result = result.replace(contracted, expanded)
                # Handle capitalized versions
                result = result.replace(contracted.capitalize(), expanded.capitalize())
        elif style.contraction_rate > 0.7:
            # Contract expanded forms
            for contracted, expanded in _CONTRACTIONS:
                result = result.replace(expanded, contracted)
                result = result.replace(expanded.capitalize(), contracted.capitalize())

        # Clean up double spaces left by phrase removal
        result = re.sub(r"  +", " ", result)
        # Clean up space before punctuation
        result = re.sub(r" ([.,;:!?])", r"\1", result)

        return result.strip()


def append_to_post_queue(draft: Draft, queue_path: Path) -> None:
    """Append a draft to the post queue file.

    Creates the file if it doesn't exist.
    """
    date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    line = f"- [ ] {date_str} | {draft.content}\n"

    queue_path.parent.mkdir(parents=True, exist_ok=True)

    with open(queue_path, "a", encoding="utf-8") as f:
        f.write(line)
