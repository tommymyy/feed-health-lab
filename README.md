# Feed Health Lab

A lightweight, local-first, open-source toolkit for personal feed auditing, information diet analysis, and recommender-system counter-tuning.

**Status:** v0.1 — personal research/prototyping project.

## What this does

Feed Health Lab takes a CSV of your feed consumption records (platform, title, action, mood, duration) and produces a structured markdown report that answers:

- **"What has my feed been training my attention toward over the last 7–30 days?"**
- **"Which patterns are useful, which are repetitive, and which are pulling me into low-agency loops?"**

## How it works

1. **Ingest** — Load and validate a CSV of feed items.
2. **Classify** — Use an LLM to label each item by domain, affect, agency mode, depth, and loop type.
3. **Embed & Cluster** — Generate embeddings, cluster semantically, and cross-check LLM labels.
4. **Analyse** — Time-window decomposition, loop detection, agency balance scoring.
5. **Report** — Generate a readable markdown audit report with hypotheses and reflection questions.

## Quickstart

```bash
# 1. Clone and set up
git clone https://github.com/<your-username>/feed-health-lab.git
cd feed-health-lab
python -m venv .venv && source .venv/bin/activate  # or .venv\Scripts\activate on Windows
pip install -r requirements.txt

# 2. Configure API keys
cp .env.example .env
# Edit .env with your LLM API key

# 3. Run the demo
jupyter notebook notebooks/01_demo.ipynb
```

## Input format

A CSV with these columns (`data/sample_feed.csv`):

| Field | Description |
|-------|-------------|
| `id` | Unique row id |
| `platform` | TikTok / YouTube / Instagram / X / Reddit / Substack / Other |
| `timestamp` | When seen, liked, or logged |
| `title` | Title, caption, or short description |
| `url` | Optional link |
| `creator` | Optional creator name |
| `user_action` | watched / liked / saved / shared / searched / ignored / manually_logged |
| `source_mode` | passive_feed / active_search / subscription / friend_share / external_link |
| `user_note` | Optional reflection |
| `user_mood` | Optional self-tag |
| `watch_or_read_duration` | Optional seconds |

## Output

A markdown report (`examples/sample_report.md`) with:

- Observation window summary
- Dominant content clusters
- Repetition loops detected
- Agency balance (active vs passive)
- Affect distribution
- Possible belief/value pressures
- Suggested counter-tuning actions
- Reflection questions

## Project boundaries

This project **is**:
- A personal feed audit tool
- A local-first analysis pipeline
- A 14–21 day solo prototyping project

This project **is not**:
- A platform scraper
- A mental-health diagnosis tool
- A recommender-system replacement
- A startup or consumer product

## Ethical guardrails

- Local-first by default — your data never leaves your machine except to the LLM API you configure
- No scraping, no platform manipulation, no hidden profiling
- Reports use hedging language: "possible pattern", "observed signal", "hypothesis"
- No claims to reveal your "true self"

## License

MIT
