"""Distribution analysis, loop detection, agency scoring, and ontology triples."""

from collections import Counter, defaultdict
from datetime import timedelta
from typing import Optional

import pandas as pd


# ── Distributions ──────────────────────────────────────────────────────────

def affect_distribution(df: pd.DataFrame) -> dict:
    """Count of each affect tone."""
    counts = df["affect_tone"].value_counts().to_dict()
    total = len(df)
    pct = {k: round(v / total * 100, 1) for k, v in counts.items()}
    return {"counts": counts, "percentages": pct, "total": total}


def agency_balance(df: pd.DataFrame) -> dict:
    """Active vs passive split."""
    total = len(df)
    passive = int(df["is_passive"].sum())
    active = total - passive
    return {
        "active": active,
        "passive": passive,
        "active_pct": round(active / total * 100, 1) if total else 0,
        "passive_pct": round(passive / total * 100, 1) if total else 0,
        "total": total,
    }


def source_mode_breakdown(df: pd.DataFrame) -> dict:
    """Breakdown by source_mode."""
    return df["source_mode"].value_counts().to_dict()


def platform_breakdown(df: pd.DataFrame) -> dict:
    """Items per platform."""
    return df["platform"].value_counts().to_dict()


def domain_distribution(df: pd.DataFrame) -> dict:
    """Flatten domain lists and count."""
    all_domains = []
    for doms in df["domains"]:
        if isinstance(doms, list):
            all_domains.extend(doms)
    return dict(Counter(all_domains))


def depth_distribution(df: pd.DataFrame) -> dict:
    """Shallow / medium / longform breakdown."""
    return df["depth"].value_counts().to_dict()


# ── Time-window analysis ───────────────────────────────────────────────────

def daily_volume(df: pd.DataFrame) -> pd.DataFrame:
    """Items per day."""
    daily = df.groupby("date").size().reset_index(name="count")
    daily["date"] = pd.to_datetime(daily["date"])
    return daily.sort_values("date")


def hourly_heatmap(df: pd.DataFrame) -> pd.DataFrame:
    """Items per hour of day."""
    return df.groupby("hour").size().reset_index(name="count")


def passive_ratio_by_day(df: pd.DataFrame) -> pd.DataFrame:
    """Passive ratio per day — reveals agency drift over time."""
    daily = df.groupby("date").agg(
        total=("is_passive", "count"),
        passive=("is_passive", "sum"),
    ).reset_index()
    daily["passive_pct"] = (daily["passive"] / daily["total"] * 100).round(1)
    daily["date"] = pd.to_datetime(daily["date"])
    return daily.sort_values("date")


# ── Loop detection ─────────────────────────────────────────────────────────

def detect_loops(df: pd.DataFrame, min_occurrences: int = 3) -> list[dict]:
    """Detect repeated loop types.

    Returns a list of dicts with loop_type, count, pct, top_hours, top_platform, sample_titles.
    """
    loops = df[df["loop_type"] != "none"]
    if len(loops) == 0:
        return []

    loop_counts = loops["loop_type"].value_counts()
    total = len(df)
    results = []

    for loop_type, count in loop_counts.items():
        if count < min_occurrences:
            continue
        subset = df[df["loop_type"] == loop_type]
        top_hours = subset["hour"].value_counts().head(3).index.tolist()
        top_platform = subset["platform"].value_counts().index[0] if len(subset) else "unknown"
        sample_titles = subset["title"].head(3).tolist()

        results.append({
            "loop_type": loop_type,
            "count": int(count),
            "pct": round(count / total * 100, 1),
            "top_hours": top_hours,
            "top_platform": top_platform,
            "sample_titles": sample_titles,
        })

    # Sort by count desc
    results.sort(key=lambda x: x["count"], reverse=True)
    return results


# ── Ontology-like relation triples ─────────────────────────────────────────

def extract_relation_triples(df: pd.DataFrame) -> list[dict]:
    """Generate lightweight relation hypotheses between feed categories.

    These are simple co-occurrence signals, not causal claims.
    """
    triples = []

    # 1. Domain co-occurrence
    domain_pairs = Counter()
    for doms in df["domains"]:
        if isinstance(doms, list) and len(doms) >= 2:
            for i in range(len(doms)):
                for j in range(i + 1, len(doms)):
                    pair = tuple(sorted([doms[i], doms[j]]))
                    domain_pairs[pair] += 1

    for (a, b), count in domain_pairs.most_common(10):
        if count >= 2:
            triples.append({
                "subject": a,
                "relation": "co_occurs_with",
                "object": b,
                "strength": count,
                "hypothesis": f"{a} and {b} frequently appear together in this feed (co-occurrence = {count}).",
            })

    # 2. Affect → Loop
    for affect in df["affect_tone"].unique():
        subset = df[df["affect_tone"] == affect]
        loops = subset[subset["loop_type"] != "none"]["loop_type"].value_counts()
        for loop_type, count in loops.head(3).items():
            if count >= 2:
                triples.append({
                    "subject": affect,
                    "relation": "frequently_precedes",
                    "object": loop_type,
                    "strength": count,
                    "hypothesis": f"Items with {affect} affect frequently belong to {loop_type} (n={count}).",
                })

    # 3. Platform → Affect
    for platform in df["platform"].unique():
        subset = df[df["platform"] == platform]
        if len(subset) < 3:
            continue
        top_affect = subset["affect_tone"].value_counts().index[0]
        top_count = int(subset["affect_tone"].value_counts().iloc[0])
        triples.append({
            "subject": platform,
            "relation": "predominantly_delivers",
            "object": top_affect,
            "strength": top_count,
            "hypothesis": f"{platform} predominantly delivers {top_affect} content ({top_count}/{len(subset)} items).",
        })

    return triples


# ── Full analysis ──────────────────────────────────────────────────────────

def run_analysis(df: pd.DataFrame, cluster_report: dict) -> dict:
    """Run all analyses and return a structured dict for report generation.

    This is the single entry point called by the notebook/pipeline.
    """
    # Identify dominant clusters (those > 5% of total)
    total = len(df)
    dominant_clusters = []
    for cid, info in sorted(cluster_report.items(), key=lambda x: x[1]["size"], reverse=True):
        pct = round(info["size"] / total * 100, 1)
        if pct >= 5.0:
            dominant_clusters.append({
                "cluster_id": cid,
                "size": info["size"],
                "pct": pct,
                "top_domains": info["top_domains"],
                "top_titles": info["top_titles"],
                "intra_similarity": info["intra_similarity"],
                "coherence_warning": info["coherence_warning"],
            })

    loops = detect_loops(df)
    triples = extract_relation_triples(df)
    daily = daily_volume(df)
    passive_daily = passive_ratio_by_day(df)

    return {
        "observation_window": {
            "date_start": str(df["timestamp"].min()),
            "date_end": str(df["timestamp"].max()),
            "days_span": (df["timestamp"].max() - df["timestamp"].min()).days,
            "total_items": total,
            "platforms": platform_breakdown(df),
        },
        "dominant_clusters": dominant_clusters,
        "loops": loops,
        "agency_balance": agency_balance(df),
        "source_mode_breakdown": source_mode_breakdown(df),
        "affect_distribution": affect_distribution(df),
        "domain_distribution": domain_distribution(df),
        "depth_distribution": depth_distribution(df),
        "daily_volume": daily.to_dict(orient="records") if len(daily) > 0 else [],
        "passive_ratio_by_day": [{"date": str(r["date"]), "passive_pct": r["passive_pct"]}
                                 for _, r in passive_daily.iterrows()],
        "hourly_heatmap": hourly_heatmap(df).to_dict(orient="records"),
        "relation_triples": triples,
        "cluster_report_raw": {str(k): v for k, v in cluster_report.items()},
    }
