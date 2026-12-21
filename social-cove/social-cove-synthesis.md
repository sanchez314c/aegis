# Social Cove — Final Synthesis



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