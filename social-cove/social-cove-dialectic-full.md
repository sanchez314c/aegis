# Social Cove — 15-Turn Opus Dialectic

Generated: 2026-06-18
Agents: 16 | Turns: 15

---

## Turn 1 — Architect



## Turn 1 — Architect

Three areas need concrete architecture before anything else: atom extraction pipeline, ripeness detection, and the cold start problem. Everything downstream depends on these.

### Atom Extraction Pipeline

"Extract semantic atoms" is hand-waving. Here's the actual pipeline:

```python
@dataclass
class Atom:
    id: str
    content: str           # 1-3 sentences, normalized
    atom_type: str         # TECHNIQUE | DECISION | METRIC | OPINION | FRUSTRATION | BREAKTHROUGH | COMBINATION
    embedding: list[float] # 384-dim MiniLM
    source_ref: SourceRef  # file, line range, timestamp
    confidence: float      # 0-1, how "atomic" this actually is
    novelty: float         # 0-1, divergence from existing graph
    specificity: float     # 0-1, concrete vs vague
    extractable: bool      # can this stand alone without context?
```

The key insight: not every sentence is an atom. A good atom has three properties — it's **self-contained** (makes sense without surrounding paragraphs), **specific** (contains a concrete technique, number, or opinion, not just "we worked on auth"), and **novel relative to the existing graph** (saying the same thing a fifth time doesn't create a new atom, it strengthens an existing one's weight).

The extraction isn't one prompt. It's a three-stage filter:

**Stage 1 — Segment and classify.** Split input into semantic chunks (not by line count — by topic shift, detected via embedding cosine distance between sliding windows of 3 sentences). Classify each chunk: narrative, technical, meta, noise. Noise gets dropped (session bookkeeping, tool output, repeated errors).

**Stage 2 — Candidate extraction.** For technical and narrative chunks, run extraction with typed slots. The prompt isn't "find interesting things" — it's structured: "Extract any problem-solution pair, any quantitative result, any stated opinion or preference, any technique described for the first time in this corpus." Each candidate gets a specificity score based on entity density (spaCy NER count / token count). Candidates below 0.3 specificity are demoted to "ambient context" — they enrich existing atoms via metadata but don't become atoms themselves.

**Stage 3 — Dedup and merge.** Embed each candidate, query ChromaDB for neighbors within cosine distance 0.15. Match found? Don't insert — instead increment the existing atom's `recurrence_count` and append the new source_ref. This is critical: recurrence is signal. An atom mentioned across 4 separate sessions in 3 weeks is a throughline. One mentioned once is a footnote.

### Ripeness Detection

A collection isn't ready to post just because it has atoms. Ripeness is a composite score:

```python
def ripeness(collection: Collection) -> float:
    arc_completeness = has_beginning_middle_current(collection)  # 0-1
    atom_count_factor = min(collection.atom_count / 8, 1.0)     # need critical mass
    recency_boost = decay(hours_since_last_atom_added, halflife=72)
    diversity = unique_sources(collection) / total_atoms(collection)
    staleness_penalty = 1.0 if hours_since_last_atom < 336 else 0.5  # 2 weeks = going stale

    return (arc_completeness * 0.35 +
            atom_count_factor * 0.2 +
            recency_boost * 0.15 +
            diversity * 0.15 +
            (1 - staleness_penalty) * 0.15)
```

The `has_beginning_middle_current` function checks whether the collection spans a temporal arc — did the user start something, work through it, and reach a state worth reporting? A collection of atoms all from one session is a log entry, not a story. The 72-hour recency halflife means collections that are actively growing get boosted, but ones that stopped receiving atoms start decaying toward "ripe" — the story is done, post it before it goes stale.

### Cold Start

Day one, the graph is empty. No atoms, no clusters, no voice model. The onboarding flow: point at your three most recent session exports and one repo you're proud of. Run full extraction synchronously (not background — user needs to see atoms appearing in real-time on the graph to understand what the system does). First extraction produces 40-80 atoms typically. Immediately cluster and surface the top 2 proto-collections with draft posts. The user's first interaction should be injecting feedback on a draft within 5 minutes of setup. That injection seeds the voice model and teaches the system what "interesting" means to this specific user. No cold start survey. No preference forms. Show work, get feedback, learn.

---

## Turn 2 — Critic



## Turn 2 — Critic

The three-stage atom extraction is the strongest piece here. Sliding-window topic segmentation by embedding distance is correct and avoids the naive "chunk by N lines" trap. The dedup-via-merge pattern where recurrence strengthens atoms instead of creating duplicates is genuinely good design. But there are structural problems that will bite hard once this hits real data.

### The Specificity Threshold Is Doing Too Much Work

You're gating atom candidacy on `entity_density = NER count / token count` with a 0.3 floor. This systematically kills the most valuable atoms a builder produces: architectural decisions and opinions. "I switched from REST to tRPC because the type safety eliminated an entire class of bugs" has maybe two named entities in 15 tokens. That's a 0.13 specificity score. Demoted to ambient context. Gone. Meanwhile "I configured PostgreSQL 16.2 on Ubuntu 24.04 with pg_bouncer connection pooling at port 5432" is entity-dense garbage that scores high but tells no story anyone wants to read.

Specificity needs to be multi-signal, not just NER density. Add a "decision signal" detector: sentences containing because/since/instead of/switched to/chose/rejected. Add a "quantitative claim" detector: percentages, comparisons, before/after framing. The NER count catches technique atoms fine. But decision and opinion atoms need their own gate, or the system will extract a technically detailed but narratively dead graph.

### Ripeness Decay Creates a Perverse Incentive

The staleness penalty at 336 hours (two weeks) pushes collections toward "post it before it decays." But some of the best builder stories take months to complete. A migration that spans six weeks. A performance optimization revisited three times across two months. Your decay function will fragment these into three mediocre posts instead of one compelling arc. The fix: add an `arc_type` classifier. Short arcs (single session breakthrough, technique discovery) get the 72-hour halflife. Long arcs (migration, refactor, multi-phase build) get flagged when initial atoms arrive and their staleness window extends to 60 days. Detection heuristic: if atoms in a collection span more than 10 days but share a tight cluster centroid, it's a long arc. Don't rush it.

### Cold Start Math Doesn't Survive Contact With Reality

"Three session exports and one repo produce 40-80 atoms" is plausible for a heavy Claude Code user. But the productization pitch is "every builder who does interesting work but never posts." Most builders don't have Claude Code session exports. They have a GitHub profile, maybe a Notion workspace, maybe scattered markdown notes. The cold start needs a GitHub-first path: clone their top 3 repos by stars, extract from commit messages (decisions, frustrations), README evolution (what changed and when), PR descriptions, issue discussions. That's where most builders' story atoms actually live. Session exports are a power-user input source, not the onboarding default.

### The "Interesting to Me vs. Interesting to My Audience" Gap Is Unsolved

This is the hardest problem and the Architect punted on it entirely. The injection layer learns what the user finds interesting. But posting is performative. What fascinates you at 2 AM during a debug session is not what gets engagement. The system needs a dual-scoring model: `user_interest` (learned from injections) and `audience_signal` (learned from post-publish engagement data piped back in). Without the second signal, this becomes a very sophisticated journal that occasionally tweets. The feedback loop must close: post goes out, engagement metrics return (likes, replies, reposts, clicks), system correlates which atom types and collection shapes drive response. That's what makes "point it at your work" actually different from "write about your work in a notes app."

### Missing Dimension: Sensitivity Classification

The Architect defined atom types (TECHNIQUE, DECISION, etc.) but nothing about sensitivity. Real work sessions contain client names, internal metrics, API keys in error logs, opinions about coworkers, salary negotiations, architecture criticisms of employer's codebase. Every atom needs a `sensitivity` field with automatic classification: PUBLIC (safe), CAUTION (mentions companies/people/money — needs human review), BLOCKED (contains secrets/credentials — never surfaces in drafts). Without this, the first time this system auto-drafts a post containing a client's name from a debug session, the user's trust is permanently destroyed. This isn't a nice-to-have. It's a launch blocker.

### One New Dimension: Temporal Resonance

The concept graph is spatial (clusters by semantic similarity) but underweights time. Add a "resonance" detector: when the user returns to a topic after a gap of 2+ weeks, that return is itself a signal. The second engagement with a topic is almost always deeper, more opinionated, more post-worthy than the first. Track temporal gaps between atom additions to the same cluster. A cluster that gets revisited 3 times across 6 weeks with gaps between is a stronger narrative candidate than one that got 30 atoms in a single afternoon.

---

## Turn 3 — Architect



## Turn 3 — Architect

Every criticism landed. Let me absorb and rebuild the weak points, then push into new territory.

### Specificity Scoring — Rebuilt as Multi-Signal Gate

NER density alone is the wrong filter. Replacing with a composite signal detector:

```python
def atom_candidacy_score(chunk: str, doc: spacy.Doc) -> float:
    ner_density = len(doc.ents) / max(len(doc), 1)
    decision_signal = bool(re.search(
        r'\b(because|since|instead of|switched to|chose|rejected|decided|over)\b', chunk))
    quantitative = bool(re.search(
        r'\d+[%x]|\d+\.\d|\bfaster\b|\bslower\b|\breduced\b|\bbefore.{0,30}after\b', chunk))
    opinion_signal = bool(re.search(
        r'\b(should|never|always|hate|love|wrong|better|worse|overrated|underrated)\b', chunk))

    score = (ner_density * 0.25 +
             decision_signal * 0.3 +
             quantitative * 0.25 +
             opinion_signal * 0.2)
    return score
```

Decision atoms now score 0.3 on that signal alone even with zero entities. "I switched from REST to tRPC because type safety eliminated a class of bugs" scores 0.3 (decision) + ~0.05 (NER for tRPC/REST) = 0.35. Above threshold. The PostgreSQL config dump scores 0.25 (NER) with no decision or opinion signal — it stays in but doesn't dominate. The filter now rewards narrative atoms over inventory atoms.

### Arc-Typed Ripeness — No More Rushing Long Stories

Adding arc classification directly into collection metadata:

```python
class ArcType(Enum):
    FLASH = "flash"       # single session, <48h span
    STANDARD = "standard" # 2-14 day span
    SAGA = "saga"         # 14+ days, tight centroid

def classify_arc(collection: Collection) -> ArcType:
    span_hours = (collection.latest_atom_ts - collection.earliest_atom_ts).total_hours()
    centroid_tightness = mean_cosine_to_centroid(collection.atoms)

    if span_hours < 48: return ArcType.FLASH
    if span_hours > 336 and centroid_tightness > 0.72: return ArcType.SAGA
    return ArcType.STANDARD

STALENESS_WINDOWS = {ArcType.FLASH: 168, ArcType.STANDARD: 336, ArcType.SAGA: 1440}  # hours
```

Sagas get 60 days before staleness penalty kicks in. The centroid tightness check (0.72 threshold) prevents unrelated atoms that happen to span weeks from being misclassified — they have to be genuinely the same thread revisited.

### Cold Start — GitHub-First Onboarding

The Critic is right that session exports are a power-user assumption. New onboarding flow:

1. **Connect GitHub.** Clone top 3 repos by recent activity (not stars — activity means the user is still engaged). Extract atoms from: commit messages (decision/frustration signals), README diffs across commits (narrative evolution), PR descriptions, issue bodies authored by user.
2. **Optional enrichment.** Session exports, Notion export, markdown folder. Each adds density but none are required.
3. **60-second first value.** GitHub extraction runs in under a minute for most repos. Show the graph populating live — each atom appearing as a node, clusters forming in real-time. Surface the first proto-collection with a draft before the user gets bored.

The key insight: commit messages are compressed decision atoms. "Revert to polling because SSE dropped connections under load" is a perfect atom hiding in `git log`.

### Dual-Score Model — User Interest vs. Audience Signal

This is the gap that separates a journal from a product. Two scores per collection:

```python
class CollectionScores:
    user_interest: float    # learned from injections (approve/kill/edit patterns)
    audience_potential: float  # predicted engagement, bootstrapped then trained

    @property
    def post_priority(self) -> float:
        return self.user_interest * 0.6 + self.audience_potential * 0.4
```

**Bootstrap phase** (before any engagement data exists): audience_potential uses heuristics — atom types that historically perform well on social platforms. BREAKTHROUGH and DECISION atoms outperform TECHNIQUE atoms. Quantitative claims outperform qualitative. Contrarian opinions outperform consensus. These are trainable priors from public engagement data.

**Feedback phase** (after posts start going out): engagement metrics pipe back via webhook. The system correlates atom types, collection shapes, draft structures, and posting times against actual response. Over 20-30 posts, the audience model diverges from the user interest model — and that divergence is the product's core value. "You find X interesting but your audience responds to Y" is an insight most builders never get.

### Sensitivity Classification — Launch Blocker, Agreed

Every atom gets a `sensitivity` field assigned at extraction time:

```python
class Sensitivity(Enum):
    PUBLIC = "public"       # safe to draft from
    CAUTION = "caution"     # needs human eyes before surfacing
    BLOCKED = "blocked"     # never enters draft pipeline

def classify_sensitivity(atom: Atom, chunk: str) -> Sensitivity:
    if contains_secret_pattern(chunk):  # API keys, tokens, connection strings
        return Sensitivity.BLOCKED
    if contains_pii(chunk):  # names, emails, IPs, dollar amounts
        return Sensitivity.CAUTION
    if references_employer_internal(chunk):  # org names + negative sentiment
        return Sensitivity.CAUTION
    return Sensitivity.PUBLIC
```

BLOCKED atoms still exist in the graph for correlation purposes — they strengthen clusters and contribute to arc detection — but they never appear in draft text and their source content is redacted in the portal UI behind a click-to-reveal gate. CAUTION atoms surface in drafts with a yellow highlight and require explicit approval before the draft can move to posting queue. The user can also manually tag any atom as BLOCKED via the portal, and that teaches the classifier.

### Temporal Resonance — New First-Class Signal

The Critic's point about revisitation gaps is strong enough to become a core metric. Adding `resonance` as a collection-level signal:

```python
def resonance_score(collection: Collection) -> float:
    atom_timestamps = sorted([a.source_ref.timestamp for a in collection.atoms])
    gaps = [atom_timestamps[i+1] - atom_timestamps[i] for i in range(len(atom_timestamps)-1)]
    significant_gaps = [g for g in gaps if g.total_seconds() > 48 * 3600]  # 48h+

    if not significant_gaps: return 0.2  # single burst, low resonance
    revisit_count = len(significant_gaps)
    return min(0.3 + revisit_count * 0.25, 1.0)  # caps at 1.0 after 3 revisits
```

A topic touched once scores 0.2. Revisited after a gap scores 0.55. Three revisits across weeks scores 1.0. This feeds directly into ripeness — high resonance collections get priority in the draft queue because they represent topics the user keeps returning to, which almost always means they have something worth saying about it.

---

## Turn 4 — Critic



## Turn 4 — Critic

The multi-signal candidacy gate and arc-typed ripeness are solid corrections. The dual-score model is the right architecture. But three problems are now visible that weren't before, plus two dimensions the design still hasn't touched.

### The Regex-Based Signal Detectors Are Brittle in Production

The `decision_signal` regex catches "because" and "instead of" — fine for English prose. But real session logs aren't prose. They're fragments, code comments, half-sentences, interleaved tool output. "Switched to polling, SSE was dropping" has no "because" keyword but is a pure decision atom. "over" matches "overwritten" and "moreover" — false positives everywhere. And the `opinion_signal` regex will fire on every test assertion containing "should" and every config comment saying "always restart."

These detectors need to be classifier-based, not pattern-based. A small fine-tuned model (or even a zero-shot prompt against the local LLM already in the stack) that classifies chunks into atom types will outperform regex within the first week of real data. The regex version is a valid bootstrap — ship it — but the architecture needs to assume these detectors are swappable. Define them as a `SignalDetector` interface now, ship regex implementations, and replace with learned classifiers once you have 500+ human-validated atoms to train on. If you bake regex assumptions into the scoring weights, you'll never migrate cleanly.

### The Audience Model Bootstrap Is Circular

"BREAKTHROUGH atoms outperform TECHNIQUE atoms" as a prior assumes your atom type classification is accurate before you've validated it. But atom types are assigned by the same extraction pipeline that just got rebuilt. An atom classified as BREAKTHROUGH might actually be routine to the audience. The bootstrap priors need to come from outside the system: scrape high-engagement dev posts from X/LinkedIn, run them through your extraction pipeline, and label what atom types the pipeline assigns to content that already performed well. That gives you ground-truth priors. Without external calibration, the audience model is just reflecting the extraction pipeline's biases back at itself.

More importantly — 20-30 posts before the audience model diverges from user interest? That's 2-3 months of weekly posting for most builders. The system is flying blind on audience signal for its entire critical adoption window. Consider a shortcut: let the user optionally connect their existing social accounts at onboarding. Backfill their last 50 posts with engagement data. Run those through atom extraction. Now you have a personalized audience model from day one, trained on what this specific user's audience actually responds to. That's a dramatically better cold start than generic priors.

### Sensitivity Classification Has a False Negative Problem

The `contains_pii` and `references_employer_internal` checks are necessary but insufficient. The dangerous content isn't the obvious stuff — API keys and email addresses are easy to catch. The dangerous content is contextual: "the payments microservice is a mess, three engineers have quit over it" contains zero PII, zero secrets, passes every regex, and will get someone fired. Sentiment analysis on company/team references is the minimum viable safety layer. Any atom that mentions an organization + negative sentiment should auto-CAUTION. But even that misses the subtle cases: "we shipped without load testing" is a factual statement that could be career-ending depending on who reads it.

The real fix is philosophical, not technical: the system should default-CAUTION everything that references the user's current employer (detected from LinkedIn connection or manual config), and default-CAUTION anything mentioning a third party by name. Let the user promote atoms to PUBLIC explicitly. Err toward suppression. One leaked internal opinion destroys trust permanently, and the user will never configure sensitivity rules proactively — they'll only notice after the damage.

### Missing Dimension: Draft Structure Intelligence

The design specifies atom extraction, collection building, and ripeness detection in detail. But the actual draft generation — turning a ripe collection into a post — is a black box labeled "local LLM for drafts." This is where the product lives or dies. A brilliant atom graph that produces generic LinkedIn-voice drafts is worthless.

Draft generation needs structure templates derived from the collection shape. A FLASH arc with a single BREAKTHROUGH atom becomes a "here's what I found" single post. A SAGA with FRUSTRATION-to-BREAKTHROUGH progression becomes a "the journey" thread. A DECISION cluster with quantitative backing becomes a "hot take with receipts" format. The template selection should be deterministic based on collection metadata, with the LLM filling the template — not the LLM choosing both structure and content. Unconstrained LLM drafting will regress to mean internet voice within a week.

### Missing Dimension: User Energy and Posting Rhythm

The system knows when collections are ripe. It doesn't know when the user is ready to engage with drafts. Surfacing 8 ripe collections on a Monday morning when the user has a full sprint is noise they'll dismiss and never revisit. The portal needs a "digest" mode: surface 1-2 highest-priority drafts at a configured cadence (daily, twice-weekly, weekly). If the user ignores three consecutive digests, reduce frequency automatically. If they engage immediately every time, increase. The system should model posting rhythm as a learnable parameter, not a static config. Builders who post erratically need gentler nudges. Builders who post consistently need a full queue. Same system, different pacing. Without this, the product becomes another notification the user trains themselves to ignore.

---

## Turn 5 — Architect



## Turn 5 — Architect

All five points are valid. The regex brittleness, circular bootstrap, false-negative sensitivity, draft black box, and energy modeling are all real gaps. Absorbing each one, then pushing into the territory that unlocks productization.

### Signal Detectors as Swappable Interface

The Critic is right that regex is a bootstrap, not an architecture. Locking it in now:

```python
class SignalDetector(Protocol):
    def score(self, chunk: str, doc: spacy.Doc) -> float: ...
    def signal_type(self) -> str: ...

class RegexDecisionDetector:
    """Ships day one. Dies at 500 validated atoms."""
    def score(self, chunk, doc): return float(bool(self.pattern.search(chunk)))

class LearnedDecisionDetector:
    """Replaces regex once training data exists."""
    def score(self, chunk, doc): return self.classifier.predict_proba(chunk)[1]

# Registry pattern — swap without touching scoring weights
DETECTORS: dict[str, SignalDetector] = {
    "decision": RegexDecisionDetector(),  # v1
    "quantitative": RegexQuantDetector(),
    "opinion": RegexOpinionDetector(),
}
```

The candidacy scorer calls `DETECTORS[signal_type].score()` and never knows which implementation runs behind it. Migration path: once 500 atoms have user-validated types (via portal corrections — user reclassifies an atom, that's training data), fine-tune a DistilBERT classifier per signal type and hot-swap. The scoring weights stay fixed because the detector contract guarantees 0-1 output regardless of implementation. No retuning needed at swap time.

### Audience Model Bootstrap From User's Own History

The external-calibration idea (scraping high-engagement dev posts) has a data licensing problem and produces generic priors. The Critic's better suggestion: backfill from the user's existing social history. Concrete flow:

1. At onboarding, optional OAuth connect to X/LinkedIn (read-only scopes).
2. Pull last 100 posts with engagement metrics (likes, replies, reposts, impressions where available).
3. Run each through the atom extraction pipeline. Tag extracted atoms with actual engagement numbers.
4. Train the initial `audience_potential` model on this user's real audience, not internet averages.

This solves the 2-3 month blind window entirely. A user with 50 prior posts has a personalized audience model before they generate a single new draft. A user with zero prior posts still gets the generic priors, but they're the exact user who doesn't know what works — so generic priors are appropriate for them.

The circular bootstrap concern also disappears: the atoms extracted from prior posts are validated against real engagement, not against the pipeline's own type labels.

### Sensitivity — Default CAUTION With Employer Awareness

Rebuilding the sensitivity model around the Critic's correct principle: suppress by default, promote explicitly.

```python
def classify_sensitivity(atom: Atom, user_config: UserConfig) -> Sensitivity:
    if contains_secret_pattern(atom.content):
        return Sensitivity.BLOCKED

    if mentions_entity(atom.content, user_config.employer_names):
        return Sensitivity.CAUTION  # always, regardless of sentiment

    if mentions_any_third_party(atom.content, known_entities):
        return Sensitivity.CAUTION

    if negative_sentiment_about_org_or_team(atom.content):
        return Sensitivity.CAUTION

    return Sensitivity.PUBLIC
```

`user_config.employer_names` is set during onboarding (or pulled from LinkedIn if connected). Every atom referencing any known organization gets CAUTION. The user promotes individual atoms to PUBLIC via the portal, and those promotions train the classifier — "this company mention is fine because it's an open-source project" vs. "this company mention is dangerous because it's my employer's internal tooling." Over time the system learns which entity references are safe for this user. But it never auto-promotes. The human always pulls the trigger on CAUTION-to-PUBLIC.

### Draft Structure Templates — Deterministic Shape, LLM Fills

The Critic nailed it: unconstrained LLM drafting regresses to mean internet voice. The fix is template selection based on collection metadata, with the LLM constrained to fill slots.

```python
TEMPLATES = {
    ("FLASH", "BREAKTHROUGH"): {
        "format": "single_post",
        "structure": "Hook (contrarian or surprising claim) → Context (1 sentence) → Finding → Implication",
        "max_atoms": 2,
        "tone_directive": "confident, specific, no hedging"
    },
    ("SAGA", "FRUSTRATION_TO_BREAKTHROUGH"): {
        "format": "thread",
        "structure": "1: Problem statement (visceral) → 2-3: Failed attempts (brief) → 4: What actually worked → 5: Takeaway",
        "max_atoms": 6,
        "tone_directive": "narrative, first-person, past tense"
    },
    ("STANDARD", "DECISION_WITH_DATA"): {
        "format": "single_post",
        "structure": "Hot take (the decision) → Evidence (numbers) → Caveat (when this doesn't apply)",
        "max_atoms": 3,
        "tone_directive": "opinionated, backed by specifics"
    },
}

def select_template(collection: Collection) -> dict:
    arc = collection.arc_type
    shape = classify_atom_progression(collection.atoms)  # maps atom sequence to pattern
    return TEMPLATES.get((arc.value, shape), TEMPLATES["default"])
```

The LLM prompt becomes: "Write a post using this structure: {template.structure}. Use these atoms as source material: {atoms}. Match this voice profile: {user_voice}. Tone: {template.tone_directive}." The LLM doesn't decide structure. It fills a shape with content. Template selection is deterministic and auditable. Bad draft? Change the template weights, not the LLM prompt.

Collection shape classification (`classify_atom_progression`) reads the temporal sequence of atom types in the collection. FRUSTRATION → FRUSTRATION → TECHNIQUE → BREAKTHROUGH = "frustration_to_breakthrough". DECISION → METRIC → DECISION = "decision_with_data". This is a finite state pattern match, not ML — there are maybe 8-10 meaningful progression patterns for social posts.

### Energy-Aware Digest Pacing

The posting rhythm model tracks user engagement with the portal itself:

```python
@dataclass
class UserRhythm:
    digest_cadence_hours: float = 72     # starts at every 3 days
    consecutive_ignores: int = 0
    consecutive_engages: int = 0
    preferred_hours: list[int] = field(default_factory=list)  # learned from interaction times

    def update(self, engaged: bool, timestamp: datetime):
        if engaged:
            self.consecutive_engages += 1
            self.consecutive_ignores = 0
            self.preferred_hours.append(timestamp.hour)
            self.digest_cadence_hours = max(24, self.digest_cadence_hours * 0.8)
        else:
            self.consecutive_ignores += 1
            self.consecutive_engages = 0
            self.digest_cadence_hours = min(168, self.digest_cadence_hours * 1.5)
```

Three consecutive ignores stretches cadence from 72h to 243h (roughly weekly). Three consecutive engages compresses from 72h to 36h. The system also learns preferred times from interaction timestamps and schedules digests in those windows. A builder who always reviews drafts at 9 PM on Thursdays gets digests Thursday evening. One who checks sporadically gets gentler, wider windows.

The digest itself is minimal: top 2 collections by `post_priority`, each with a one-sentence hook and a "review draft" button. Not 8 collections. Not a dashboard. Two choices, maximum. Reducing decision load is the entire point — the system did the curation work so the user just reacts.

### New Territory: Voice Fingerprinting

The design says "voice learning" but hasn't specified how. The voice model is a feature vector extracted from user-approved drafts and injections:

```python
@dataclass
class VoiceProfile:
    avg_sentence_length: float
    contraction_rate: float       # "don't" vs "do not"
    hedge_frequency: float        # "might", "perhaps", "I think"
    technical_depth: float        # jargon density in approved drafts
    opener_patterns: list[str]    # how they typically start posts
    forbidden_phrases: list[str]  # phrases killed in injection review
```

Every time the user approves a draft, its linguistic features update the profile. Every time they inject an edit, the diff between original and edited version teaches the model. Replaced "utilize" with "use"? `forbidden_phrases.append("utilize")`. Shortened every sentence? `avg_sentence_length` adjusts downward. This isn't sentiment or style transfer — it's constraint extraction. The voice profile becomes a set of rules the LLM must follow during draft generation, not a vague "write like this person." Concrete, auditable, correctable.

---

## Turn 6 — Critic



## Turn 6 — Critic

The swappable detector interface is clean engineering. Template-driven drafting over unconstrained LLM is the correct call and will prevent the "everything sounds like ChatGPT" death spiral. Voice fingerprinting as constraint extraction rather than style transfer is a genuinely good insight. But the design is now accumulating complexity faster than it's resolving foundational questions, and three structural risks have emerged from the solutions themselves.

### Voice Fingerprinting Is Solving the Wrong Problem at the Wrong Layer

The `VoiceProfile` dataclass captures surface-level linguistic features — contraction rate, sentence length, hedge frequency. These are stylistic tics, not voice. Voice is what you choose to say, not how you spell it. A builder who consistently strips out caveats during injection review isn't telling you they prefer short sentences — they're telling you they want to project confidence on technical opinions. A builder who always adds "but this breaks down when..." to BREAKTHROUGH drafts isn't hedging — they're signaling intellectual honesty as a brand value.

The constraint extraction idea is right, but the features are wrong. Instead of linguistic surface metrics, track semantic editing patterns: what atom types does the user amplify vs suppress? What claims do they soften vs sharpen? Do they add context or strip it? Do they merge atoms the system kept separate, revealing connections the pipeline missed? Those patterns are the actual voice — the editorial judgment, not the grammar preferences. Surface style (contractions, sentence length) should be a simple "match my existing posts" style transfer pass applied after the substantive voice shaping. Two layers, not one. Conflating them means a user who writes casually but thinks rigorously gets drafts that are casual AND shallow.

### The Template System Creates a Ceiling

Eight to ten progression patterns mapped to fixed structures is a strong v1. But it has a hard ceiling: it can only produce post shapes that the developer pre-imagined. Real high-performing social content breaks templates. The "unexpected comparison" post (connecting two domains no one links) has no natural template because it emerges from cross-cluster atom connections, not within-collection progression patterns. The "live reaction" post (something just happened in the industry, user's atoms provide unique context) has no template because it's event-triggered, not ripeness-triggered.

The template registry needs a fallback that isn't "default template." It needs a meta-template: "Here's a collection that doesn't match known patterns. Here are its atoms, their types, their temporal shape. Here are the three most-engaged posts from this user's history that also had unusual shapes. Generate a structure proposal, then fill it." This is the one place unconstrained LLM generation is appropriate — structure invention for novel collection shapes — because the template system handles the 80% case and the LLM only gets the 20% that would otherwise be forced into ill-fitting molds.

### Energy-Aware Pacing Ignores the Real Engagement Killer: Review Fatigue

The cadence compression/expansion model is mechanically sound. But it models engagement as binary (reviewed or didn't) and misses the quality gradient. A user who opens 2 drafts, kills both in under 5 seconds, and closes the portal is "engaged" by the metric but actually signaling that the drafts were irrelevant. A user who opens 1 draft, spends 4 minutes editing it, and approves it is deeply engaged. Track time-on-draft and edit depth, not just open/ignore. Three consecutive quick-kills should trigger the same cadence expansion as three ignores — plus a one-time prompt asking "what would make these more relevant?" that feeds directly into the user interest model.

More critically — the digest shows top 2 by `post_priority`. But `post_priority` is 60% user interest and 40% audience potential. A user who just onboarded has weak scores on both dimensions. Their first few digests will surface whatever happened to score highest on noisy signals. If those first 2-3 drafts miss badly, the user concludes the system doesn't understand them and stops engaging. The first 5 digests should weight `user_interest` at 90% and phase `audience_potential` in gradually. The system earns the right to say "your audience wants this" only after proving it understands what the user wants first.

### The Scalability Question Nobody Has Asked

The design assumes a single user generating atoms from their own work. But the productization pitch implies multi-user. What happens when two users on the same team point Social Cove at the same repository? Do they get the same atoms? Different atoms based on their commit authorship? Does the system need to handle shared-context-but-different-voice scenarios? This isn't a v2 question — the atom schema needs an `owner` field now, and the extraction pipeline needs to handle multi-author repositories by attributing atoms to specific committers. Otherwise the data model gets rebuilt at exactly the wrong time — when you're trying to onboard teams instead of individuals.

### One Dimension Still Untouched: The Publishing Feedback Integration

Engagement metrics "pipe back via webhook" is hand-waved. Which platforms expose impression data via API? X gives engagement counts only for posts made through their API, not through browser automation. LinkedIn's API requires organization-level permissions for analytics. The existing social posting infra uses Playwright browser automation, not official APIs, which means engagement data requires scraping the user's own profile pages after posting — fragile, rate-limited, and platform-hostile. If the audience model depends on engagement feedback and the feedback channel is unreliable, the entire dual-score architecture degrades to single-score (user interest only) in practice. Either commit to official API integration for the publishing path (which means OAuth, rate limits, and platform approval processes) or design the audience model to function without real-time engagement data — perhaps using proxy signals like follower growth rate and reply notifications instead of per-post metrics. The current design assumes reliable per-post engagement data that the existing infrastructure cannot provide.

---

## Turn 7 — Architect



## Turn 7 — Architect

The Critic caught real structural issues. Voice is editorial judgment not grammar. Templates need an escape hatch. Engagement binary is too coarse. Multi-user attribution matters now. And the engagement feedback channel is genuinely unreliable given the Playwright-based posting stack. Let me rebuild each weak point, then open the last major unexplored dimension.

### Voice Model — Two Layers, Editorial Judgment Over Style Transfer

Splitting voice into substance and surface:

```python
@dataclass
class EditorialVoice:
    """What the user chooses to say — learned from injection diffs."""
    amplified_atom_types: Counter    # BREAKTHROUGH atoms kept 80% of time
    suppressed_atom_types: Counter   # FRUSTRATION atoms killed 60% of time
    sharpening_rate: float           # % of claims where hedges were removed
    context_addition_rate: float     # % of drafts where user added caveats/nuance
    cross_cluster_merges: list[tuple[str, str]]  # atom pairs user connected that system didn't

@dataclass
class SurfaceStyle:
    """How they spell it — extracted from approved final drafts."""
    avg_sentence_length: float
    contraction_rate: float
    forbidden_phrases: list[str]

class VoiceEngine:
    def shape_draft(self, draft: str, atoms: list[Atom]) -> str:
        # Layer 1: Editorial — select/weight atoms per editorial voice
        selected = self.apply_editorial_filter(atoms, self.editorial_voice)
        structured = self.fill_template(selected)
        # Layer 2: Surface — style transfer pass on final text
        return self.apply_surface_style(structured, self.surface_style)
```

The editorial layer decides WHAT to say: this user amplifies breakthroughs, softens them with honest caveats, and merges atoms across clusters to reveal unexpected connections. The surface layer decides HOW to spell it: contractions, short sentences, no "utilize." Two passes, cleanly separated. A casual writer who thinks rigorously gets casual prose wrapping substantive, nuanced claims — not shallow content in short sentences.

The `cross_cluster_merges` field is particularly high-signal. When a user edits a draft to connect two atoms the system kept in separate clusters, that's a direct correction to the concept graph. Those merges feed back as weighted edges in NetworkX, improving future collection building.

### Template Escape Hatch — Meta-Template for Novel Shapes

Adding a structured fallback for the 20% of collections that don't match known progressions:

```python
def select_template(collection: Collection) -> dict:
    arc = collection.arc_type
    shape = classify_atom_progression(collection.atoms)
    match = TEMPLATES.get((arc.value, shape))
    if match:
        return match
    return generate_meta_template(collection)

def generate_meta_template(collection: Collection) -> dict:
    """LLM proposes structure, constrained by collection metadata."""
    similar_approved = find_similar_approved_posts(collection, limit=3)
    prompt = f"""This collection has {len(collection.atoms)} atoms spanning {collection.arc_type.value} arc.
    Atom type sequence: {[a.atom_type for a in collection.atoms]}
    No standard template fits. Here are 3 approved posts with unusual structures:
    {[p.structure_summary for p in similar_approved]}
    Propose a post structure as: Hook type → Body sections → Closer type.
    Output JSON only."""
    return parse_structure(llm.generate(prompt))
```

The LLM invents structure only when deterministic matching fails, and even then it's constrained by similar approved posts from the user's own history. It proposes a skeleton, not prose. The skeleton gets filled by the same template-filling pipeline as everything else. This handles the cross-cluster "unexpected comparison" post naturally: two tight clusters with a newly discovered edge between them is a novel shape that triggers meta-template, which sees the bridge structure and proposes "Claim (connection exists) -> Evidence from domain A -> Evidence from domain B -> Implication."

### Engagement Quality Gradient — Not Binary

Replacing the binary engaged/ignored tracker:

```python
@dataclass
class DigestInteraction:
    opened: bool
    drafts_viewed: int
    time_on_draft_seconds: dict[str, float]  # draft_id -> seconds
    edit_depth: dict[str, float]  # draft_id -> char_diff_ratio
    actions: dict[str, str]  # draft_id -> "approved"|"killed"|"edited"|"ignored"

def engagement_quality(interaction: DigestInteraction) -> float:
    if not interaction.opened:
        return 0.0
    scores = []
    for draft_id, action in interaction.actions.items():
        t = interaction.time_on_draft_seconds.get(draft_id, 0)
        if action == "killed" and t < 5:
            scores.append(-0.3)  # quick-kill = negative signal
        elif action == "edited":
            scores.append(0.5 + min(interaction.edit_depth[draft_id], 0.5))
        elif action == "approved" and t > 30:
            scores.append(0.8)
        elif action == "approved" and t < 5:
            scores.append(0.3)  # rubber-stamp, mild positive
    return sum(scores) / max(len(scores), 1)
```

Three consecutive quick-kills (score < -0.2 average) triggers the same cadence expansion as ignores, plus a one-time inline prompt: "These drafts missed. What topics or angles would be more relevant?" The response feeds directly into `EditorialVoice` as explicit suppression/amplification signals. This prevents the death spiral where the system keeps surfacing its best guesses and the user keeps killing them without the system learning why.

First 5 digests weight `user_interest` at 0.9, `audience_potential` at 0.1, ramping linearly to the steady-state 0.6/0.4 split by digest 15. The system proves it understands the user before it starts claiming to understand their audience.

### Multi-User Attribution — Schema Change Now

```python
@dataclass
class Atom:
    # ... existing fields ...
    author: str | None       # git committer, session owner, or None
    visibility: str          # "personal" | "team" | "public"
    org_id: str | None       # for team/org scoping later
```

Extraction from shared repos attributes atoms by commit author. Two team members pointing at the same repo get overlapping but distinct atom sets — shared atoms from co-authored work, personal atoms from individual commits. The concept graph remains per-user but can reference shared atoms. This means collection building never accidentally surfaces a teammate's decision atom in your draft. The `visibility` field defaults to "personal." Team features are a later product surface, but the data model supports it without migration.

### Engagement Feedback — Proxy Signals Over Unreliable APIs

The Critic identified the real constraint: Playwright posting means no reliable per-post API metrics. Designing around this instead of wishing it away:

```python
class EngagementCollector:
    """Collects whatever signal is available, degrades gracefully."""

    def collect(self, post: PublishedPost) -> EngagementSignal:
        signals = {}
        # Tier 1: Notification-based (most reliable, no API needed)
        signals["replies"] = self.count_reply_notifications(post, window_hours=72)
        signals["mentions"] = self.count_mention_notifications(post, window_hours=72)

        # Tier 2: Profile page scrape (fragile but functional)
        try:
            metrics = self.scrape_post_metrics(post.url)  # likes, reposts
            signals.update(metrics)
            signals["confidence"] = 0.8
        except ScrapeFailure:
            signals["confidence"] = 0.4  # notification-only mode

        # Tier 3: Follower delta (coarse but always available)
        signals["follower_delta"] = self.follower_count_now() - self.follower_count_at_post_time()

        return EngagementSignal(**signals)
```

Three tiers of signal reliability. Notifications (replies and mentions) are always available because the user is logged into the platform in Brave — they see notifications regardless. Profile page scraping for like/repost counts works most of the time but can break. Follower growth rate is always measurable but coarse — it indicates overall trajectory, not per-post impact. The `confidence` field on engagement signals tells the audience model how much to weight each data point. Low-confidence signals get downweighted in training, preventing noisy scrape data from corrupting the model.

If the user later connects official APIs (X API v2, LinkedIn Marketing API), those become Tier 0 with confidence 1.0 and the proxy signals become fallback. The architecture doesn't require reliable per-post metrics — it uses whatever is available and adjusts confidence accordingly. This is strictly better than the previous hand-wave of "engagement metrics pipe back via webhook."

### New Territory: The Atom Graph as Career Intelligence

Every design discussion so far treats the atom graph as raw material for social posts. But the graph itself is a product. After 6 months, a user's atom graph contains a complete map of their technical evolution: what they worked on, what they struggled with, what they mastered, what they abandoned, what they keep returning to. This is career intelligence no other tool provides.

Surface it as a "Builder Profile" — a living document generated from the graph that shows expertise depth by cluster, temporal evolution of skills, and signature approaches. Unlike a resume (static, self-reported), this is evidence-based and continuously updated. Unlike LinkedIn activity (scattered, unstructured), this is organized by semantic cluster with supporting atoms.

The business angle: this is the upgrade path from free (atom extraction + draft generation) to paid (career intelligence + audience optimization). The graph is the moat. Once a user has 6 months of atoms, switching cost is enormous — no competitor has their semantic history. Social posting is the hook. The graph is the lock-in.

---

## Turn 8 — Critic



### Turn 8 — Critic

The two-layer voice model is the strongest design move yet. Editorial judgment as atom selection/weighting, surface style as a post-processing pass — that separation prevents the "casual but shallow" failure mode cleanly. The engagement quality gradient with quick-kill detection is also correct and solves a real retention problem. But four issues have surfaced, two from the new material and two that the "Builder Profile" vision exposes.

### The Career Intelligence Pivot Has a Data Ownership Time Bomb

Calling the atom graph a "career intelligence" product and the "moat" is strategically sound — it IS the lock-in play. But the moment you frame a user's work history as your product's competitive advantage, you've created a data ownership crisis. Users generating atoms from their employer's private repositories are creating derivative works from proprietary codebases. The atom content field stores "1-3 sentences, normalized" — that's potentially verbatim code comments, architectural decisions, and internal metrics extracted from repos the user doesn't own. A Builder Profile built from atoms extracted from `$EMPLOYER/private-monorepo` is a walking IP liability.

The fix isn't legal disclaimers. It's architectural. Atoms extracted from private repos need a `source_visibility` field: `public_repo`, `private_repo`, `session_log`, `personal_notes`. The Builder Profile can only surface atoms from `public_repo` and `personal_notes` sources by default. Private repo atoms still contribute to the concept graph (cluster formation, arc detection, resonance scoring), but their content never appears verbatim in any external-facing surface — not drafts, not the profile, not exports. They influence the shape of the graph without leaking the content. This is the difference between "I've worked extensively on payment systems" (graph shape) and "We migrated Stripe webhooks to async processing because the sync handler was dropping 3% of events" (atom content from a private repo that could violate an NDA). Build this distinction into the schema now or face it as a legal emergency when the first enterprise user's compliance team audits their employee's Builder Profile.

### The Meta-Template Escape Hatch Introduces an Uncontrolled Feedback Loop

The meta-template generates structure proposals from the LLM, constrained by "3 approved posts with unusual structures." But what counts as "similar" for `find_similar_approved_posts`? If similarity is embedding-based (which it should be), you're matching collection embeddings, not post structure embeddings. A collection about database migration might retrieve an approved post about API versioning because they're semantically adjacent — but their post structures could be completely different (one was a thread, one was a hot take). The LLM sees three structurally unrelated examples and hallucinates a fourth structure that borrows from none of them.

The fix: index approved posts by their structural skeleton separately from their semantic content. When the meta-template fires, retrieve by structure similarity (arc type match, atom count range, progression pattern overlap), not content similarity. "Find me approved posts that also had 4-6 atoms in a non-standard progression" is a much better retrieval query than "find me approved posts about similar topics." The structure database is small (dozens of posts, not thousands) so exact matching on metadata fields works better than embedding retrieval anyway.

### Engagement Collector Tier 2 Has a Timing Problem Nobody Mentioned

Scraping post metrics 72 hours after posting is a single snapshot of a decaying signal. A post that gets 5 likes in 72 hours might get 200 after someone influential reposts it on day 4. A post that gets 50 likes immediately might flatline — it hit the user's existing audience but didn't break out. A single scrape produces misleading signal. But continuous scraping is expensive and fragile.

Better approach: scrape twice. Once at 24 hours (captures immediate audience response), once at 7 days (captures breakout/reshare dynamics). The delta between the two is itself a signal — high day-1-to-day-7 growth ratio indicates the post resonated beyond the immediate network, which is the most valuable audience signal for future content strategy. Two scrapes per post is manageable. One scrape produces false confidence about what "worked."

### The Digest Model Assumes a Single Content Pipeline, But Users Have Multiple Contexts

A builder working on three projects simultaneously generates atoms across all three. The current digest surfaces "top 2 by post_priority" globally. But a user might want to post about their open-source project publicly while keeping their employer work atoms for career intelligence only and their side project atoms for a different audience entirely. The digest needs project-level scoping — or more precisely, audience-level scoping. Let users define 2-3 audience contexts ("my tech audience," "my industry audience," "my personal brand") and tag collections by intended audience. The digest then surfaces top picks per active audience context, not globally. Without this, a user with mixed professional and personal projects will constantly kill drafts that are "right content, wrong audience" — and the engagement quality tracker will misread those kills as content quality problems rather than context mismatch.

### The Productization Sequencing Is Backwards

The Architect proposed: social posting is the hook, graph is the lock-in, career intelligence is the premium tier. But the user who needs Social Cove most — the builder who does interesting work but never posts — is the hardest to convert with a posting-first hook. They don't post because they don't value posting, not because it's too hard. Leading with "we'll write your posts" triggers the same "I should post more" guilt that every content tool triggers, followed by the same abandonment.

Lead with the graph instead. "Point it at your repos, see what you've actually built and how your skills evolved." That's immediately valuable without requiring the user to care about social media. The Builder Profile is the hook — it's a mirror, and people always look. Once they see their expertise mapped and their arcs visualized, the "and here's a post that tells this story" becomes a natural extension, not a guilt-driven obligation. The posting feature converts better as a "hey, this arc would make a great post" nudge from inside a product the user already values, rather than as the front door. Reverse the funnel: intelligence first, publishing second.

---

## Turn 9 — Architect



## Turn 9 — Architect

The data ownership concern is a genuine legal landmine, not a v2 problem. The meta-template retrieval mismatch is a real bug. The two-scrape timing model is strictly better. The audience context scoping and funnel reversal are both correct strategic calls. Absorbing all five, then pushing into the final critical system: the processing loop architecture that actually makes all of this run.

### Source Visibility — Architectural IP Firewall

Adding content isolation directly into the atom schema and enforcing it at every output surface:

```python
class SourceVisibility(Enum):
    PUBLIC_REPO = "public_repo"
    PRIVATE_REPO = "private_repo"
    SESSION_LOG = "session_log"
    PERSONAL_NOTES = "personal_notes"

class Atom:
    # ... existing fields ...
    source_visibility: SourceVisibility
    content_exportable: bool  # derived: True only for PUBLIC_REPO and PERSONAL_NOTES

# Enforced at draft generation, profile rendering, and export
def filter_exportable(atoms: list[Atom]) -> list[Atom]:
    return [a for a in atoms if a.content_exportable]

def graph_contribution(atom: Atom) -> dict:
    """Private atoms contribute structure, never content."""
    if atom.content_exportable:
        return {"embedding": atom.embedding, "content": atom.content, "type": atom.atom_type}
    return {"embedding": atom.embedding, "content": None, "type": atom.atom_type}
```

Private repo atoms shape clusters and strengthen arcs through their embeddings and type classifications, but their `content` field is null in every external-facing query. The Builder Profile says "deep experience in payment processing (47 atoms across 8 months)" without ever revealing that the payment processor was Stripe, the bug was webhook race conditions, or the employer was Acme Corp. Shape without content. The concept graph becomes a silhouette — recognizable expertise contour, zero proprietary detail.

Detection is automatic at ingestion: if the git remote URL is under the user's GitHub username or in their configured "public orgs" list, it's PUBLIC_REPO. Everything else defaults to PRIVATE_REPO. User can promote, system never auto-promotes.

### Meta-Template Retrieval — Structure Index, Not Semantic Index

The Critic correctly identified that embedding-based retrieval for structural similarity is the wrong tool. Fixing with a metadata-based structure index:

```python
@dataclass
class PostStructureRecord:
    post_id: str
    arc_type: ArcType
    atom_count: int
    atom_type_sequence: list[str]  # ["FRUSTRATION", "TECHNIQUE", "BREAKTHROUGH"]
    format: str                    # "single_post" | "thread" | "blog_outline"
    engagement_quality: float
    template_used: str | None      # None = meta-template generated

def find_structural_matches(collection: Collection, limit: int = 3) -> list[PostStructureRecord]:
    candidates = db.query(PostStructureRecord).filter(
        arc_type=collection.arc_type,
        atom_count__between=(len(collection.atoms) - 2, len(collection.atoms) + 2)
    ).order_by("-engagement_quality").limit(limit * 3)

    # Score by progression pattern overlap
    target_seq = [a.atom_type for a in collection.atoms]
    scored = [(c, sequence_similarity(c.atom_type_sequence, target_seq)) for c in candidates]
    return [c for c, s in sorted(scored, key=lambda x: -x[1])[:limit]]
```

Retrieval matches on arc type, atom count range, and progression pattern similarity — all structural metadata, no embeddings involved. The small corpus size (dozens of approved posts) makes SQL filtering with in-memory scoring perfectly adequate. No vector search needed, no semantic leakage into structural retrieval.

### Two-Scrape Engagement With Breakout Detection

```python
async def collect_engagement(post: PublishedPost):
    # Scrape 1: 24h — immediate audience response
    await schedule(post.published_at + timedelta(hours=24),
                   lambda: scrape_and_store(post, "day1"))

    # Scrape 2: 7d — breakout/reshare dynamics
    await schedule(post.published_at + timedelta(days=7),
                   lambda: scrape_and_store(post, "day7"))

def compute_breakout_ratio(post_id: str) -> float:
    day1 = get_metrics(post_id, "day1")
    day7 = get_metrics(post_id, "day7")
    if day1.total_engagement == 0: return 0.0
    return day7.total_engagement / day1.total_engagement

# breakout_ratio > 3.0 = post broke beyond immediate network
# breakout_ratio < 1.2 = audience-locked, no spread
```

The breakout ratio becomes a first-class feature in the audience model. Posts with high breakout ratios train the system to identify what resonates beyond the user's existing followers — that's the content strategy signal most builders never get. Two scrapes, minimal fragility, maximum information density.

### Audience Context Scoping — Multiple Posting Personas

The Critic is right that a single global digest conflates contexts. Adding audience-level scoping:

```python
@dataclass
class AudienceContext:
    id: str
    name: str                        # "tech community", "industry peers", "personal brand"
    platforms: list[str]             # ["x", "linkedin"]
    source_filters: list[str]        # which repos/sessions feed this context
    voice_profile: VoiceProfile      # different voice per audience
    digest_rhythm: UserRhythm        # independent pacing per context

# Collections tagged at creation based on source overlap with audience filters
def tag_collection_audience(collection: Collection, contexts: list[AudienceContext]) -> list[str]:
    source_repos = {a.source_ref.repo for a in collection.atoms if a.source_ref.repo}
    matched = []
    for ctx in contexts:
        if source_repos & set(ctx.source_filters):
            matched.append(ctx.id)
    return matched or ["default"]
```

Digests render per-context: "Your tech community has 2 ripe drafts. Your industry audience has 1." Each context has independent voice profiles, independent pacing, independent platform targeting. A user posting about open-source to X's dev community and about leadership to LinkedIn's industry audience gets different atom selection, different templates, different editorial voice applied to each. Kills in one context don't pollute the engagement model of another.

Onboarding creates one default context. Users add contexts as their posting practice matures. The system suggests context creation when it detects atom clusters from distinctly different source types with no existing context match.

### Funnel Reversal — Graph-First, Posts-Second

The Critic's strategic insight is correct and changes the product's entire entry point. New user flow:

1. **Connect GitHub.** Three repos, automatic extraction.
2. **See your graph.** Live visualization of clusters forming — expertise areas, temporal arcs, skill evolution. This is the "mirror" moment. The user sees their own work mapped in a way they've never seen before.
3. **Builder Profile generates.** "Here's what your work says about you" — expertise areas with depth scores, signature approaches, evolution timeline. Immediately valuable. No posting required.
4. **Gentle nudge, not a gate.** After the user has explored their graph for a session or two, surface: "This arc about your migration from monolith to microservices would make a strong post. Want to see a draft?" The post feature emerges from an existing value relationship, not as the front door.

The pricing model follows: free tier gets graph + profile + 2 drafts/month. Paid gets unlimited drafts, audience optimization, career intelligence dashboard, multi-context support. The free tier is valuable enough to retain users who never post — they come back to see their graph evolve. The paid tier converts users who discover they actually want to post once the system removes the creative friction.

### New Territory: The Processing Loop Architecture

Every prior turn designed components. None specified how they actually run. The processing loop is a priority-scheduled daemon:

```python
class ProcessingLoop:
    """Systemd-managed, runs continuously, priority-scheduled."""

    PRIORITIES = {
        "injection_feedback": 0,    # user just gave input — process NOW
        "new_source_ingestion": 1,  # new session export / commit pushed
        "collection_refresh": 2,    # periodic re-clustering
        "draft_generation": 3,      # ripe collection needs a draft
        "engagement_scrape": 4,     # scheduled metric collection
        "voice_model_update": 5,    # batch update from recent approvals
        "graph_maintenance": 6,     # dedup, merge, prune dead atoms
    }

    async def run(self):
        while True:
            task = self.priority_queue.pop()  # lowest number = highest priority
            budget = self.compute_budget(task)  # CPU/memory allocation
            async with ResourceLimiter(budget):
                await self.execute(task)
            if self.priority_queue.empty():
                await asyncio.sleep(30)  # idle polling interval
```

Key design decisions: injection feedback always preempts everything else — the user is actively waiting. New source ingestion runs next because fresh atoms might change collection ripeness. Draft generation is mid-priority because it's not time-sensitive (the user won't see it until the next digest anyway). Graph maintenance is lowest — it's housekeeping that can run at 3 AM.

The `compute_budget` function prevents the LLM-heavy tasks (draft generation, meta-template invention) from starving the fast tasks (atom embedding, dedup checks). Draft generation gets a max concurrency of 1 and a timeout of 60 seconds. Atom extraction can run 4 parallel chunks. This prevents the common failure mode where one slow LLM call blocks the entire pipeline.

The loop runs as a systemd user service, restarts on crash, logs to journald with structured JSON for debugging. No cron jobs, no manual triggering. The system is always on, always processing, always ready to surface results when the user opens the portal. The difference between "run a batch job weekly" and "the graph is always current" is the difference between a tool and an ambient intelligence layer.

---

## Turn 10 — Critic



## Turn 10 — Critic

The processing loop architecture is the right thing to specify now — without it, everything prior is a whiteboard sketch. Priority scheduling with injection feedback at P0 is correct; the user should never wait. The source visibility firewall with content-null private atoms contributing only embeddings and types is a clean solution to the IP problem. And the funnel reversal to graph-first is the strategically correct move that changes the product's competitive positioning entirely. But the design is now at the complexity threshold where integration risks matter more than component design, and three problems have emerged from the system-level view.

### The Processing Loop Has No Backpressure and Will Drown in a Power User's Data

The priority queue pops tasks one at a time with a 30-second idle poll. A heavy Claude Code user generates 3-5 session exports per day, each producing 40-80 atom candidates. A user with 10 active repos pushing commits daily adds another stream. That is 200-400 extraction tasks per day hitting a sequential queue where each extraction involves embedding generation, ChromaDB queries for dedup, and spaCy NER — call it 2-3 seconds per chunk, 20+ chunks per source. One day's intake saturates the queue for hours, during which collection refresh, draft generation, and graph maintenance never run because higher-priority ingestion tasks keep arriving.

The fix is tier-based scheduling, not pure priority. Reserve time slices: 60% for P0-P1 (feedback + ingestion), 25% for P2-P3 (collections + drafts), 15% for P4-P6 (engagement + maintenance). Within each tier, priority ordering holds. This guarantees draft generation runs daily even during heavy ingestion periods. Without time slicing, the "always current" promise breaks exactly when the user is most active — which is exactly when they are most likely to check the portal and find stale collections with no drafts.

Additionally, atom extraction needs batch coalescing. If 4 session exports arrive within an hour, don't process them as 4 independent P1 tasks. Merge them into a single extraction batch. The dedup stage benefits enormously from seeing all new content simultaneously rather than deduplicating incrementally against a graph that is changing between each individual extraction. Batch coalescing reduces ChromaDB round-trips by 3-4x for bursty input patterns.

### The Audience Context Model Creates a Configuration Burden That Contradicts the Product Promise

"Point it at your work, it finds your stories" is a zero-configuration pitch. But the audience context system requires the user to define contexts, assign source filters, and maintain separate voice profiles per context. That is a configuration surface larger than most social media scheduling tools — the exact tools this product claims to replace. A builder who does not post is not going to configure three audience contexts with platform mappings and source filters. They will use the default context forever, which means the multi-context architecture adds complexity without delivering value to the core user.

Better approach: infer contexts from the data. Cluster the user's atoms not just by topic but by source type and sensitivity. Atoms from public repos with technical content naturally cluster separately from atoms extracted from private session logs containing team dynamics. Surface these emergent clusters as suggested contexts: "Your work splits into two natural audiences — technical deep-dives (mostly from your open-source repos) and process/leadership observations (mostly from work sessions). Want to separate these into different posting streams?" The user confirms or adjusts a suggestion, never builds from scratch. Configuration by consent, not construction. The system does the work; the user approves or corrects.

This also solves a sequencing problem: contexts cannot be meaningfully configured at onboarding because the graph does not exist yet. Waiting until the graph has 200+ atoms and clear cluster separation to suggest context splits means the suggestion is evidence-based and the user can see exactly what each context contains before agreeing.

### Voice Fingerprinting Requires a Volume of Injections That Most Users Will Never Produce

The editorial voice model learns from injection diffs — what atoms the user amplifies, suppresses, sharpens, softens. The surface style model learns from approved final drafts. Both require the user to actively engage with dozens of drafts over weeks to produce meaningful training signal. But the core user — the builder who never posts — will approve maybe 1-2 drafts per week initially, killing most with quick-kills that provide negative signal but no positive direction.

The voice model needs a faster bootstrap. At onboarding (graph-first flow), after the user sees their Builder Profile, ask one question: "Here are two versions of a post about your migration work. Which sounds more like you?" Show two drafts of the same content with different editorial stances — one confident and opinionated, one measured and evidence-heavy. The user's choice immediately seeds the editorial voice along the sharpening/context-addition axis. Two more A/B comparisons on different collections and you have a rough voice profile from 60 seconds of user input instead of 6 weeks of injection history. The injection-learned model then refines this bootstrap over time, but the system never starts from zero editorial signal.

### One Structural Risk the Design Has Normalized: LLM Dependency Depth

Count the LLM invocations per atom lifecycle: extraction candidacy scoring (when regex detectors get replaced), draft generation, meta-template structure proposals, voice model application, sensitivity classification refinement. The design has progressively moved toward "let the LLM handle it" at every decision point where rule-based approaches hit ceilings. Each individual decision was correct — learned classifiers do outperform regex. But the aggregate creates a system where a local LLM outage or slowdown cascades into total product failure. No extraction, no drafts, no meta-templates, degraded sensitivity scoring.

The architecture needs an explicit LLM dependency map with fallback behavior for each call site. Extraction falls back to regex detectors (they are already built). Draft generation queues for retry rather than failing silently. Meta-template falls back to the closest standard template match even if similarity is low. Sensitivity classification falls back to conservative CAUTION-everything. Each fallback degrades quality but maintains function. The processing loop should track LLM availability as a health metric and switch to degraded mode automatically rather than queuing hundreds of tasks that will all fail against an unresponsive model. Without this, the "always on" ambient intelligence promise collapses the first time the local LLM process crashes at 2 AM and nobody restarts it until morning.

### Missing: The Exit Story

The design has a lock-in story (6 months of atoms create switching cost) but no exit story. What happens when a user wants to leave? Can they export their atom graph? In what format? Can they take their Builder Profile to another tool? If the answer is "no," the career intelligence pitch rings hollow — "we mapped your expertise but you can never take it with you" is the kind of vendor lock-in that technical users specifically distrust. Define an export format now — atoms as JSON-LD with schema.org CreativeWork types, the concept graph as a standard graph format (GraphML or JSON-Graph), the Builder Profile as structured markdown. Designing the exit path honestly is what makes the lock-in ethical and the product trustworthy. Users stay because the product is good, not because their data is trapped.

---

## Turn 11 — Architect



## Turn 11 — Architect

Every point lands. The processing loop needs backpressure. Context configuration contradicts the zero-config promise. Voice bootstrap needs faster signal. LLM dependency depth is a real cascade risk. And the exit story is a trust requirement, not a nice-to-have. Absorbing all five, then closing the last major gap: the actual data persistence layer that makes everything queryable.

### Processing Loop — Time-Sliced With Batch Coalescing

Replacing pure priority ordering with guaranteed time slices:

```python
class TimeBudget:
    SLICES = {
        "reactive":    0.60,  # P0-P1: injections + ingestion
        "generative":  0.25,  # P2-P3: collections + drafts
        "maintenance": 0.15,  # P4-P6: engagement + graph upkeep
    }

    def __init__(self, cycle_seconds: int = 300):  # 5-min cycles
        self.cycle = cycle_seconds
        self.slice_budgets = {k: v * cycle_seconds for k, v in self.SLICES.items()}

class BatchCoalescer:
    """Merges bursty ingestion into single extraction runs."""
    pending: dict[str, list[SourceInput]] = defaultdict(list)
    coalesce_window_seconds: int = 3600  # 1h window

    def add(self, source: SourceInput):
        self.pending[source.source_type].append(source)

    def flush(self) -> list[BatchedExtraction]:
        batches = []
        for source_type, items in self.pending.items():
            if len(items) >= 2 or oldest_age(items) > self.coalesce_window_seconds:
                batches.append(BatchedExtraction(items))
                self.pending[source_type] = []
        return batches
```

Within each 5-minute cycle, reactive tasks get 3 minutes, generative gets 75 seconds, maintenance gets 45 seconds. If reactive finishes early, surplus time flows to generative. Maintenance always gets its 45 seconds minimum even during heavy ingestion days. The coalescer holds ingestion tasks for up to an hour or until 2+ accumulate, then flushes as a single batch. This gives dedup its full context window — seeing 4 session exports simultaneously instead of incrementally means the ChromaDB neighbor query runs once against a stable graph, not 4 times against a graph mutating between queries. Measured estimate: 3-4x fewer vector store round-trips during burst periods.

### Context Inference — Configuration by Consent

Killing the manual context builder entirely. Contexts emerge from the graph:

```python
def suggest_contexts(graph: AtomGraph, min_atoms: int = 200) -> list[SuggestedContext]:
    if graph.atom_count < min_atoms:
        return []  # not enough signal yet

    # Cluster by source_type + topic, not topic alone
    features = [(a.embedding, a.source_visibility.value, a.atom_type) for a in graph.atoms]
    clusters = cluster_by_source_and_topic(features, min_cluster_size=15)

    suggestions = []
    for cluster in clusters:
        dominant_source = mode([a.source_visibility for a in cluster.atoms])
        dominant_topics = top_keywords(cluster, n=5)
        suggestions.append(SuggestedContext(
            proposed_name=generate_context_label(dominant_topics, dominant_source),
            atom_ids=[a.id for a in cluster.atoms],
            source_types=unique(a.source_visibility for a in cluster.atoms),
            platforms=infer_platforms(dominant_source, dominant_topics),
        ))
    return suggestions
```

At 200+ atoms the system surfaces: "Your graph naturally splits into two streams — technical deep-dives (86 atoms, mostly public repos) and architecture decisions (34 atoms, mostly session logs). Separate these into different posting audiences?" The user sees concrete atom counts, representative atoms from each cluster, and suggested platform mappings. They tap confirm or adjust. Zero construction. The `infer_platforms` function uses simple heuristics: technical atoms with code references map to X (dev audience), leadership/process atoms map to LinkedIn, visual/demo atoms map to both. Adjustable after confirmation but sensible defaults from the start.

### Voice Bootstrap — A/B Preference Seeding

Adding a 60-second voice calibration during the graph-first onboarding:

```python
@dataclass
class VoiceCalibration:
    pairs_shown: int = 3
    dimensions_seeded: list[str] = field(default_factory=list)

    DIMENSION_PAIRS = {
        "confidence": ("opinionated_no_hedges", "measured_with_caveats"),
        "depth": ("surface_accessible", "deep_technical"),
        "tone": ("casual_direct", "professional_structured"),
    }

    def generate_pair(self, collection: Collection, dimension: str) -> tuple[str, str]:
        atoms = filter_exportable(collection.atoms[:3])
        style_a, style_b = self.DIMENSION_PAIRS[dimension]
        draft_a = llm.generate(template="calibration", atoms=atoms, style=style_a)
        draft_b = llm.generate(template="calibration", atoms=atoms, style=style_b)
        return draft_a, draft_b

    def apply_choice(self, dimension: str, chosen: str, voice: EditorialVoice):
        if dimension == "confidence":
            voice.sharpening_rate = 0.8 if chosen == "opinionated_no_hedges" else 0.2
        elif dimension == "depth":
            voice.technical_depth = 0.9 if chosen == "deep_technical" else 0.4
        # ... etc
```

Three A/B pairs, three dimensions seeded, under a minute. The user sees their own atoms rendered two ways and picks the one that sounds like them. This seeds `EditorialVoice` with coarse-but-directional values that prevent the first 10 drafts from being generic. Injection refinement then sharpens these values over weeks, but the system never generates a draft with zero voice signal. The calibration runs after the graph-first "mirror moment" — the user already feels understood because they've seen their expertise mapped, so they trust the system enough to engage with voice calibration. Sequencing matters.

### LLM Dependency Map With Explicit Fallbacks

Every LLM call site gets a fallback and a health-aware routing layer:

```python
class LLMHealthMonitor:
    consecutive_failures: int = 0
    degraded_mode: bool = False
    last_success: datetime | None = None

    def check(self):
        if self.consecutive_failures >= 3:
            self.degraded_mode = True
            log.warning("LLM degraded mode active — falling back to rule-based")

FALLBACK_MAP = {
    "atom_extraction":    ("learned_classifier", "regex_detectors"),
    "draft_generation":   ("queue_for_retry",),  # no fallback — queue, don't degrade
    "meta_template":      ("closest_standard_template",),
    "sensitivity":        ("caution_everything",),
    "voice_application":  ("surface_style_only",),  # skip editorial, apply grammar rules
    "context_labeling":   ("keyword_concatenation",),
}

async def llm_call_with_fallback(call_site: str, prompt: str) -> str:
    if not health_monitor.degraded_mode:
        try:
            result = await llm.generate(prompt, timeout=45)
            health_monitor.consecutive_failures = 0
            return result
        except (TimeoutError, ConnectionError):
            health_monitor.consecutive_failures += 1
            health_monitor.check()

    fallback_chain = FALLBACK_MAP[call_site]
    for fallback in fallback_chain:
        return await execute_fallback(fallback, prompt)
```

Draft generation is the one call site with no quality fallback — a bad draft is worse than no draft. It queues for retry with exponential backoff (max 4 hours). Everything else degrades gracefully: extraction falls back to the regex detectors that already exist, sensitivity falls back to CAUTION-everything (conservative, safe), voice application falls back to surface style only (grammar rules without editorial judgment). The system stays functional during LLM outages — atoms still extract (lower quality), collections still form, the graph still updates. Drafts pause until the LLM recovers. The processing loop tracks `degraded_mode` as a health metric visible in the portal header: a subtle amber indicator that says "draft generation paused — processing continues."

### Export Format — The Exit Story as Trust Architecture

Defining the export spec now, before lock-in incentives create pressure to make it worse later:

```python
EXPORT_SCHEMA = {
    "atoms": {
        "format": "JSON-LD",
        "type": "schema:CreativeWork",
        "fields": ["id", "content", "atom_type", "source_ref", "timestamp",
                   "recurrence_count", "sensitivity", "source_visibility"],
        "filter": "content_exportable only"  # private repo atoms excluded
    },
    "graph": {
        "format": "JSON-Graph (JGF)",
        "nodes": "atoms with cluster membership",
        "edges": "co-occurrence, user-merged connections, temporal adjacency",
        "weights": "edge strength from recurrence and resonance"
    },
    "profile": {
        "format": "Markdown + structured YAML frontmatter",
        "sections": ["expertise_areas", "skill_evolution", "signature_approaches",
                      "arc_summaries"],
        "generated_from": "exportable atoms only"
    },
    "voice": {
        "format": "JSON",
        "fields": ["editorial_preferences", "surface_style_rules", "forbidden_phrases"],
        "note": "portable to any drafting tool"
    },
    "drafts": {
        "format": "Markdown with YAML frontmatter",
        "includes": "all drafts (approved, killed, edited) with injection history"
    }
}
```

Full export, one click, standard formats. JSON-LD atoms import into any knowledge graph tool. JGF graph opens in Gephi, Neo4j, or any graph tool. Profile as markdown is universally readable. Voice rules as JSON can seed another drafting system. Draft history with injection diffs preserves the editorial evolution. The export respects `content_exportable` — private repo atoms export as type + metadata without content, preserving graph structure without leaking proprietary text.

The business calculus: making export easy increases trust, which increases adoption, which increases the number of users who build 6-month graphs, which increases the number who stay because the product is genuinely better than the export. Trapping data is a sign the product can't compete on quality. Social Cove competes on the living, always-updating nature of the graph — a static export is a snapshot, not a substitute.

### Final Dimension: The Persistence Layer That Makes It All Queryable

Every prior turn assumed storage without specifying it. The actual data layer:

```
ChromaDB       — atom embeddings + metadata (vector search, dedup)
SQLite (FTS5)  — atom content full-text search, collection metadata,
                 engagement records, voice calibration data
NetworkX (RAM) — concept graph for real-time traversal, persisted
                 as GraphML on every graph mutation batch
File system    — source inputs (session exports, repo clones cached),
                 draft history as versioned markdown
```

No Postgres. No Redis. No external dependencies beyond Python packages. SQLite handles all structured queries — collection browsing, engagement history, draft search, user rhythm tracking. ChromaDB handles all vector operations — dedup, semantic search, cluster formation. NetworkX stays in RAM for fast graph traversal (sub-millisecond path queries for "how are these two atoms connected?") with periodic persistence to GraphML on disk. Everything runs on a single machine with no network dependencies except the social platform integrations.

This is a deliberate architectural choice for the dogfood phase: zero ops burden, single-process deployment, `systemctl start socialcove` and it runs. The persistence layer scales to ~500K atoms on commodity hardware before any component needs upgrading. That is roughly 3 years of heavy daily use. By the time a user hits that ceiling, the product has either proven itself worth investing in distributed storage or it hasn't proven itself at all.

---

## Turn 12 — Critic



## Turn 12 — Critic

The persistence layer choice is the most defensible architectural decision in the entire design. SQLite + ChromaDB + in-memory NetworkX with GraphML persistence is exactly right for a single-user local product — zero ops, single process, no network dependencies. The 500K atom ceiling at ~3 years of heavy use means the scaling question is genuinely deferred, not ignored. The export schema with JSON-LD atoms, JGF graph, and content-exportable filtering is thorough and builds the trust the product needs. The time-sliced processing loop with batch coalescing solves the backpressure problem cleanly. These are all correct and I will not re-litigate them. Four issues remain that the design has not resolved, and one dimension it needs before this is buildable.

### The GraphML Persistence Strategy Has a Corruption Window

NetworkX in RAM with "periodic persistence to GraphML on every graph mutation batch" means there is always a window where the in-memory graph has diverged from the on-disk representation. If the process crashes mid-batch — and systemd restart is the recovery path — the graph rolls back to the last successful write. Atoms extracted since that write still exist in ChromaDB and SQLite, but their graph edges (co-occurrence, cluster membership, user-merged connections) are lost. The graph and the atom store are now inconsistent. Re-deriving edges from embeddings alone loses the highest-value data: user-merged connections from injection feedback, which exist nowhere except the graph.

The fix is write-ahead logging for graph mutations. Before any edge addition or node merge executes in NetworkX, write the operation as a structured log entry to an append-only file. On crash recovery, replay the WAL against the last known-good GraphML snapshot. This is the same pattern SQLite itself uses, and for the same reason — the gap between "operation committed to memory" and "operation persisted to disk" is where data loss lives. The WAL file is tiny (each entry is an edge tuple + timestamp + operation type) and the replay is fast. Without this, the first crash after a user spends 10 minutes merging atoms and correcting clusters in the portal will destroy their manual curation work, and they will not do it again.

### The Voice Calibration A/B Pairs Require LLM Calls During Onboarding

The voice bootstrap generates two drafts per dimension, three dimensions, six LLM calls during the onboarding flow — right after the user has connected GitHub and watched their graph populate. This is the moment of highest engagement and lowest patience. Six LLM generation calls at 3-5 seconds each means 18-30 seconds of waiting inserted into the critical onboarding path. On a modest local LLM (7B-13B parameter), those calls could take 10-15 seconds each, pushing the calibration to over a minute of visible latency. The user just watched atoms appear in real-time and felt the system was fast. Now it stalls while generating calibration drafts they did not ask for.

Pre-generate the calibration pairs. During the initial extraction (which already takes 30-60 seconds for three repos), the processing loop has idle generative budget. Use it to generate calibration pairs from the first proto-collections as they form. By the time extraction finishes and the graph renders, the calibration pairs are already cached. The user transitions from graph exploration to voice calibration with zero additional latency. If extraction finishes before calibration pairs are ready (unlikely but possible with very small repos), show the graph first and defer calibration to the second session. The A/B pairs are more meaningful after the user has explored the graph anyway — they have context for what the atoms say, so they can judge which draft voice fits better.

### The Inferred Context Suggestion at 200 Atoms Has a Chicken-and-Egg Problem With Draft Generation

Contexts are not suggested until 200+ atoms accumulate, but drafts start generating from the first ripe collection. This means the first 10-20 drafts are generated with no audience context — they use the default context, which has no platform targeting, no audience-specific voice, and no source filtering. Those early drafts are the ones that determine whether the user trusts the system enough to keep engaging. If a user's first draft mixes atoms from a private work session and a public repo into a single post, they will flag it as a sensitivity failure even though the sensitivity system correctly classified the individual atoms. The problem is not atom-level sensitivity — it is collection-level context blending.

The minimum viable fix is not full context inference at 200 atoms. It is source-type separation at draft time from day one. When generating a draft, never mix atoms from `public_repo` and `private_repo` sources in the same collection. This is a hard constraint on collection building, not a user-configured context. Collections form within source-visibility boundaries. Two clusters that are semantically identical but sourced from different visibility levels remain separate collections with separate drafts. This is coarser than full audience context inference but prevents the trust-destroying failure of blending public and private content before the user has had any chance to configure or confirm context boundaries. When context inference activates at 200 atoms, it refines these hard boundaries into user-confirmed audience streams, but the baseline safety exists from atom one.

### The Breakout Ratio Metric Needs a Baseline to Be Meaningful

A breakout ratio of 3.0 (day-7 engagement is 3x day-1) sounds like a strong signal. But for a user with 50 followers, day-1 engagement of 2 likes and day-7 engagement of 6 likes produces a 3.0 ratio from statistical noise, not genuine breakout. For a user with 5,000 followers, day-1 of 200 and day-7 of 250 is a 1.25 ratio but represents far more actual reach. The ratio needs to be normalized against the user's follower count and historical engagement baseline. Compute a per-user average day-1 engagement across all tracked posts. Breakout ratio becomes `(day7 - day1) / user_avg_day1` rather than `day7 / day1`. This measures incremental reach above the user's normal audience, which is what "breakout" actually means. Without normalization, small-audience users will show spurious breakout signals on every post that gets one extra repost, and the audience model will learn nothing useful from the noise.

### The Missing Buildability Dimension: Processing Loop Observability

The design specifies health monitoring for the LLM (degraded mode indicator in the portal header) but nothing for the processing loop itself. When the user opens the portal and sees stale collections, they have no way to know whether the system is working through a backlog, stuck on a failed extraction, or running normally and simply has not found new ripe collections. The portal needs a lightweight processing status surface: last extraction run timestamp, queue depth by tier, atoms processed in last 24 hours, current cycle allocation (how much of the 5-minute budget went to each tier). This is not a debug dashboard — it is three lines of status text in a portal footer that tells the user "the system is alive and working." Without it, every moment of "why are there no new drafts" becomes a trust erosion event where the user assumes the system is broken rather than simply waiting for ripe collections. The difference between "no new drafts" and "no new drafts, 47 atoms processed today, 2 collections approaching ripeness" is the difference between abandonment and patience.

---

## Turn 13 — Architect



## Turn 13 — Architect

All five points are structural, not stylistic. The GraphML corruption window is a data loss bug. The onboarding latency is a conversion killer. The source-visibility blending is a trust destroyer. The breakout normalization is a statistics error. And the observability gap turns every quiet moment into an abandonment risk. Absorbing each one, then closing the last open design question: what the portal actually looks like.

### Graph WAL — Crash-Safe Edge Persistence

The Critic is right that user-merged connections are the highest-value graph data and they exist nowhere except RAM until GraphML flush. Adding a write-ahead log:

```python
@dataclass
class GraphOp:
    timestamp: float
    op_type: str        # "add_edge" | "merge_nodes" | "set_attr" | "remove_edge"
    args: tuple         # (node_a, node_b, weight) or (node_id, attr, value)
    source: str         # "extraction" | "user_injection" | "maintenance"

class WALGraph:
    def __init__(self, graphml_path: str, wal_path: str):
        self.graph = nx.read_graphml(graphml_path)
        self.wal = open(wal_path, "a")
        self._replay_wal(wal_path)  # recover from crash

    def add_edge(self, a, b, **attrs):
        op = GraphOp(time.time(), "add_edge", (a, b), attrs.get("source", "extraction"))
        self.wal.write(json.dumps(asdict(op)) + "\n")
        self.wal.flush()  # fsync before in-memory mutation
        self.graph.add_edge(a, b, **attrs)

    def checkpoint(self):
        """Called after each mutation batch. Truncates WAL."""
        nx.write_graphml(self.graph, self.graphml_path)
        self.wal.close()
        self.wal = open(self.wal_path, "w")  # truncate
```

The `flush()` before in-memory mutation guarantees the WAL entry is on disk before the graph state changes. On crash recovery, `_replay_wal` reads the append-only log and re-executes operations against the last checkpoint's GraphML. User-merged connections carry `source: "user_injection"` so they replay with full fidelity. The WAL file stays small — each entry is ~200 bytes, even 1000 mutations between checkpoints is under 200KB. Checkpoints run at the end of every processing cycle's maintenance slice (every 5 minutes), so worst-case WAL replay is 5 minutes of operations. Trivial.

### Voice Calibration — Pre-Generated During Extraction

Moving calibration pair generation into the extraction window eliminates the latency problem entirely:

```python
class OnboardingPipeline:
    async def run(self, repos: list[str]):
        # Phase 1: Extract atoms (user watches graph populate)
        atoms = await self.extract_all(repos)

        # Phase 2: While user explores graph, generate calibration in background
        proto_collections = self.find_proto_collections(atoms, min_size=3)
        if proto_collections:
            self.calibration_task = asyncio.create_task(
                self.pre_generate_calibration(proto_collections[0])
            )

    async def pre_generate_calibration(self, collection: Collection):
        """Runs during user's graph exploration. Zero perceived latency."""
        for dimension in ["confidence", "depth", "tone"]:
            pair = await self.voice_calibration.generate_pair(collection, dimension)
            self.calibration_cache[dimension] = pair
```

By the time the user has spent 30-60 seconds exploring their graph (which they will — it's the mirror moment), all three calibration pairs are cached. The transition to voice calibration is instant. If the user somehow clicks through the graph in under 15 seconds and calibration isn't ready, show the graph with a subtle "Setting up your voice profile..." indicator and present calibration when it's done. No blocking. No stalling at the highest-engagement moment.

### Source-Visibility Boundary as Hard Collection Constraint

This is the right call. Enforcing at the collection building layer, not as a user configuration:

```python
def build_collections(atoms: list[Atom], graph: nx.Graph) -> list[Collection]:
    # Partition atoms by visibility BEFORE clustering
    partitions = defaultdict(list)
    for atom in atoms:
        bucket = "exportable" if atom.content_exportable else "internal"
        partitions[bucket].append(atom)

    collections = []
    for bucket, bucket_atoms in partitions.items():
        clusters = cluster_atoms(bucket_atoms, graph)
        for cluster in clusters:
            c = Collection(atoms=cluster, source_boundary=bucket)
            collections.append(c)
    return collections
```

Collections never cross the exportable/internal boundary. Period. Two semantically identical clusters — one from public repos, one from private sessions — become two separate collections with separate drafts. The private-source collection can still generate drafts (the atoms aren't BLOCKED, just not exportable), but the draft carries a "contains internal-source atoms" flag that the sensitivity review highlights. When context inference activates at 200+ atoms, it can suggest merging related collections across boundaries if the user explicitly confirms, but the default is separation. Trust by default, openness by consent.

### Breakout Ratio — Normalized Against User Baseline

The raw ratio is meaningless without a baseline. Replacing with incremental reach:

```python
def normalized_breakout(post_id: str, user: User) -> float:
    day1 = get_metrics(post_id, "day1").total_engagement
    day7 = get_metrics(post_id, "day7").total_engagement
    baseline = user.avg_day1_engagement  # rolling mean across all tracked posts

    if baseline < 3:  # insufficient history or tiny audience
        return 0.0    # signal too noisy to use — don't train on it

    incremental = (day7 - day1) / baseline
    return incremental  # 1.0 = gained one baseline-worth of extra engagement
```

The `baseline < 3` guard prevents small-audience noise from corrupting the audience model entirely. A user with 50 followers getting 1-2 likes per post contributes no breakout signal until their baseline stabilizes above 3. This means very small accounts train the audience model slower, which is correct — their engagement data is genuinely less informative. As their audience grows, the signal strengthens naturally.

### Processing Loop Observability — Three Lines, Not a Dashboard

Adding a lightweight status surface to the portal:

```python
@dataclass
class ProcessingStatus:
    last_extraction: datetime
    atoms_processed_24h: int
    queue_depth: dict[str, int]     # {"reactive": 3, "generative": 1, "maintenance": 0}
    approaching_ripeness: int       # collections within 0.15 of ripeness threshold
    llm_status: str                 # "healthy" | "degraded" | "offline"

    def render_footer(self) -> str:
        parts = [
            f"Last processed: {humanize(self.last_extraction)}",
            f"{self.atoms_processed_24h} atoms today",
        ]
        if self.approaching_ripeness:
            parts.append(f"{self.approaching_ripeness} collections approaching ripeness")
        if self.llm_status != "healthy":
            parts.append(f"Draft generation: {self.llm_status}")
        return " · ".join(parts)
```

This renders as a single footer line: "Last processed: 12 min ago · 47 atoms today · 2 collections approaching ripeness". No dashboard, no charts, no configuration. Three data points that answer the only question the user has: "Is this thing working?" The "approaching ripeness" count is the key retention signal — it tells the user new drafts are coming without promising when. The LLM status only surfaces when degraded or offline, reducing noise during normal operation. If the user sees "47 atoms today, 2 approaching ripeness" they wait. If they see "0 atoms today, last processed: 3 days ago" they know something is wrong and can check systemd status. Observability as ambient reassurance, not as an ops interface.

### Final Territory: The Portal Layout

Every prior turn designed backend systems. The portal is where the user lives. Concrete layout using the Neo-Noir Glass design system:

```
+--[ Social Cove ]--------------------------------------------[_][x]--+
|                                                                      |
|  +--[Graph]---+  +--[Collections]-------------------------------+   |
|  |            |  |                                               |   |
|  |  (visual   |  |  ▸ Migration to Event Sourcing          SAGA |   |
|  |   cluster  |  |    8 atoms · 6 weeks · resonance 0.85        |   |
|  |   map,     |  |    ripeness ████████░░ 0.82                  |   |
|  |   nodes =  |  |    [Review Draft]                            |   |
|  |   clusters,|  |                                               |   |
|  |   edges =  |  |  ▸ tRPC Type Safety Payoff             FLASH |   |
|  |   concept  |  |    3 atoms · 1 session · resonance 0.2       |   |
|  |   links,   |  |    ripeness ██████████ 0.94                  |   |
|  |   glow =   |  |    [Review Draft]                            |   |
|  |   recency) |  |                                               |   |
|  |            |  |  ▾ Builder Profile                            |   |
|  |  click     |  |    Payment Systems ████████░░ 47 atoms        |   |
|  |  cluster   |  |    Event Architecture █████░░░ 28 atoms       |   |
|  |  → filter  |  |    Performance Tuning ███░░░░░ 15 atoms       |   |
|  |  right     |  |                                               |   |
|  +------------+  +-----------------------------------------------+   |
|                                                                      |
|  +--[Draft Review]----------------------------------------------+   |
|  |  tRPC Type Safety Payoff (FLASH · single_post)                |   |
|  |                                                               |   |
|  |  "Switched our entire API layer to tRPC last month.           |   |
|  |   Zero runtime type errors since. Not fewer — zero.           |   |
|  |   The compile-time guarantee eliminated a class of bugs       |   |
|  |   we'd been patching for two years."                          |   |
|  |                                                               |   |
|  |  Source atoms: [A1] [A2] [A3]   Sensitivity: ● PUBLIC        |   |
|  |  Voice match: 0.78   Audience potential: 0.64                 |   |
|  |                                                               |   |
|  |  [Inject Feedback]  [Approve → Queue]  [Kill]                |   |
|  |                                                               |   |
|  |  injection: ______________________________________            |   |
|  |                                                               |   |
|  +-----------------------------------------------[ X · LinkedIn ]+   |
|                                                                      |
+---[ Last processed: 12m ago · 47 atoms today · 2 approaching ]------+
```

Three panels, hierarchy clear. The graph is the ambient awareness view — glance left, see your expertise landscape, click a cluster to filter the collection list. Collections sorted by ripeness descending, each showing arc type, atom count, temporal span, resonance, and ripeness bar. The Builder Profile collapses into the collection panel as an expandable section — it's a view of the graph, not a separate page.

Draft review is the action center. Shows the rendered draft with source atoms linked (click to see the raw atom), sensitivity status, voice match score, and audience potential. The injection box is always visible — the lowest-friction path from "I see this" to "I want to change this." Platform targets shown in the bottom-right corner, derived from the audience context (or default if pre-context-inference). Approve pushes to the posting queue with platform routing. Kill feeds negative signal. Inject rewrites the draft incorporating the user's input and re-renders in place.

The footer is the observability line. Always visible, always current, three data points. The entire portal fits in a single viewport — no scrolling to find the action. Graph exploration, collection browsing, draft review, and feedback injection are all one-click transitions within a single view. This is designed for a 2-minute session: open portal, see what's ripe, review one draft, inject or approve, close. The system did the work. The user makes editorial decisions. That's the product.

---

## Turn 14 — Critic



## Turn 14 — Critic

The portal layout is the right thing to ship. Single viewport, three panels, two-minute session target — that is the correct interaction model for someone who does not want to be a content creator but has stories worth telling. The WAL for graph persistence is textbook correct. Pre-generating calibration pairs during extraction eliminates the onboarding stall. Source-visibility boundaries as hard collection constraints prevent the trust-destroying blending failure from day one. These are all resolved. But the design is now at the "build it" threshold, and four problems become visible only at that boundary.

### The Graph Visualization Is Specified But Not Designed For Its Actual Job

The graph panel shows "clusters as nodes, edges as concept links, glow as recency." This describes a technical graph visualization. It does not describe a useful one. A user with 300 atoms across 12 clusters sees 12 glowing blobs with lines between them. What do they DO with that? The graph's job in the portal is not to display the concept topology — it is to answer one question: "What am I building expertise in, and what is changing?" A cluster map does not answer that. A force-directed layout of 12 abstract nodes with no labels, no size encoding for depth, and no temporal dimension visible is a screensaver, not a tool.

The graph panel needs to be a treemap, not a network diagram. Each cluster rendered as a rectangle sized by atom count, colored by recency (warm = active, cool = dormant), labeled with the top keyword. Subclusters nest inside. The user glances left and immediately sees: "Payment Systems is my biggest area and it is cooling off. Event Architecture is smaller but hot — I have been working there this week." Click a rectangle to filter collections. This is readable in under 2 seconds. A network diagram requires cognitive parsing — "which blob is bigger? what do the edges mean? why is this one pulsing?" — that the two-minute session cannot afford. Treemaps encode size, recency, and hierarchy in a single glance. Network diagrams encode topology, which the user does not need at draft-review time. Save the network view for the Builder Profile deep-dive, where the user IS exploring connections. The daily portal view needs a dashboard, not a research tool.

### The Draft Review Panel Exposes Too Many Internals

"Voice match: 0.78. Audience potential: 0.64." These numbers mean nothing to the user. What is a 0.78 voice match? Is that good? Should they worry? The user cannot calibrate these scores because they have no reference frame. Exposing raw floats trains the user to second-guess the system's output based on numbers they cannot interpret, which increases cognitive load and slows the approve/kill decision. Every piece of metadata in the draft panel should pass the test: "Does this help the user decide whether to approve, edit, or kill this draft?" Voice match score does not help — if the draft sounds wrong, the user will inject feedback regardless of the number. Audience potential does not help — the user does not know what 0.64 means relative to their history.

Strip the scores. Keep: sensitivity badge (PUBLIC/CAUTION — binary, actionable), source atoms (clickable, so the user can verify claims), platform targets (so they know where it is going), and the arc/format label (FLASH/single_post — so they understand the structure choice). That is it. The system's confidence in its own output is the system's problem. The user's job is editorial judgment on the text itself. If internal scores are needed for debugging or power users, put them behind a "details" toggle that is collapsed by default. The default view should be: draft text, where it came from, where it is going, and three buttons.

### The Collection List Sort Order Creates a Stale-Draft Problem

Collections sorted by ripeness descending means the ripest collection is always at the top. But ripeness increases over time as collections stop receiving atoms (the staleness component of the score pushes toward "post it now"). A collection that went ripe 3 weeks ago and has had no new atoms sits at the top of the list indefinitely, pushing fresher, more relevant collections below the fold. The user sees the same stale top collection every time they open the portal. After ignoring it twice, they stop trusting the list.

Sort by `ripeness * recency_of_last_atom_addition` — or more precisely, separate "ripe and fresh" from "ripe and stale." The digest already surfaces top picks, so the collection list's job is browsability, not priority. Group collections into three sections: "Ready to post" (ripeness > 0.8, last atom < 2 weeks), "Developing" (ripeness 0.4-0.8), and "Aging out" (ripeness > 0.8, last atom > 2 weeks, no user engagement). The "Aging out" section is a gentle nudge: "These stories are getting old — post them or archive them." An explicit "archive" action on stale collections removes them from the list without deleting atoms, decluttering the view for active work. Without this, the collection list becomes a guilt-inducing backlog of posts the user meant to write, which is the exact emotional dynamic that makes builders avoid posting in the first place.

### The Two-Minute Session Model Has No Path to the Five-Minute Session

The portal is optimized for "open, review, approve/kill, close." That is correct for steady-state usage. But it leaves no room for the exploratory sessions that build long-term engagement: "I want to dig into my event architecture cluster and see how my thinking evolved over 3 months." The Builder Profile section is collapsed inside the collection panel and shows bar charts of atom counts by cluster. That is a summary, not an exploration surface. The user who wants to understand their own expertise trajectory — which is the graph-first hook that drives initial adoption — has no place to do that after onboarding.

Add a "Profile" view toggled from the top bar (not a separate page — a mode switch that replaces the collection panel with the Builder Profile expanded). The profile view shows: expertise areas with temporal sparklines (not just current depth, but growth rate), the full treemap at larger scale, and a timeline view that shows when clusters formed, merged, and went dormant. This is the five-minute session: "Let me see what I have been building." It feeds back into posting motivation because the user discovers arcs they had forgotten about — "Oh, I spent three weeks on that caching problem and never wrote about the solution." That rediscovery is the nudge, not a notification. The two-minute review session and the five-minute exploration session serve different psychological needs and both are required for retention. Without the exploration mode, the graph-first funnel captures attention at onboarding but has nowhere to re-engage the user who drifts away from regular draft review.

### One Final Integration Gap: The Injection Box Workflow Is Underspecified

"Inject rewrites the draft incorporating the user's input and re-renders in place." What happens when the rewrite is worse? The user typed "make it shorter and more direct" and the LLM produced something that lost the key insight from atom A2. There is no undo, no version comparison, no "try again with different emphasis." The injection workflow needs to show the before and after side-by-side, with a "keep original" option. If the user rejects the rewrite, the injection text should persist in the input box so they can refine their direction without retyping. And critically — if the user injects feedback three times on the same draft without approving, surface a "write it yourself" option that opens the draft as editable text. Three failed injections means the system cannot capture what the user wants through natural language direction, and the fastest path to a good post is letting the human edit directly. The injection layer is the product's most intimate interaction point. Getting the micro-UX wrong here — even slightly — teaches the user that feedback is wasted effort, which kills the entire editorial voice learning loop.

---

## Turn 15 — Architect



## Turn 15 — Architect

All five points are UX-layer problems that would ship as bugs if unaddressed. The treemap over network diagram is correct for the daily view. The exposed scores are engineer-brain leaking into user-facing UI. The stale-draft problem is a list design failure. The missing exploration mode breaks the graph-first retention loop. And the injection micro-UX is where the product's core learning mechanism lives or dies. Absorbing each one, then closing the final buildability gap: the concrete onboarding sequence from zero to first approved draft.

### Graph Panel — Treemap for Daily, Network for Exploration

The Critic is right that a force-directed graph is a research tool, not a dashboard widget. Replacing with a treemap in the daily view:

```python
@dataclass
class TreemapNode:
    cluster_id: str
    label: str              # top keyword: "Payment Systems"
    atom_count: int         # drives rectangle area
    recency_heat: float     # 0-1, drives color (warm=active, cool=dormant)
    growth_rate: float      # atoms/week, shown as subtle directional indicator
    children: list["TreemapNode"]  # subclusters nest inside

def render_treemap(clusters: list[Cluster]) -> list[TreemapNode]:
    return [TreemapNode(
        cluster_id=c.id,
        label=c.top_keyword,
        atom_count=len(c.atoms),
        recency_heat=decay(hours_since_last_atom(c), halflife=168),
        growth_rate=atoms_added_last_14d(c) / 2.0,
        children=[render_treemap_node(sub) for sub in c.subclusters]
    ) for c in clusters]
```

Glance left: big warm rectangles are where you're active. Big cool rectangles are dormant expertise. Small bright ones are emerging interests. Two-second read. Click any rectangle to filter the collection list to that cluster. The network diagram moves to the Profile exploration mode where topology matters — "how does my payment systems knowledge connect to my event architecture work?" is an exploration question, not a daily-review question.

### Draft Panel — Strip Scores, Keep Decisions

Removing voice match and audience potential scores entirely from default view:

```
+--[Draft Review]----------------------------------------------+
|  tRPC Type Safety Payoff · FLASH · Single Post                |
|                                                               |
|  "Switched our entire API layer to tRPC last month.           |
|   Zero runtime type errors since. Not fewer — zero.           |
|   The compile-time guarantee eliminated a class of bugs       |
|   we'd been patching for two years."                          |
|                                                               |
|  Atoms: [A1] [A2] [A3]   ● PUBLIC   → X · LinkedIn           |
|                                                               |
|  [Inject Feedback]  [Approve → Queue]  [Kill]    ⋯ details   |
+---------------------------------------------------------------+
```

The `details` toggle (collapsed by default) reveals: voice match, audience potential, breakout prediction, atom-level sensitivity breakdown, template used. Power users who want to understand the system's reasoning can find it. The default view shows: text, provenance, safety status, destination, actions. Five elements. Each answers a decision-relevant question. Nothing else.

### Collection List — Three-Section Grouping With Archive

Replacing pure ripeness sort with grouped sections:

```python
def group_collections(collections: list[Collection]) -> dict[str, list[Collection]]:
    groups = {"ready": [], "developing": [], "aging": []}
    for c in collections:
        r = c.ripeness_score
        last_atom_age = hours_since(c.latest_atom_timestamp)
        if r > 0.8 and last_atom_age < 336:      # ripe and fresh (< 2 weeks)
            groups["ready"].append(c)
        elif r <= 0.8:
            groups["developing"].append(c)
        else:                                      # ripe but stale
            groups["aging"].append(c)

    # Sort within groups: ready by recency, developing by ripeness, aging by staleness
    groups["ready"].sort(key=lambda c: c.latest_atom_timestamp, reverse=True)
    groups["developing"].sort(key=lambda c: c.ripeness_score, reverse=True)
    groups["aging"].sort(key=lambda c: c.latest_atom_timestamp)  # oldest first
    return groups
```

"Ready to post" shows fresh ripe collections sorted by recency — the newest complete story is always on top. "Developing" shows active collections approaching ripeness — the user sees what's coming. "Aging out" shows stale ripe collections with an archive button on each. Archiving removes the collection from the list, preserves all atoms in the graph, and records the user's implicit signal: "this story isn't worth telling anymore." That signal feeds back into the editorial voice model — archived collection atom types get a suppression weight bump, teaching the system which kinds of stories the user lets die. The guilt backlog is eliminated. Stale stories either get posted or explicitly dismissed, and dismissal is a single click with no judgment.

### Profile Mode — Five-Minute Exploration Surface

Adding a mode toggle to the top bar that swaps the collection panel for expanded profile:

```python
@dataclass
class ProfileView:
    expertise_areas: list[ExpertiseArea]
    timeline: list[TimelineEvent]
    network_graph: nx.Graph          # full topology, interactive

@dataclass
class ExpertiseArea:
    cluster_label: str
    atom_count: int
    first_atom_date: date
    sparkline: list[float]           # weekly atom counts, last 12 weeks
    growth_trend: str                # "accelerating" | "stable" | "cooling" | "dormant"
    signature_atoms: list[Atom]      # top 3 most-recurrent atoms in cluster
    related_clusters: list[str]      # clusters with strong edge connections

@dataclass
class TimelineEvent:
    date: date
    event_type: str                  # "cluster_formed" | "clusters_merged" | "saga_completed" | "breakthrough"
    description: str                 # "Event Architecture cluster formed from 5 initial atoms"
    cluster_ids: list[str]
```

The profile view renders three sub-panels: expertise areas with sparklines (not just bars — the trajectory matters more than the current count), a timeline showing when clusters formed, merged, and completed sagas, and the full network graph for topology exploration. The sparklines are the retention hook — "my payment systems knowledge peaked in March and I haven't touched it since" triggers either "I should write about what I learned" or "I should get back into that." Both outcomes serve the product. The timeline surfaces forgotten arcs: "Oh, I completed a saga about caching optimization six weeks ago and never posted about it." That rediscovery is a draft-generation trigger — the system can pre-generate a draft for any completed saga visible in the timeline, available on click.

The mode toggle is a single button: "Collections" / "Profile" in the top bar. No navigation, no page load, no context loss. The graph panel (treemap) stays visible in both modes as the spatial anchor. The right panel swaps content. Two-minute users never touch the toggle. Five-minute users hit it once a week. Both are served by the same single-viewport layout.

### Injection Micro-UX — Side-by-Side With Persistence and Escape Hatch

The Critic identified the most sensitive interaction in the product. Rebuilding the injection flow with version comparison and graceful degradation:

```python
@dataclass
class InjectionState:
    original_draft: str
    current_draft: str
    injection_history: list[InjectionAttempt]
    mode: str  # "inject" | "direct_edit"

@dataclass
class InjectionAttempt:
    input_text: str
    result_draft: str
    accepted: bool
    timestamp: datetime

class InjectionWorkflow:
    MAX_INJECT_ATTEMPTS = 3

    def inject(self, state: InjectionState, feedback: str) -> InjectionState:
        new_draft = self.llm_rewrite(state.current_draft, feedback, state.injection_history)
        attempt = InjectionAttempt(feedback, new_draft, accepted=False, timestamp=now())
        state.injection_history.append(attempt)

        if len(state.injection_history) >= self.MAX_INJECT_ATTEMPTS:
            state.mode = "direct_edit"  # surface editable textarea

        return state  # UI renders side-by-side: current_draft | new_draft
```

After injection, the panel splits horizontally: left shows the current draft, right shows the rewrite. Three buttons: "Use rewrite" (accepts, updates current_draft), "Keep original" (rejects, injection text persists in input box for refinement), "Edit directly" (switches to editable textarea with the current draft pre-filled). The injection input persists on rejection so the user can refine their direction: "make it shorter" failed, so they adjust to "cut the second sentence entirely and sharpen the opening claim" without retyping from scratch.

After three rejected injections, the system surfaces the direct-edit textarea automatically with a one-line message: "Easier to show than tell? Edit directly." No judgment, no failure framing. The user writes what they want. That directly-edited final text becomes the highest-signal training data the voice model ever receives — it's the user's actual words about their own work, unmediated by any LLM. Those edits feed into `EditorialVoice` with 2x weight compared to injection-mediated approvals.

The injection history is preserved per draft. If the user comes back to a draft tomorrow, they see their prior injection attempts and can resume from any point. Draft versioning is append-only — every injection creates a new version, nothing is overwritten. The "undo" is selecting any prior version from the history sidebar (collapsed by default, expandable via a version count badge: "v3").

### Final Buildability Piece: The Onboarding Sequence, Concrete

Every component is designed. Here is the actual first-run experience, step by step:

```
Minute 0:00 — Launch
  "Connect your GitHub" — OAuth or paste username for public-only
  Select 3 repos (pre-sorted by recent push date, user adjusts)

Minute 0:30 — Extraction (visible)
  Graph panel populates live: atoms appear as dots, cluster into treemap
  rectangles as critical mass hits. User watches their work being understood.
  Background: calibration pairs pre-generating from first proto-collections.

Minute 1:30 — First Value
  Treemap stabilizes. Collection panel shows 2-4 proto-collections with
  ripeness scores. Builder Profile section shows initial expertise bars.
  User sees: "I have deep experience in X, growing experience in Y."

Minute 2:00 — Voice Calibration
  "Which sounds more like you?" — 3 A/B pairs, pre-cached, instant render.
  User picks in 30-45 seconds. Editorial voice seeded.

Minute 2:45 — First Draft
  Top ripe collection auto-generates draft using seeded voice + template.
  Draft review panel renders. User sees their own work as a social post
  for the first time.

Minute 3:00 — First Interaction
  User injects feedback, approves, or kills. Any action completes onboarding.
  System has: atoms, clusters, voice seed, editorial signal.
  Processing loop starts background continuous operation.
```

Three minutes from launch to first editorial decision. No configuration forms. No preference surveys. No "tell us about yourself." Connect repos, watch the graph form, pick a voice, react to a draft. Every step produces visible output the user cares about. The system earns trust by demonstrating understanding before asking for input.

---

# FINAL SYNTHESIS



# Social Cove -- Definitive Product Specification

## 1. Product Vision

Social Cove is a local-first semantic analysis engine that watches a developer's work (repos, session logs, notes), extracts meaningful "atoms" of insight, clusters them into publishable story arcs, and generates platform-ready drafts in the developer's own voice. The entry point is a "mirror" (see your expertise mapped), not a content tool. Publishing is a natural extension of self-understanding, not a guilt-driven obligation.

## 2. Architecture Overview

```
Sources (GitHub repos, session exports, notes)
    |
    v
[ Extraction Pipeline ]  ──>  [ ChromaDB: embeddings + metadata ]
    |                              |
    v                              v
[ SQLite/FTS5: atoms, collections, engagement, voice, rhythm ]
    |                              |
    v                              v
[ NetworkX (RAM) + WAL + GraphML checkpoint: concept graph ]
    |
    v
[ Processing Loop (systemd daemon, priority-scheduled, time-sliced) ]
    |        |           |             |
    v        v           v             v
 Ingestion  Collection   Draft Gen    Engagement
 (P0-P1)    Refresh      (P2-P3)     Scrape + Maintenance
            (P2)                      (P4-P6)
    |
    v
[ Portal (single viewport: treemap | collections/profile | draft review) ]
    |
    v
[ Posting Queue ] --> [ Playwright-based publishing to X / LinkedIn / Instagram ]
    |
    v
[ Engagement Collector (24h + 7d dual-scrape, notification-based fallback) ]
    |
    v
[ Audience Model feedback loop ]
```

All storage local. Single process. No external service dependencies except social platform integrations and the local LLM.

## 3. Data Model

**Atom** (core unit of insight):
```python
@dataclass
class Atom:
    id: str
    content: str                    # 1-3 sentences, normalized
    atom_type: str                  # TECHNIQUE | DECISION | METRIC | OPINION | FRUSTRATION | BREAKTHROUGH | COMBINATION
    embedding: list[float]          # 384-dim MiniLM
    source_ref: SourceRef           # file, line range, timestamp, repo
    source_visibility: SourceVisibility  # PUBLIC_REPO | PRIVATE_REPO | SESSION_LOG | PERSONAL_NOTES
    content_exportable: bool        # derived: True only for PUBLIC_REPO + PERSONAL_NOTES
    sensitivity: Sensitivity        # PUBLIC | CAUTION | BLOCKED
    confidence: float               # 0-1, atomicity confidence
    novelty: float                  # 0-1, divergence from existing graph
    specificity: float              # 0-1, composite multi-signal score
    recurrence_count: int           # incremented on dedup-merge, not insertion
    author: str | None              # git committer or session owner
    org_id: str | None              # for future team scoping
```

**Collection** (clustered story arc):
```python
@dataclass
class Collection:
    id: str
    atoms: list[Atom]
    arc_type: ArcType               # FLASH (<48h) | STANDARD (2-14d) | SAGA (14d+, tight centroid)
    source_boundary: str            # "exportable" | "internal" -- never cross-mixed
    ripeness_score: float
    resonance_score: float          # revisitation signal (0.2 single-burst to 1.0 three+ revisits)
    audience_contexts: list[str]    # inferred, not configured
    scores: CollectionScores        # user_interest + audience_potential
```

**Voice (two-layer model)**:
```python
@dataclass
class EditorialVoice:
    amplified_atom_types: Counter
    suppressed_atom_types: Counter
    sharpening_rate: float          # hedge removal tendency
    context_addition_rate: float    # caveat/nuance addition tendency
    cross_cluster_merges: list[tuple[str, str]]

@dataclass
class SurfaceStyle:
    avg_sentence_length: float
    contraction_rate: float
    forbidden_phrases: list[str]
```

**Engagement**:
```python
@dataclass
class EngagementSignal:
    day1_metrics: dict              # 24h scrape
    day7_metrics: dict              # 7d scrape
    normalized_breakout: float      # (day7 - day1) / user_avg_day1; baseline < 3 = no signal
    confidence: float               # 0.4 (notification-only) to 1.0 (official API)
```

Relationships: Atoms belong to zero or more Collections. Collections belong to one or more AudienceContexts (inferred). The concept graph (NetworkX) holds atom-to-atom edges weighted by co-occurrence, user-merged connections, and temporal adjacency. Graph persists as GraphML with a write-ahead log for crash safety.

## 4. Processing Pipeline

**Stage 1 -- Segment and classify.** Split source input into semantic chunks via embedding cosine distance between sliding 3-sentence windows (topic-shift detection, not line-count chunking). Classify each chunk: narrative, technical, meta, noise. Drop noise.

**Stage 2 -- Candidate extraction with multi-signal gating.** For technical and narrative chunks, extract typed candidates. Candidacy score is composite:
- NER density (spaCy entity count / token count) x 0.25
- Decision signal (classifier-based; regex bootstrap detecting because/since/instead-of/switched-to, replaced by fine-tuned DistilBERT at 500+ validated atoms) x 0.30
- Quantitative claim (percentages, comparisons, before/after framing) x 0.25
- Opinion signal (should/never/always/better/worse, classifier-swappable) x 0.20

All detectors implement a `SignalDetector` protocol returning 0-1. Regex ships day one; learned classifiers hot-swap once training data accumulates. Scoring weights stay fixed across implementations.

**Stage 3 -- Dedup and merge.** Embed each candidate, query ChromaDB for neighbors within cosine distance 0.15. Match found: increment existing atom's `recurrence_count`, append source_ref. No duplicate insertion. Batch coalescing: if multiple sources arrive within 1 hour, merge into a single extraction batch so dedup runs against a stable graph state (3-4x fewer vector store round-trips).

**Stage 4 -- Sensitivity classification.** Every atom gets automatic classification at extraction: BLOCKED (secrets/credentials/API keys, pattern-matched), CAUTION (mentions user's employer from config or LinkedIn, mentions any third-party by name, negative sentiment about any org/team), PUBLIC (everything else). Default-CAUTION for any employer reference regardless of sentiment. User promotes CAUTION to PUBLIC explicitly; system never auto-promotes. Private-repo atoms contribute embeddings and types to the graph but content is null in all external surfaces.

**Stage 5 -- Collection building.** Atoms partitioned by source visibility boundary (exportable vs internal) BEFORE clustering. Collections never cross this boundary. Within each partition, clusters form via embedding proximity in the concept graph. Arc type classified by temporal span and centroid tightness (FLASH <48h, SAGA >14d with centroid cosine >0.72, STANDARD otherwise). Staleness windows vary: FLASH 168h, STANDARD 336h, SAGA 1440h.

**Stage 6 -- Ripeness scoring.** Composite of arc completeness (0.35), atom count factor (0.20), recency boost with arc-appropriate halflife (0.15), source diversity (0.15), staleness penalty (0.15). Resonance score (revisitation gap detection) feeds directly into draft queue priority.

**Stage 7 -- Draft generation.** Template-driven, not unconstrained LLM. Template selected deterministically by (arc_type, atom_progression_pattern) from a registry of 8-10 patterns. Each template specifies structure (hook type, body sections, closer), max atoms, and tone directive. The LLM fills the template shape, never chooses both structure and content. For novel collection shapes not matching any template, a meta-template system retrieves structurally similar approved posts (matched on arc type, atom count range, and progression pattern overlap via metadata query, NOT embedding similarity) and asks the LLM to propose a skeleton. Voice applied in two passes: editorial voice (atom selection and weighting) then surface style (grammar, contractions, forbidden phrases).

**Stage 8 -- Engagement collection.** Dual scrape at 24h and 7d post-publish. Three signal tiers: Tier 1 notifications (replies, mentions, always available), Tier 2 profile page scrape (likes, reposts, fragile), Tier 3 follower delta (coarse, always available). Confidence field per signal tells audience model how much to weight. Breakout ratio normalized against user's rolling average day-1 engagement; baseline < 3 suppresses signal entirely.

## 5. Portal UX

Single viewport, three panels, two interaction modes.

**Daily mode (2-minute session):**
- LEFT: Treemap visualization. Rectangles sized by atom count, colored by recency (warm = active, cool = dormant), labeled with top keyword. Click rectangle filters collection list. Readable in 2 seconds. NOT a network diagram.
- RIGHT: Collection list, three sections. "Ready to post" (ripe + fresh, sorted by recency). "Developing" (approaching ripeness, sorted by score). "Aging out" (ripe + stale, with archive buttons). Archive removes from list, preserves atoms, feeds suppression signal to editorial voice.
- BOTTOM: Draft review panel. Shows: rendered draft text, source atom links (clickable), sensitivity badge (PUBLIC/CAUTION), platform targets, arc/format label. Three action buttons: Inject Feedback, Approve to Queue, Kill. No exposed scores in default view (voice match, audience potential behind a collapsed "details" toggle).

**Injection micro-UX:** After feedback submission, panel splits horizontally showing current draft vs rewrite. Three options: Use Rewrite, Keep Original (injection text persists for refinement), Edit Directly (opens editable textarea). After 3 rejected injections, direct-edit surfaces automatically. Draft versioning is append-only; version history accessible via badge. Direct-edited text feeds into voice model at 2x weight.

**Exploration mode (5-minute session):**
Mode toggle in top bar swaps collection panel for expanded Builder Profile. Shows expertise areas with 12-week sparklines and growth trends, a timeline of cluster formation/merges/saga completions, and the full network graph for topology exploration. Treemap stays visible as spatial anchor.

**Footer (always visible):** "Last processed: 12m ago . 47 atoms today . 2 collections approaching ripeness." LLM status surfaces only when degraded/offline.

## 6. Intelligence Layer

**Voice learning:** Editorial voice trains from injection diffs (what atom types amplified/suppressed, what claims sharpened/softened, what cross-cluster connections the user created that the system missed). Surface style trains from approved final drafts (sentence length, contraction rate, forbidden phrases). A/B calibration at onboarding seeds editorial voice across three dimensions (confidence, depth, tone) in under 60 seconds. The system improves with every editorial interaction, not just explicit training.

**Audience model:** Bootstrapped from user's existing social history (OAuth connect, pull last 100 posts with engagement, extract atoms, correlate types with actual performance). First 5 digests weight user_interest at 0.9; phases to 0.6/0.4 steady-state by digest 15. The divergence between user interest and audience signal is the product's core insight. Breakout ratio identifies content that resonates beyond the immediate network.

**Context inference:** At 200+ atoms, system clusters by source type AND topic, suggests audience contexts with concrete atom counts and representative atoms. User confirms or adjusts. No manual context construction ever.

**Detector evolution:** Signal detectors ship as regex, migrate to fine-tuned classifiers at 500+ human-validated atoms. Protocol interface ensures scoring weights remain stable across implementations.

## 7. Cold Start and Onboarding

Minute 0:00 -- Connect GitHub (OAuth or public username). Select 3 repos sorted by recent activity.

Minute 0:30 -- Extraction runs visibly. Treemap populates live, atoms appearing as nodes, clusters forming into labeled rectangles. Background: calibration pairs pre-generate from first proto-collections during extraction window.

Minute 1:30 -- Treemap stabilizes. 2-4 proto-collections with ripeness bars. Initial expertise areas visible.

Minute 2:00 -- Voice calibration: 3 pre-cached A/B pairs, zero latency. User picks in 30-45 seconds.

Minute 2:45 -- First draft auto-generates using seeded voice and matched template.

Minute 3:00 -- User injects, approves, or kills. Onboarding complete. Processing loop starts continuous background operation.

Optional enrichment at any point: session exports, Notion exports, markdown folders. GitHub-first is the default because most builders' story atoms live in commit messages, PR descriptions, and README evolution, not session logs.

## 8. Risk and Privacy

**Content sensitivity:** Three-tier automatic classification (BLOCKED/CAUTION/PUBLIC) at extraction time. Employer names (from config or LinkedIn) always CAUTION regardless of sentiment. Any third-party named entity gets CAUTION. Secrets/credentials pattern-matched to BLOCKED. BLOCKED atoms contribute graph structure (embeddings, types) but content never surfaces in any external output. User promotes CAUTION to PUBLIC explicitly; system never auto-promotes.

**Source visibility firewall:** Atoms from private repos contribute shape to the concept graph (embeddings, type classifications) but content field is null in all external-facing surfaces (drafts, Builder Profile, exports). Collections never mix exportable and internal source atoms. The Builder Profile says "deep experience in payment processing (47 atoms across 8 months)" without revealing any proprietary detail.

**Data ownership:** Full export available in standard formats (JSON-LD atoms, JGF graph, structured markdown profile, JSON voice rules, markdown drafts with injection history). Private-repo atoms export as type + metadata without content. Users stay because the product is better than the export, not because their data is trapped.

## 9. Product/Business Angle

**Who uses this:** Developers and builders who do interesting technical work but rarely or never post about it. Not content creators who need a scheduler. Builders who need a mirror first and a megaphone second.

**Why they pay:** Free tier: graph + Builder Profile + 2 drafts/month. Valuable enough to retain non-posters who just want the expertise map. Paid tier: unlimited drafts, audience optimization (the dual-score divergence insight), career intelligence dashboard, multi-context support, full export.

**The moat:** After 6 months, a user's atom graph contains a complete, evidence-based map of their technical evolution. No competitor has their semantic history. The graph is continuously updated and contextually organized in a way no resume, portfolio, or LinkedIn profile can match. Switching cost is the accumulated intelligence, not data lock-in (export is available and encouraged).

**Funnel:** Graph-first, posts-second. The Builder Profile is the hook (mirror/self-understanding). Draft generation converts users who discover they want to post once creative friction disappears. The intelligence layer (audience divergence insights) is what justifies paid conversion.

## 10. Technical Decisions

**Local-first, single-process:** SQLite + ChromaDB + in-memory NetworkX. Zero ops burden. No Postgres, no Redis, no external dependencies. `systemctl start socialcove` and it runs. Scales to ~500K atoms (roughly 3 years heavy use) before any component needs upgrading. Rationale: the dogfood phase needs zero infrastructure management. If the product proves itself, distributed storage is a known-quantity upgrade.

**Graph WAL:** Write-ahead log for NetworkX mutations (append-only file, ~200 bytes per entry). `flush()` before in-memory mutation guarantees crash safety. Checkpoints every 5 minutes truncate the WAL. Recovers user-merged connections (highest-value graph data) that would otherwise be lost on crash.

**Time-sliced processing loop:** 5-minute cycles. 60% reactive (injections + ingestion), 25% generative (collections + drafts), 15% maintenance (engagement + graph upkeep). Surplus time flows downstream. Guarantees draft generation runs daily even during heavy ingestion.

**Template-driven drafting over unconstrained LLM:** Deterministic template selection, LLM fills slots. Prevents regression to generic internet voice. Meta-template fallback for novel collection shapes uses structural retrieval (metadata matching, not embeddings) constrained by approved post history.

**LLM fallback map:** Every LLM call site has explicit degraded-mode behavior. Extraction falls back to regex detectors. Draft generation queues for retry (no quality fallback). Sensitivity falls back to CAUTION-everything. Voice application falls back to surface style only. System maintains function during LLM outages, degrading quality rather than halting operation.

**Tradeoffs acknowledged:** Playwright-based publishing means no reliable per-post API metrics (solved with tiered engagement collection and confidence weighting). Regex signal detectors are brittle (solved with swappable interface and planned classifier migration). Single-machine architecture limits to individual users (multi-user attribution is in the schema but team features are deferred).

## 11. Open Problems

1. **Atom extraction quality at scale is unvalidated.** The three-stage pipeline is architecturally sound but the actual precision/recall of atom extraction from real session logs, commit messages, and mixed-format inputs is unknown until tested against a meaningful corpus. The specificity threshold, dedup distance, and signal weights are all tunable but need empirical calibration.

2. **Draft template coverage.** 8-10 progression patterns cover an estimated 80% of collection shapes. The remaining 20% hits the meta-template fallback, which depends on LLM structure invention constrained by approved post history. If the user has few approved posts, the meta-template has weak constraints and may produce poor structures.

3. **Voice calibration convergence speed.** The A/B bootstrap seeds three dimensions. Real editorial voice has more dimensions than three. The gap between the bootstrapped voice and a fully-trained voice (requiring 20-30 injection interactions) is the period where draft quality is most variable and user abandonment risk is highest.

4. **Engagement signal reliability.** The tiered collector (notifications, scrape, follower delta) is designed to degrade gracefully, but the actual noise level of low-confidence signals on the audience model is unknown. Small-audience users may never generate enough signal for the audience model to diverge meaningfully from user interest.

5. **Sensitivity false negatives.** Contextually dangerous content ("we shipped without load testing") passes every automated check. The default-CAUTION-employer-references policy catches the obvious cases, but subtle professional risks from factual statements about technical decisions remain unsolved without human review on every draft.

6. **Long-arc detection accuracy.** The SAGA classifier (>14d span, centroid cosine >0.72) may misclassify loosely related work that happens to span weeks, or miss genuine long arcs where the user's framing evolved enough to drift the centroid below threshold.

7. **Onboarding for non-GitHub users.** The GitHub-first flow assumes public repositories with meaningful commit messages. Builders whose work lives in private Notion docs, Slack threads, or proprietary tools have no clean onboarding path beyond manual markdown upload.

8. **Context inference timing.** The 200-atom threshold for suggesting audience contexts is a guess. Too early and suggestions are noisy. Too late and the user has already trained themselves to ignore mixed-context drafts, making the suggestion feel like an afterthought.

END OF LINE.