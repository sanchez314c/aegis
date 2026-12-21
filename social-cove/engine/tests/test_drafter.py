"""Tests for social_cove.pipeline.drafter — draft generation pipeline."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest

from social_cove.llm.client import LLMUnavailableError, OllamaClient
from social_cove.llm.templates import TEMPLATES
from social_cove.models.atom import Atom, AtomType
from social_cove.models.collection import ArcType, Collection
from social_cove.models.draft import Draft
from social_cove.models.voice import EditorialVoice, SurfaceStyle
from social_cove.pipeline.drafter import DraftGenerator, append_to_post_queue


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _atom(
    atom_type: AtomType,
    content: str = "test atom content",
    created_at: str | None = None,
) -> Atom:
    return Atom(
        id=f"a-{atom_type.value.lower()}-{id(content) % 10000}",
        content=content,
        atom_type=atom_type,
        created_at=created_at,
    )


def _collection(arc_type: ArcType = ArcType.STANDARD) -> Collection:
    return Collection(id="coll-test-1", arc_type=arc_type)


def _mock_llm(response: str = "Generated post content here.") -> OllamaClient:
    """Create a mock OllamaClient with a working async generate."""
    llm = MagicMock(spec=OllamaClient)
    llm.generate = AsyncMock(return_value=response)
    return llm


def _failing_llm() -> OllamaClient:
    """Create a mock OllamaClient that raises LLMUnavailableError."""
    llm = MagicMock(spec=OllamaClient)
    llm.generate = AsyncMock(side_effect=LLMUnavailableError("Ollama is down"))
    return llm


# ---------------------------------------------------------------------------
# Test: Editorial voice filtering
# ---------------------------------------------------------------------------

class TestEditorialVoiceFiltering:
    def test_amplified_atoms_move_to_front(self):
        gen = DraftGenerator(llm=_mock_llm(), db_conn=None)
        voice = EditorialVoice(
            amplified_types={"TECHNIQUE": 1},
            suppressed_types={},
        )
        atoms = [
            _atom(AtomType.OPINION, "opinions first"),
            _atom(AtomType.TECHNIQUE, "technique second"),
            _atom(AtomType.METRIC, "metric third"),
        ]
        result = gen._apply_editorial_voice(atoms, voice)
        assert result[0].atom_type == AtomType.TECHNIQUE
        assert len(result) == 3

    def test_suppressed_atoms_removed(self):
        gen = DraftGenerator(llm=_mock_llm(), db_conn=None)
        voice = EditorialVoice(
            amplified_types={},
            suppressed_types={"OPINION": 1},
        )
        atoms = [
            _atom(AtomType.OPINION, "should be removed"),
            _atom(AtomType.TECHNIQUE, "should stay"),
        ]
        result = gen._apply_editorial_voice(atoms, voice)
        assert len(result) == 1
        assert result[0].atom_type == AtomType.TECHNIQUE

    def test_suppressed_kept_when_only_atoms(self):
        gen = DraftGenerator(llm=_mock_llm(), db_conn=None)
        voice = EditorialVoice(
            amplified_types={},
            suppressed_types={"OPINION": 1},
        )
        atoms = [
            _atom(AtomType.OPINION, "only atom here"),
        ]
        result = gen._apply_editorial_voice(atoms, voice)
        assert len(result) == 1
        assert result[0].atom_type == AtomType.OPINION

    def test_no_voice_returns_original_order(self):
        gen = DraftGenerator(llm=_mock_llm(), db_conn=None)
        voice = EditorialVoice()
        atoms = [
            _atom(AtomType.TECHNIQUE, "first"),
            _atom(AtomType.METRIC, "second"),
        ]
        result = gen._apply_editorial_voice(atoms, voice)
        assert len(result) == 2
        assert result[0].content == "first"
        assert result[1].content == "second"

    def test_amplify_and_suppress_combined(self):
        gen = DraftGenerator(llm=_mock_llm(), db_conn=None)
        voice = EditorialVoice(
            amplified_types={"METRIC": 2},
            suppressed_types={"FRUSTRATION": 1},
        )
        atoms = [
            _atom(AtomType.FRUSTRATION, "annoying bug"),
            _atom(AtomType.TECHNIQUE, "normal technique"),
            _atom(AtomType.METRIC, "92% uptime"),
        ]
        result = gen._apply_editorial_voice(atoms, voice)
        assert result[0].atom_type == AtomType.METRIC
        assert all(a.atom_type != AtomType.FRUSTRATION for a in result)
        assert len(result) == 2


# ---------------------------------------------------------------------------
# Test: Surface style post-processing
# ---------------------------------------------------------------------------

class TestSurfaceStylePostProcessing:
    def test_forbidden_phrases_removed(self):
        gen = DraftGenerator(llm=_mock_llm(), db_conn=None)
        style = SurfaceStyle(forbidden_phrases=["game changer", "at the end of the day"])
        content = "This tool is a game changer. At the end of the day, it works."
        result = gen._apply_surface_style(content, style)
        assert "game changer" not in result.lower()
        assert "at the end of the day" not in result.lower()

    def test_slop_phrases_always_removed(self):
        gen = DraftGenerator(llm=_mock_llm(), db_conn=None)
        style = SurfaceStyle()
        content = "We leverage robust infrastructure to streamline the ecosystem."
        result = gen._apply_surface_style(content, style)
        assert "leverage" not in result.lower()
        assert "robust" not in result.lower()
        assert "streamline" not in result.lower()
        assert "ecosystem" not in result.lower()

    def test_contraction_expansion(self):
        gen = DraftGenerator(llm=_mock_llm(), db_conn=None)
        style = SurfaceStyle(contraction_rate=0.1)
        content = "It's a good tool and we've used it. Don't skip it."
        result = gen._apply_surface_style(content, style)
        assert "It is" in result
        assert "we have" in result
        assert "Do not" in result

    def test_contraction_contraction(self):
        gen = DraftGenerator(llm=_mock_llm(), db_conn=None)
        style = SurfaceStyle(contraction_rate=0.9)
        content = "It is a good tool and we have used it. Do not skip it."
        result = gen._apply_surface_style(content, style)
        assert "It's" in result or "it's" in result
        assert "we've" in result
        assert "Don't" in result or "don't" in result

    def test_double_spaces_cleaned(self):
        gen = DraftGenerator(llm=_mock_llm(), db_conn=None)
        style = SurfaceStyle(forbidden_phrases=["very"])
        content = "This is very good."
        result = gen._apply_surface_style(content, style)
        assert "  " not in result

    def test_empty_content_handled(self):
        gen = DraftGenerator(llm=_mock_llm(), db_conn=None)
        style = SurfaceStyle(forbidden_phrases=["test"])
        result = gen._apply_surface_style("", style)
        assert result == ""


# ---------------------------------------------------------------------------
# Test: LLM generation flow
# ---------------------------------------------------------------------------

class TestGenerateFlow:
    @pytest.mark.asyncio
    async def test_basic_generation_returns_draft(self):
        llm = _mock_llm("Here is the generated post about testing.")
        gen = DraftGenerator(llm=llm, db_conn=None)
        atoms = [
            _atom(AtomType.TECHNIQUE, "pytest fixtures"),
            _atom(AtomType.TECHNIQUE, "parameterized tests"),
        ]
        coll = _collection(ArcType.STANDARD)
        draft = await gen.generate(coll, atoms)
        assert isinstance(draft, Draft)
        assert draft.status == "draft"
        assert draft.content == "Here is the generated post about testing."
        assert draft.collection_id == "coll-test-1"
        assert draft.version == 1
        assert draft.platform == "generic"

    @pytest.mark.asyncio
    async def test_llm_unavailable_returns_pending(self):
        llm = _failing_llm()
        gen = DraftGenerator(llm=llm, db_conn=None)
        atoms = [_atom(AtomType.TECHNIQUE, "test content")]
        coll = _collection(ArcType.FLASH)
        draft = await gen.generate(coll, atoms)
        assert draft.status == "pending_llm"
        assert draft.content == ""

    @pytest.mark.asyncio
    async def test_voice_filtering_applied_before_llm(self):
        llm = _mock_llm("filtered output")
        gen = DraftGenerator(llm=llm, db_conn=None)
        voice = EditorialVoice(
            amplified_types={"METRIC": 1},
            suppressed_types={"FRUSTRATION": 1},
        )
        atoms = [
            _atom(AtomType.FRUSTRATION, "should be removed"),
            _atom(AtomType.METRIC, "92% improvement"),
            _atom(AtomType.TECHNIQUE, "caching layer"),
        ]
        coll = _collection(ArcType.FLASH)
        draft = await gen.generate(coll, atoms, voice=voice)
        assert draft.status == "draft"
        # LLM was called (generate was awaited)
        llm.generate.assert_awaited_once()
        # Check the user prompt sent to LLM doesn't contain suppressed atom
        call_kwargs = llm.generate.call_args
        prompt_text = call_kwargs.kwargs.get("prompt", call_kwargs.args[0] if call_kwargs.args else "")
        assert "should be removed" not in prompt_text

    @pytest.mark.asyncio
    async def test_surface_style_applied_after_llm(self):
        llm = _mock_llm("We leverage robust tools to streamline our workflow.")
        gen = DraftGenerator(llm=llm, db_conn=None)
        style = SurfaceStyle(forbidden_phrases=["workflow"])
        atoms = [_atom(AtomType.TECHNIQUE, "test")]
        coll = _collection(ArcType.FLASH)
        draft = await gen.generate(coll, atoms, style=style)
        assert "leverage" not in draft.content.lower()
        assert "robust" not in draft.content.lower()
        assert "streamline" not in draft.content.lower()
        assert "workflow" not in draft.content.lower()

    @pytest.mark.asyncio
    async def test_template_id_set_on_draft(self):
        llm = _mock_llm("post content")
        gen = DraftGenerator(llm=llm, db_conn=None)
        atoms = [_atom(AtomType.METRIC, "50ms p99 latency")]
        coll = _collection(ArcType.FLASH)
        draft = await gen.generate(coll, atoms)
        assert draft.template_id is not None
        valid_ids = {t.id for t in TEMPLATES}
        assert draft.template_id in valid_ids


# ---------------------------------------------------------------------------
# Test: System/user prompt construction
# ---------------------------------------------------------------------------

class TestPromptConstruction:
    def test_system_prompt_includes_constraints(self):
        gen = DraftGenerator(llm=_mock_llm(), db_conn=None)
        template = TEMPLATES[0]
        prompt = gen._build_system_prompt(template, None, None)
        assert "em dashes" in prompt.lower() or "em dash" in prompt.lower()
        assert "leverage" in prompt.lower()
        assert template.name in prompt
        assert template.tone_directive in prompt

    def test_system_prompt_includes_voice_directives(self):
        gen = DraftGenerator(llm=_mock_llm(), db_conn=None)
        template = TEMPLATES[0]
        voice = EditorialVoice(
            amplified_types={"TECHNIQUE": 2},
            suppressed_types={"OPINION": 1},
        )
        prompt = gen._build_system_prompt(template, voice, None)
        assert "TECHNIQUE" in prompt
        assert "OPINION" in prompt

    def test_user_prompt_includes_atom_content(self):
        gen = DraftGenerator(llm=_mock_llm(), db_conn=None)
        template = TEMPLATES[0]
        atoms = [
            _atom(AtomType.TECHNIQUE, "use pytest fixtures for setup"),
            _atom(AtomType.METRIC, "reduced test time by 40%"),
        ]
        prompt = gen._build_user_prompt(atoms, template)
        assert "[TECHNIQUE]" in prompt
        assert "[METRIC]" in prompt
        assert "use pytest fixtures for setup" in prompt
        assert "reduced test time by 40%" in prompt

    def test_user_prompt_references_template(self):
        gen = DraftGenerator(llm=_mock_llm(), db_conn=None)
        template = TEMPLATES[0]
        atoms = [_atom(AtomType.TECHNIQUE, "test")]
        prompt = gen._build_user_prompt(atoms, template)
        assert template.name in prompt


# ---------------------------------------------------------------------------
# Test: append_to_post_queue
# ---------------------------------------------------------------------------

class TestPostQueue:
    def test_appends_to_file(self, tmp_path: Path):
        queue_file = tmp_path / "post-queue.md"
        draft = Draft(
            id="d-1",
            collection_id="c-1",
            content="Check out this new pattern for async error handling.",
        )
        append_to_post_queue(draft, queue_file)
        text = queue_file.read_text()
        assert "- [ ]" in text
        assert "Check out this new pattern for async error handling." in text

    def test_creates_file_if_missing(self, tmp_path: Path):
        queue_file = tmp_path / "subdir" / "queue.md"
        draft = Draft(id="d-2", collection_id="c-2", content="Post content.")
        append_to_post_queue(draft, queue_file)
        assert queue_file.exists()

    def test_appends_multiple(self, tmp_path: Path):
        queue_file = tmp_path / "queue.md"
        for i in range(3):
            draft = Draft(id=f"d-{i}", collection_id="c-1", content=f"Post {i}")
            append_to_post_queue(draft, queue_file)
        lines = queue_file.read_text().strip().split("\n")
        assert len(lines) == 3
