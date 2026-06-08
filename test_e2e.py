"""End-to-end smoke test — runs the full pipeline with fallback embeddings.

Does NOT require an API key. Validates that all modules import correctly,
the CSV loads, embeddings generate, clustering works, analysis runs, and
a markdown report is produced.
"""

import os
import sys
from pathlib import Path

# Ensure no real API key leaks into the test
os.environ.setdefault("LLM_API_KEY", "sk-placeholder")
os.environ.setdefault("EMBED_API_KEY", "sk-placeholder")

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from feed_health.ingest import load_csv, summarise
from feed_health.embed import generate_embeddings, cluster_items, label_cluster_agreement
from feed_health.analyse import run_analysis
from feed_health.report import generate_report, save_report


def main():
    csv_path = Path(__file__).parent / "data" / "sample_feed.csv"
    print(f"Loading: {csv_path}")

    # Step 1: Ingest
    df = load_csv(csv_path)
    assert len(df) > 0, "DataFrame is empty"
    print(f"  ✓ Ingested {len(df)} items")

    summary = summarise(df)
    print(f"  ✓ Summary: {summary['days_span']} days, platforms: {list(summary['platforms'].keys())}")

    # Step 2: Skip LLM classification — use default labels
    df["domains"] = [[] for _ in range(len(df))]
    df["affect_tone"] = "neutral"
    df["agency_mode"] = "passive_scroll"
    df["depth"] = "shallow_dopamine"
    df["loop_type"] = "none"
    df["classification_rationale"] = ""
    print("  ✓ LLM classification skipped (no API key)")

    # Step 3: Embeddings + clustering
    embeddings = generate_embeddings(df, verbose=False)
    assert embeddings.shape[0] == len(df), "Embedding count mismatch"
    print(f"  ✓ Embeddings: {embeddings.shape}")

    labels, kmeans = cluster_items(embeddings)
    n_clusters = len(set(labels))
    print(f"  ✓ Clusters: {n_clusters}")

    cluster_report = label_cluster_agreement(df, labels, embeddings)
    print(f"  ✓ Cluster report: {len(cluster_report)} clusters analysed")

    # Step 4: Analysis
    analysis = run_analysis(df, cluster_report)
    print(f"  ✓ Analysis: {len(analysis['dominant_clusters'])} dominant clusters, "
          f"{len(analysis['loops'])} loops, "
          f"{len(analysis['relation_triples'])} triples")
    print(f"    Agency: {analysis['agency_balance']['active_pct']}% active / "
          f"{analysis['agency_balance']['passive_pct']}% passive")

    # Step 5: Report
    report_md = generate_report(analysis, use_llm_narrative=False)
    output_path = save_report(report_md, Path(__file__).parent / "examples" / "sample_report.md")
    print(f"  ✓ Report generated: {output_path} ({len(report_md)} chars)")

    # Step 6: Quick content checks
    assert "Feed Health Audit Report" in report_md, "Missing report header"
    assert "Dominant Clusters" in report_md, "Missing clusters section"
    assert "Agency Balance" in report_md, "Missing agency section"
    assert "Affect Distribution" in report_md, "Missing affect section"
    assert "Reflection Questions" in report_md, "Missing reflection questions"
    print("  ✓ Report content validated")

    print("\n✅ All checks passed — pipeline is healthy.")
    return True


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\n❌ FAILED: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
