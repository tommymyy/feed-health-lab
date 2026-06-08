"""Markdown report generator.

Assembles analysis output into a readable audit report.
Uses LLM for narrative sections; deterministic for tables/stats.
"""

import os
from datetime import datetime
from pathlib import Path
from typing import Optional

from openai import OpenAI

# ── Prompt ─────────────────────────────────────────────────────────────────

_REPORT_PROMPT_PATH = Path(__file__).parent.parent.parent / "prompts" / "generate_report.md"

def _load_report_prompt() -> str:
    if _REPORT_PROMPT_PATH.exists():
        return _REPORT_PROMPT_PATH.read_text(encoding="utf-8")
    return "Generate a feed audit report. Use hedging language."


# ── Client ─────────────────────────────────────────────────────────────────

def _get_client() -> OpenAI:
    return OpenAI(
        api_key=os.getenv("LLM_API_KEY", "sk-placeholder"),
        base_url=os.getenv("LLM_BASE_URL", "https://api.openai.com/v1"),
    )


# ── Deterministic section builders ─────────────────────────────────────────

def _build_header(analysis: dict) -> str:
    w = analysis["observation_window"]
    platforms = ", ".join(f"{k} ({v})" for k, v in w["platforms"].items())
    return f"""# Feed Health Audit Report

**Generated:** {datetime.now().isoformat(timespec="minutes")}
**Observation window:** {w['date_start'][:10]} → {w['date_end'][:10]} ({w['days_span']} days)
**Total items:** {w['total_items']}
**Platforms:** {platforms}

---"""


def _build_cluster_section(clusters: list[dict]) -> str:
    if not clusters:
        return "## Dominant Clusters\n\nNo dominant clusters detected (all clusters < 5% of feed).\n"

    lines = ["## Dominant Clusters\n"]
    for i, c in enumerate(clusters, 1):
        if c["top_domains"]:
            domains = ", ".join(f"`{d}` ({n})" for d, n in c["top_domains"][:3])
            cluster_label = c['top_domains'][0][0].replace('_', ' ').title()
        else:
            domains = "(no labels — run LLM classification for domain tags)"
            cluster_label = f"Cluster {i}"
        warnings = " ⚠️ Low label coherence — LLM tags and embedding clusters disagree." if c["coherence_warning"] else ""
        lines.append(f"### {cluster_label} ({c['pct']}%){warnings}")
        lines.append(f"- **Size:** {c['size']} items ({c['pct']}% of feed)")
        lines.append(f"- **Top domains:** {domains}")
        lines.append(f"- **Intra-cluster similarity:** {c['intra_similarity']}")
        lines.append(f"- **Sample titles:**")
        for t in c["top_titles"][:3]:
            lines.append(f"  - \"{t}\"")
        lines.append("")
    return "\n".join(lines)


def _build_loops_section(loops: list[dict]) -> str:
    if not loops:
        return "## Repetition Loops\n\nNo repeated loops detected.\n"

    lines = ["## Repetition Loops\n"]
    for loop in loops:
        hours = ", ".join(f"{h}:00" for h in loop["top_hours"])
        lines.append(f"### {loop['loop_type'].replace('_', ' ').title()} ({loop['pct']}%)")
        lines.append(f"- **Occurrences:** {loop['count']} items")
        lines.append(f"- **Peak hours:** {hours}")
        lines.append(f"- **Primary platform:** {loop['top_platform']}")
        lines.append(f"- **Sample items:**")
        for t in loop["sample_titles"]:
            lines.append(f"  - \"{t}\"")
        if loop["pct"] > 20:
            lines.append(f"- ⚠️ This loop represents >20% of your feed — consider intervention.")
        lines.append("")
    return "\n".join(lines)


def _build_agency_section(analysis: dict) -> str:
    ab = analysis["agency_balance"]
    sm = analysis["source_mode_breakdown"]
    sm_str = ", ".join(f"{k}: {v}" for k, v in sm.items())

    # Passive ratio trend
    trend_lines = []
    for d in analysis.get("passive_ratio_by_day", []):
        trend_lines.append(f"  - {d['date'][:10]}: {d['passive_pct']}% passive")

    trend_str = "\n".join(trend_lines[:14])  # max 14 days

    return f"""## Agency Balance

| Mode | Count | Percentage |
|------|-------|------------|
| Active (search, subscription, intentional) | {ab['active']} | {ab['active_pct']}% |
| Passive (algorithmic feed) | {ab['passive']} | {ab['passive_pct']}% |

**Source mode breakdown:** {sm_str}

### Daily passive ratio trend
{trend_str}

**Interpretation:** {"Your feed is predominantly passive — the algorithm is driving most of what you see." if ab['passive_pct'] > 60 else "You maintain a reasonable balance between active and passive consumption." if ab['passive_pct'] < 40 else "Your feed is a mix of active and passive consumption, with some algorithmic influence."}
"""


def _build_affect_section(analysis: dict) -> str:
    ad = analysis["affect_distribution"]
    lines = ["## Affect Distribution\n", "| Affect Tone | Count | Percentage |", "|-------------|-------|------------|"]
    for tone, pct in sorted(ad["percentages"].items(), key=lambda x: x[1], reverse=True):
        lines.append(f"| {tone} | {ad['counts'][tone]} | {pct}% |")

    # Flag dominant negative
    negative_affects = {"anxious", "angry", "shame_triggering", "desire_triggering"}
    neg_pct = sum(pct for tone, pct in ad["percentages"].items() if tone in negative_affects)
    if neg_pct > 40:
        lines.append(f"\n⚠️ Negative/activating affects total {neg_pct:.1f}% — this may warrant attention.\n")

    return "\n".join(lines)


def _build_triples_section(triples: list[dict]) -> str:
    if not triples:
        return "## Possible Belief/Value Pressures\n\nNo relation triples extracted (insufficient data).\n"

    lines = ["## Possible Belief/Value Pressures\n"]
    lines.append("*These are hypotheses based on co-occurrence patterns — not causal claims.*\n")
    for t in triples[:15]:
        lines.append(f"- **{t['subject'].replace('_', ' ').title()}** {t['relation'].replace('_', ' ')} **{t['object'].replace('_', ' ').title()}** — {t['hypothesis']}")
    return "\n".join(lines)


def _build_suggestions(loops: list[dict], agency: dict) -> str:
    lines = ["## Suggested Counter-Tuning Actions\n"]
    lines.append("*Small experiments — not prescriptions.*\n")

    suggestions = []

    if agency["passive_pct"] > 50:
        suggestions.append("- **Increase active search:** For the next 3 days, start each platform session with a deliberate search instead of opening the feed. Track whether your passive ratio drops.")

    for loop in loops[:3]:
        lt = loop["loop_type"].replace("_", " ")
        suggestions.append(f"- **Interrupt the {lt}:** When you notice items like \"{loop['sample_titles'][0] if loop['sample_titles'] else '...'}\", pause and ask: 'Is this adding value right now?' Consider muting the source for 48 hours.")

    suggestions.append("- **Platform rotation:** If one platform dominates a particular loop, try switching to a different platform for the same content category (e.g. Substack instead of X for long-form).")
    suggestions.append("- **Scheduled check-in:** Designate one 20-minute window per day for feed consumption rather than scattered scrolling.")

    for s in suggestions[:5]:
        lines.append(s)

    return "\n".join(lines)


def _build_reflection_questions() -> str:
    return """## Reflection Questions

1. Which cluster or loop surprised you the most? Why?
2. When you look at the passive ratio trend — were there days where you felt more in control? What was different about those days?
3. If your feed were a person whispering in your ear all day, what would they be saying? Would you trust them?
4. What content category do you *wish* appeared more in this report?
5. After reading this, what's one small change you'd be willing to try for 48 hours?
"""


# ── LLM narrative ──────────────────────────────────────────────────────────

def _generate_narrative(analysis: dict, use_llm: bool = True) -> str:
    """Generate the opening narrative paragraph using LLM, or a deterministic fallback."""
    if not use_llm:
        w = analysis["observation_window"]
        return (f"Over {w['days_span']} days, {w['total_items']} feed items were logged across "
                f"{len(w['platforms'])} platforms. The analysis below surfaces patterns in topic, "
                f"affect, agency, and repeated loops — using LLM classification and embedding clustering. "
                f"All interpretations are hypotheses, not diagnoses.")

    api_key = os.getenv("LLM_API_KEY", "sk-placeholder")
    if not api_key or api_key == "sk-placeholder":
        return _generate_narrative(analysis, use_llm=False)

    client = _get_client()
    model = os.getenv("LLM_MODEL", "gpt-4o-mini")
    system_prompt = _load_report_prompt()

    # Build a compact summary for the LLM
    summary = {
        "window": analysis["observation_window"],
        "top_domains": dict(sorted(analysis["domain_distribution"].items(), key=lambda x: x[1], reverse=True)[:5]),
        "top_affects": dict(sorted(analysis["affect_distribution"]["percentages"].items(), key=lambda x: x[1], reverse=True)[:3]),
        "agency": analysis["agency_balance"],
        "loop_count": len(analysis["loops"]),
    }

    user_msg = f"Analysis summary:\n```json\n{__import__('json').dumps(summary, indent=2)}\n```\n\nWrite the opening narrative paragraph (3-5 sentences). Use hedging language."

    try:
        resp = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_msg},
            ],
            temperature=0.5,
            max_tokens=400,
        )
        return resp.choices[0].message.content.strip()
    except Exception:
        return _generate_narrative(analysis, use_llm=False)


# ── Main ───────────────────────────────────────────────────────────────────

def generate_report(
    analysis: dict,
    use_llm_narrative: bool = True,
) -> str:
    """Generate the full markdown report.

    Args:
        analysis: The dict returned by analyse.run_analysis().
        use_llm_narrative: Whether to call the LLM for the opening paragraph.

    Returns:
        Complete markdown string ready to write to file.
    """
    sections = [
        _build_header(analysis),
        "",
        _generate_narrative(analysis, use_llm=use_llm_narrative),
        "",
        _build_cluster_section(analysis["dominant_clusters"]),
        "",
        _build_loops_section(analysis["loops"]),
        "",
        _build_agency_section(analysis),
        "",
        _build_affect_section(analysis),
        "",
        _build_triples_section(analysis["relation_triples"]),
        "",
        _build_suggestions(analysis["loops"], analysis["agency_balance"]),
        "",
        _build_reflection_questions(),
        "",
        "---",
        "",
        "*Report generated by Feed Health Lab v0.1. All interpretations are hypotheses — not diagnoses, not truths.*",
    ]
    return "\n".join(sections)


def save_report(report: str, path: str | Path = "examples/sample_report.md") -> Path:
    """Save the report to a file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(report, encoding="utf-8")
    return path
