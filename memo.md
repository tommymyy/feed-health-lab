# Feed Health Lab — Framework Memo v0.1

## 0. One-line positioning
Feed Health Lab is a lightweight, local-first, open-source toolkit for personal feed auditing, information diet analysis, and recommender-system counter-tuning. It is not a startup plan, not a clinical/mental-health product, and not a platform automation tool. It is a small personal research/prototyping project: import feed records → structure them with LLM/embedding methods → generate a readable audit report → decide whether this is worth a second iteration.

## 1. Why this project exists
The core problem is not simply "short video is addictive." The more precise problem is that algorithmic feeds increasingly act as a personal information environment, but users usually cannot see the structure of that environment. A user may know they are scrolling too much, but not know whether the feed is pushing them into anxiety loops, consumption loops, body optimisation loops, political outrage loops, romantic uncertainty loops, or shallow productivity loops. Current platform controls are either too crude, too hidden, or too platform-owned. The project therefore starts as a mirror, not a controller: help a user see what they are being fed and how their own attention states shift over time.

## 2. Boundary: what this project is and is not
This project is:
- A personal feed audit tool.
- A local-first analysis pipeline.
- A way to convert messy feed records into topic, affect, belief/value, and agency structures.
- A repo/notebook/report project that can be finished in 14–21 days.
- A way to test whether LLM APIs can provide enough ontology-building and reasoning scaffolding without needing a separate theoretical collaborator.

This project is not:
- Not a TikTok/Douyin scraper.
- Not an automatic account manipulation tool.
- Not a mental-health diagnosis tool.
- Not a recommender-system replacement.
- Not a grand ontology of human belief.
- Not an attempt to reproduce anyone else's long-running research project.

## 3. Relevant paper extraction: OG-MAR → usable design patterns
The Subat paper reference, "Toward Culturally Aligned LLMs through Ontology-Guided Multi-Agent Reasoning," is useful not because the project should copy it directly, but because it offers a clear architecture pattern:

1. Fixed taxonomy first: define a bounded set of domains and subdomains rather than letting the model invent labels freely.
2. Summarisation agent: convert raw responses/records into category-specific summaries.
3. Ontology relations: represent relationships between categories as natural-language triples, e.g. A tends to reinforce B, A may conflict with B, A moderates B.
4. Retrieval layer: retrieve relevant ontology/context rather than passing everything into the prompt.
5. Persona/multi-agent layer: simulate different grounded perspectives.
6. Judgment agent: synthesize competing outputs under explicit constraints.
7. Human review: treat LLM-generated ontology as draft structure, not ground truth.

For Feed Health Lab, the adaptation is:
- Replace WVS survey responses with personal feed records.
- Replace cultural value taxonomy with information diet taxonomy.
- Replace demographic retrieval with user-state retrieval or time-window retrieval.
- Replace cultural alignment with personal agency / feed coherence / loop detection.
- Replace final survey-answer prediction with a feed audit report.

## 4. Product question
The smallest useful question is:
"What has my feed been training my attention toward over the last 7–30 days?"

The second useful question is:
"Which feed patterns are useful, which are repetitive, and which are pulling me into low-agency loops?"

The third useful question, saved for v0.2, is:
"What deliberate actions can I take to counter-tune the feed without quitting the platform entirely?"

## 5. v0.1 data model
The v0.1 input should be simple enough to create manually. No API dependency at the start.

Minimum `items.csv` fields:
- `id`: unique row id.
- `platform`: TikTok / YouTube / Instagram / X / Reddit / Substack / Other.
- `timestamp`: when seen, saved, liked, watched, or logged.
- `title`: title, caption, headline, or short description.
- `url`: optional.
- `creator`: optional.
- `user_action`: watched / liked / saved / shared / searched / ignored / manually_logged.
- `source_mode`: passive_feed / active_search / subscription / friend_share / external_link.
- `user_note`: optional reflection.
- `user_mood`: optional self-tag before/after consumption.
- `watch_or_read_duration`: optional.

Optional v0.2 fields:
- `why_shown`: if the platform provides "why am I seeing this."
- `screenshot_text`: OCR/manual transcript from screenshot.
- `content_type`: video / article / podcast / post / comment thread.
- `language`: EN / CN / mixed / other.
- `privacy_level`: public / personal / sensitive.

## 6. v0.1 taxonomy
Start with a small taxonomy. It can be generated and refined by LLM, but should be fixed per run.

Top-level domains:
1. Career / productivity / ambition.
2. Money / trading / business.
3. Health / fitness / body optimisation.
4. Romance / attachment / sexuality.
5. Social comparison / status.
6. Politics / geopolitics / conflict.
7. Technology / AI / future / transhumanism.
8. Entertainment / humour / low-stakes leisure.
9. Learning / long-form knowledge.
10. Consumption / lifestyle / products.
11. Identity / values / worldview.
12. Anxiety / threat / doomscrolling.

Cross-cutting labels:
- affect tone: calm / anxious / angry / aspirational / desire-triggering / shame-triggering / playful / informative.
- agency mode: active_search / intentional_learning / passive_scroll / compulsive_loop.
- depth: shallow dopamine / medium explanation / long-form understanding.
- loop type: productivity guilt loop / body optimisation loop / romantic uncertainty loop / status comparison loop / outrage loop / consumption loop / existential doom loop.

## 7. v0.1 pipeline
Step 1 — Ingest:
- Load `items.csv`.
- Validate required fields.
- Normalise timestamp, platform, action, and source mode.

Step 2 — LLM classification:
- For each item, ask an LLM API to assign top-level domains, affect tone, agency mode, depth, and loop type.
- Return strict JSON only.
- Do not allow the LLM to create unlimited new categories in v0.1.

Step 3 — Embedding and clustering:
- Generate embeddings for item text.
- Cluster items into semantic groups.
- Compare LLM taxonomy labels against embedding clusters.
- Flag mismatches where the model label and cluster do not agree.

Step 4 — Time-window analysis:
- Group by day/week/time-of-day.
- Detect topic drift.
- Detect repeated clusters.
- Identify whether passive-feed items dominate active-search items.

Step 5 — Ontology-like relation extraction:
- Build lightweight relation triples between feed categories, e.g.:
  - Career anxiety reinforces productivity guilt.
  - Body optimisation content increases social comparison.
  - Long-form learning counterbalances passive entertainment.
  - Romantic uncertainty content triggers repeated attachment analysis.
- These triples are not "truth." They are reportable hypotheses.

Step 6 — Report generation:
- Generate `sample_report.md` with structured sections:
  - Observation window.
  - Dominant clusters.
  - Repetition loops.
  - Agency balance.
  - Affect distribution.
  - Possible belief/value pressures.
  - Suggested counter-tuning actions.
  - Reflection questions.

## 8. LLM API usage pattern
A normal LLM API is enough for v0.1. The goal is not to build a novel model. The goal is to build a useful local analysis workflow.

Use LLM APIs for:
- Taxonomy classification.
- Affect and agency labelling.
- Draft ontology triples.
- Report generation.
- Reflection questions.
- Suggesting counter-tuning actions.

Use deterministic Python for:
- Data loading.
- Validation.
- Counts and distributions.
- Time grouping.
- Embedding clustering.
- Report assembly.

Use human review for:
- Whether labels feel accurate.
- Whether the report overclaims.
- Whether suggestions are useful or patronising.
- Whether the project is still a mirror rather than a controller.

## 9. Minimal repo structure
```
feed-health-lab/
├── README.md
├── memo.md
├── data/sample_feed.csv
├── src/feed_health/
│   ├── __init__.py
│   ├── ingest.py
│   ├── classify.py
│   ├── embed.py
│   ├── analyse.py
│   └── report.py
├── prompts/
│   ├── classify_item.md
│   └── generate_report.md
├── examples/sample_report.md
├── notebooks/01_demo.ipynb
└── .env.example
```

## 10. v0.1 done definition
The project is done when:
- A user can fill or edit a 50–200 row CSV.
- The script/notebook runs end-to-end.
- It generates a readable markdown report.
- The report identifies at least 3 dominant clusters and 2 repeated loops.
- It separates active-search consumption from passive-feed consumption.
- It provides suggestions without claiming medical, psychological, or moral authority.

## 11. 14-day sprint plan
Day 1–2: Write README, memo, taxonomy, sample schema.
Day 3–4: Create synthetic sample feed with 100–150 rows.
Day 5–6: Build ingest + validation.
Day 7–8: Build LLM classification prompt and JSON parser.
Day 9–10: Add embeddings/clustering and basic charts/tables.
Day 11–12: Generate sample report.
Day 13: Manual review and prompt adjustment.
Day 14: Retrospective: keep / pause / v0.2.

## 12. Landing feasibility
This is highly feasible as a solo project if kept small. The technical lift is not model innovation; it is disciplined scoping. The hardest parts are:
- Preventing taxonomy drift.
- Avoiding over-interpretation of personal data.
- Making reports useful rather than pseudo-deep.
- Not accidentally building a surveillance diary.
- Not letting the concept expand into a grand theory of belief.

Feasibility score:
- Solo toy repo: 8.5/10.
- Useful personal Obsidian workflow: 7.5/10.
- Public open-source demo: 7/10.
- Serious consumer product: 4/10 for now.
- Platform-scale recommender counter-layer: 2/10 for now.

## 13. Ethical guardrails
- Local-first by default.
- No scraping.
- No automatic platform manipulation.
- No diagnosis or mental-health claims.
- No hidden profiling of other people.
- No demographic stereotyping.
- No claim that the report reveals the user's true self.
- The report should use language like "possible pattern," "observed signal," and "hypothesis," not "you are."

## 14. Relationship/project note
This project can proceed independently. It should not depend on Subat's input, nor should it claim to be his ontology/belief-network project. If he later wants to contribute, the clean interface is one of:
- Review taxonomy.
- Suggest ontology relation types.
- Contribute a note on belief-network framing.
- Review generated report quality.
- Propose v0.2 research direction.

The project should remain Ryan-owned unless someone contributes concrete artifacts.

## 15. v0.2 options
Only after v0.1 works:
- Add YouTube Takeout parser.
- Add TikTok data export parser.
- Add Obsidian markdown import.
- Add local dashboard.
- Add comparison between two time windows.
- Add counter-tuning experiment: deliberate searches/follows for 7 days and compare feed shift.
- Add Bluesky/ATProto custom-feed experiment.
- Add longitudinal "belief pressure" map, but only with strong caveats.

## 16. Immediate next action
Create a repo named `feed-health-lab`. Add this memo as `memo.md`. Then create `data/sample_feed.csv` with 100 synthetic rows. Do not start with APIs, platform exports, or complex ontology. Start with one local CSV and one generated markdown report.
