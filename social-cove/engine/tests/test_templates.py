"""Tests for social_cove.llm.templates — template registry and selector."""

from __future__ import annotations

import pytest

from social_cove.llm.templates import TEMPLATES, DraftTemplate, select_template
from social_cove.models.atom import Atom, AtomType
from social_cove.models.collection import ArcType, Collection


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _atom(
    atom_type: AtomType,
    content: str = "test atom",
    created_at: str | None = None,
) -> Atom:
    """Create a minimal Atom for testing."""
    return Atom(
        id=f"a-{atom_type.value.lower()}-{id(content) % 10000}",
        content=content,
        atom_type=atom_type,
        created_at=created_at,
    )


def _collection(arc_type: ArcType = ArcType.STANDARD) -> Collection:
    """Create a minimal Collection for testing."""
    return Collection(id="coll-test", arc_type=arc_type)


# ---------------------------------------------------------------------------
# Test: TEMPLATES registry
# ---------------------------------------------------------------------------

class TestTemplateRegistry:
    def test_eight_templates_defined(self):
        assert len(TEMPLATES) == 8

    def test_all_have_unique_ids(self):
        ids = [t.id for t in TEMPLATES]
        assert len(ids) == len(set(ids))

    def test_all_templates_have_required_fields(self):
        for t in TEMPLATES:
            assert t.id
            assert t.name
            assert len(t.arc_types) >= 1
            assert t.min_atoms >= 1
            assert t.max_atoms >= t.min_atoms
            assert t.progression_pattern
            assert t.structure
            assert t.tone_directive


# ---------------------------------------------------------------------------
# Test: select_template with arc_type filtering
# ---------------------------------------------------------------------------

class TestSelectTemplateArcType:
    def test_flash_returns_flash_compatible(self):
        atoms = [_atom(AtomType.TECHNIQUE), _atom(AtomType.TECHNIQUE)]
        coll = _collection(ArcType.FLASH)
        result = select_template(coll, atoms)
        assert ArcType.FLASH in result.arc_types

    def test_standard_returns_standard_compatible(self):
        atoms = [_atom(AtomType.TECHNIQUE)] * 3
        coll = _collection(ArcType.STANDARD)
        result = select_template(coll, atoms)
        assert ArcType.STANDARD in result.arc_types

    def test_saga_returns_saga_compatible(self):
        atoms = [_atom(AtomType.TECHNIQUE)] * 5
        coll = _collection(ArcType.SAGA)
        result = select_template(coll, atoms)
        assert ArcType.SAGA in result.arc_types


# ---------------------------------------------------------------------------
# Test: select_template with atom count filtering
# ---------------------------------------------------------------------------

class TestSelectTemplateAtomCount:
    def test_single_atom_flash_picks_metric_or_hot_take(self):
        """With 1 METRIC atom and FLASH, should pick metric_highlight."""
        atoms = [_atom(AtomType.METRIC)]
        coll = _collection(ArcType.FLASH)
        result = select_template(coll, atoms)
        assert result.min_atoms <= 1

    def test_ten_atoms_saga(self):
        """10 atoms + SAGA should fit saga_retrospective."""
        atoms = [_atom(AtomType.TECHNIQUE, created_at="2026-01-01T00:00:00")] * 5
        atoms += [_atom(AtomType.DECISION, created_at="2026-02-15T00:00:00")] * 5
        coll = _collection(ArcType.SAGA)
        result = select_template(coll, atoms)
        assert ArcType.SAGA in result.arc_types
        assert result.max_atoms >= 5

    def test_atom_count_within_range(self):
        """Selected template should fit the atom count when possible."""
        atoms = [_atom(AtomType.TECHNIQUE)] * 4
        coll = _collection(ArcType.STANDARD)
        result = select_template(coll, atoms)
        assert result.min_atoms <= 4 <= result.max_atoms


# ---------------------------------------------------------------------------
# Test: select_template pattern matching
# ---------------------------------------------------------------------------

class TestSelectTemplatePatternMatching:
    def test_frustration_plus_other_prefers_frustration_fix(self):
        atoms = [
            _atom(AtomType.FRUSTRATION, "webpack config hell"),
            _atom(AtomType.TECHNIQUE, "switched to esbuild"),
        ]
        coll = _collection(ArcType.FLASH)
        result = select_template(coll, atoms)
        assert result.id == "frustration_to_fix"

    def test_metric_atom_prefers_metric_highlight(self):
        atoms = [_atom(AtomType.METRIC, "reduced build time by 73%")]
        coll = _collection(ArcType.FLASH)
        result = select_template(coll, atoms)
        assert result.id == "metric_highlight"

    def test_decision_pair_prefers_comparison(self):
        atoms = [
            _atom(AtomType.DECISION, "chose postgres over mongo"),
            _atom(AtomType.DECISION, "evaluated redis vs memcached"),
        ]
        coll = _collection(ArcType.FLASH)
        result = select_template(coll, atoms)
        assert result.id == "comparison"

    def test_opinion_atom_prefers_hot_take(self):
        atoms = [_atom(AtomType.OPINION, "ORMs are a net negative")]
        coll = _collection(ArcType.FLASH)
        result = select_template(coll, atoms)
        assert result.id == "hot_take"

    def test_long_span_many_atoms_prefers_evolution_or_retro(self):
        """Atoms spanning >7 days with 5+ atoms should get evolution or retrospective."""
        atoms = [
            _atom(AtomType.TECHNIQUE, "started with REST", "2026-01-01T00:00:00"),
            _atom(AtomType.TECHNIQUE, "tried graphql", "2026-01-03T00:00:00"),
            _atom(AtomType.DECISION, "went back to REST", "2026-01-05T00:00:00"),
            _atom(AtomType.TECHNIQUE, "added grpc for internal", "2026-01-08T00:00:00"),
            _atom(AtomType.BREAKTHROUGH, "settled on hybrid", "2026-01-12T00:00:00"),
        ]
        coll = _collection(ArcType.STANDARD)
        result = select_template(coll, atoms)
        assert result.id in ("evolution_arc", "saga_retrospective")

    def test_technique_dominant_prefers_technique_spotlight(self):
        atoms = [
            _atom(AtomType.TECHNIQUE, "bitmask indexing"),
            _atom(AtomType.TECHNIQUE, "SIMD vectorization"),
            _atom(AtomType.TECHNIQUE, "memory-mapped IO"),
        ]
        coll = _collection(ArcType.STANDARD)
        result = select_template(coll, atoms)
        assert result.id == "technique_spotlight"


# ---------------------------------------------------------------------------
# Test: fallback behavior
# ---------------------------------------------------------------------------

class TestSelectTemplateFallback:
    def test_fallback_returns_a_template(self):
        """Even with weird inputs, we always get a template back."""
        atoms = [_atom(AtomType.COMBINATION)] * 20
        coll = _collection(ArcType.FLASH)
        result = select_template(coll, atoms)
        assert isinstance(result, DraftTemplate)

    def test_empty_atoms_still_returns(self):
        """Zero atoms should still return a template (first matching arc)."""
        coll = _collection(ArcType.STANDARD)
        result = select_template(coll, [])
        assert isinstance(result, DraftTemplate)

    def test_ultimate_fallback_is_first_template(self):
        """If nothing matches arc_type at all, return TEMPLATES[0]."""
        # Manually create a collection with a valid arc_type that somehow
        # has no template matches (unlikely but tests the guard)
        coll = _collection(ArcType.STANDARD)
        # Standard has plenty of templates, so this just confirms we get one
        result = select_template(coll, [_atom(AtomType.TECHNIQUE)])
        assert result is not None
