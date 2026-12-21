"""Draft template registry and selector."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from social_cove.models.atom import Atom, AtomType
from social_cove.models.collection import ArcType, Collection


@dataclass
class DraftTemplate:
    id: str
    name: str
    arc_types: list[ArcType]
    min_atoms: int
    max_atoms: int
    progression_pattern: str
    structure: str
    tone_directive: str


TEMPLATES: list[DraftTemplate] = [
    DraftTemplate(
        id="problem_solution",
        name="Problem > Solution",
        arc_types=[ArcType.FLASH, ArcType.STANDARD],
        min_atoms=2,
        max_atoms=5,
        progression_pattern="problem-solution",
        structure="Hook: {problem_statement}\nBody: {solution_narrative}\nCloser: {takeaway}",
        tone_directive="Direct, specific. Name the actual tools/techniques. No hedging.",
    ),
    DraftTemplate(
        id="evolution_arc",
        name="Evolution Arc",
        arc_types=[ArcType.STANDARD, ArcType.SAGA],
        min_atoms=3,
        max_atoms=8,
        progression_pattern="evolution",
        structure="Hook: {where_started}\nJourney: {key_changes}\nCurrent: {where_now}\nInsight: {what_learned}",
        tone_directive="Reflective but concrete. Each stage needs specific evidence.",
    ),
    DraftTemplate(
        id="comparison",
        name="A vs B Comparison",
        arc_types=[ArcType.FLASH, ArcType.STANDARD],
        min_atoms=2,
        max_atoms=4,
        progression_pattern="comparison",
        structure="Hook: {framing_question}\nOption A: {option_a_evidence}\nOption B: {option_b_evidence}\nVerdict: {recommendation}",
        tone_directive="Balanced but opinionated. State your actual preference.",
    ),
    DraftTemplate(
        id="metric_highlight",
        name="Metric / Result Spotlight",
        arc_types=[ArcType.FLASH],
        min_atoms=1,
        max_atoms=3,
        progression_pattern="metric",
        structure="Hook: {metric_statement}\nContext: {what_and_why}\nCloser: {implication}",
        tone_directive="Lead with the number. Provide enough context to be credible.",
    ),
    DraftTemplate(
        id="frustration_to_fix",
        name="Frustration > Fix",
        arc_types=[ArcType.FLASH, ArcType.STANDARD],
        min_atoms=2,
        max_atoms=5,
        progression_pattern="frustration-fix",
        structure="Hook: {frustration_hook}\nContext: {what_broke}\nFix: {what_worked}\nLesson: {generalization}",
        tone_directive="Honest frustration, not whining. The fix is the payload.",
    ),
    DraftTemplate(
        id="technique_spotlight",
        name="Technique Deep-Dive",
        arc_types=[ArcType.STANDARD, ArcType.SAGA],
        min_atoms=3,
        max_atoms=6,
        progression_pattern="technique",
        structure="Hook: {technique_name_and_claim}\nSetup: {when_to_use}\nDetails: {how_it_works}\nEvidence: {concrete_results}",
        tone_directive="Authoritative. Assume the reader is technical. Skip the basics.",
    ),
    DraftTemplate(
        id="hot_take",
        name="Hot Take / Opinion",
        arc_types=[ArcType.FLASH],
        min_atoms=1,
        max_atoms=3,
        progression_pattern="opinion",
        structure="Hook: {provocative_claim}\nSupport: {evidence_from_experience}\nQualifier: {when_this_doesnt_apply}",
        tone_directive="Confident but not arrogant. The qualifier shows depth.",
    ),
    DraftTemplate(
        id="saga_retrospective",
        name="Saga Retrospective",
        arc_types=[ArcType.SAGA],
        min_atoms=5,
        max_atoms=10,
        progression_pattern="retrospective",
        structure="Hook: {scope_statement}\nTimeline: {key_milestones}\nTurning Points: {pivots}\nOutcome: {current_state}\nWisdom: {transferable_lessons}",
        tone_directive="Long-form thread-worthy. Each milestone is specific and dated.",
    ),
]


def _score_template(template: DraftTemplate, atoms: list[Atom]) -> int:
    """Score a candidate template by how well it fits the atom composition.

    Higher score = better fit. Base score is 0; pattern-specific bonuses are
    added when the atom types match what the template expects.
    """
    type_counts: dict[AtomType, int] = {}
    for atom in atoms:
        type_counts[atom.atom_type] = type_counts.get(atom.atom_type, 0) + 1

    has_frustration = AtomType.FRUSTRATION in type_counts
    has_metric = AtomType.METRIC in type_counts
    has_opinion = AtomType.OPINION in type_counts
    has_decision = AtomType.DECISION in type_counts
    has_technique = AtomType.TECHNIQUE in type_counts

    decision_options = type_counts.get(AtomType.DECISION, 0)

    # Calculate time span in days if atoms have created_at
    time_span_days = 0
    dates: list[datetime] = []
    for atom in atoms:
        if atom.created_at:
            try:
                dt = datetime.fromisoformat(atom.created_at)
                dates.append(dt)
            except (ValueError, TypeError):
                pass
    if len(dates) >= 2:
        dates.sort()
        time_span_days = (dates[-1] - dates[0]).days

    score = 0
    pattern = template.progression_pattern

    if pattern == "frustration-fix" and has_frustration and len(type_counts) > 1:
        score += 10

    if pattern == "metric" and has_metric:
        score += 10

    if pattern == "comparison" and has_decision and decision_options >= 2:
        score += 10

    if pattern in ("evolution", "retrospective") and time_span_days > 7 and len(atoms) >= 5:
        score += 10

    if pattern == "opinion" and has_opinion:
        score += 10

    # Technique-dominant fallback
    technique_count = type_counts.get(AtomType.TECHNIQUE, 0)
    if pattern == "technique" and has_technique and technique_count >= len(atoms) / 2:
        score += 5

    # Problem-solution as generic fallback (mild bonus for mixed types)
    if pattern == "problem-solution" and len(type_counts) >= 2:
        score += 3

    return score


def select_template(collection: Collection, atoms: list[Atom]) -> DraftTemplate:
    """Pick the best DraftTemplate for a collection and its atoms.

    Filters by arc_type and atom count, then scores candidates by how well
    the atom composition matches each template's expected pattern.
    """
    arc = collection.arc_type
    atom_count = len(atoms)

    # Filter: arc_type match AND atom count within range
    candidates = [
        t
        for t in TEMPLATES
        if arc in t.arc_types and t.min_atoms <= atom_count <= t.max_atoms
    ]

    if not candidates:
        # Fallback: any template matching arc_type (ignore atom count)
        candidates = [t for t in TEMPLATES if arc in t.arc_types]

    if not candidates:
        # Ultimate fallback
        return TEMPLATES[0]

    # Score and sort
    scored = [(t, _score_template(t, atoms)) for t in candidates]
    scored.sort(key=lambda pair: pair[1], reverse=True)

    return scored[0][0]
