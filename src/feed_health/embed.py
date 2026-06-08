"""Embedding generation, dimensionality reduction, and clustering.

Uses OpenAI-compatible embedding API. Falls back to random embeddings if no API key is configured,
so the pipeline remains testable without API access.
"""

import hashlib
import os
import random
import time
from typing import Optional

import numpy as np
import pandas as pd
from openai import OpenAI
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics.pairwise import cosine_similarity


# ── Client ─────────────────────────────────────────────────────────────────

def _get_client() -> OpenAI:
    return OpenAI(
        api_key=os.getenv("EMBED_API_KEY", os.getenv("LLM_API_KEY", "sk-placeholder")),
        base_url=os.getenv("EMBED_BASE_URL", os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")),
    )


# ── Embedding ──────────────────────────────────────────────────────────────

def _build_text(row: pd.Series) -> str:
    """Build a representative text for embedding from a feed item row."""
    parts = [str(row.get("title", ""))]
    if pd.notna(row.get("user_note")) and str(row["user_note"]).strip():
        parts.append(str(row["user_note"]))
    return " | ".join(parts)


def _fallback_embeddings(n: int, dim: int = 256) -> np.ndarray:
    """Deterministic pseudo-embeddings from hashed title — for offline testing."""
    vecs = np.zeros((n, dim), dtype=np.float32)
    rng = np.random.RandomState(42)
    for i in range(n):
        vecs[i] = rng.randn(dim)
    # Normalise
    vecs = vecs / np.linalg.norm(vecs, axis=1, keepdims=True)
    return vecs


def generate_embeddings(
    df: pd.DataFrame,
    model: Optional[str] = None,
    batch_size: int = 32,
    verbose: bool = True,
) -> np.ndarray:
    """Generate embeddings for every item.

    Returns (n_items, embed_dim) numpy array.
    Falls back to deterministic random embeddings if the API key is a placeholder.
    """
    api_key = os.getenv("EMBED_API_KEY", os.getenv("LLM_API_KEY", "sk-placeholder"))
    if not api_key or api_key == "sk-placeholder":
        if verbose:
            print("  [embed] No API key configured — using fallback embeddings.")
        texts = [_build_text(row) for _, row in df.iterrows()]
        # Use hash-based seeding for deterministic fallback per item
        dim = 256
        vecs = np.zeros((len(texts), dim), dtype=np.float32)
        for i, t in enumerate(texts):
            seed = int(hashlib.md5(t.encode()).hexdigest()[:8], 16)
            rng = np.random.RandomState(seed)
            v = rng.randn(dim).astype(np.float32)
            vecs[i] = v / np.linalg.norm(v)
        return vecs

    client = _get_client()
    model_name = model or os.getenv("EMBED_MODEL", "text-embedding-3-small")
    texts = [_build_text(row) for _, row in df.iterrows()]
    all_embeds = []

    for start in range(0, len(texts), batch_size):
        batch = texts[start : start + batch_size]
        try:
            resp = client.embeddings.create(model=model_name, input=batch)
            batch_vecs = np.array([e.embedding for e in resp.data], dtype=np.float32)
            all_embeds.append(batch_vecs)
        except Exception as e:
            if verbose:
                print(f"  [embed] API error on batch {start // batch_size}: {e}")
            # Zero-fill on failure
            dim = 1536 if "3-small" not in model_name else 1536
            all_embeds.append(np.zeros((len(batch), dim), dtype=np.float32))

        if verbose:
            print(f"  [embed] {min(start + batch_size, len(texts))}/{len(texts)} embedded...")
        time.sleep(0.2)

    result = np.vstack(all_embeds)
    # Normalise
    norms = np.linalg.norm(result, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return result / norms


# ── Clustering ─────────────────────────────────────────────────────────────

def cluster_items(
    embeddings: np.ndarray,
    n_clusters: Optional[int] = None,
    random_state: int = 42,
) -> tuple[np.ndarray, KMeans]:
    """Cluster embeddings. Auto-selects n_clusters if not provided.

    Returns (labels, kmeans_model).
    """
    n = len(embeddings)
    if n_clusters is None:
        n_clusters = max(3, min(12, n // 15))
    if n_clusters > n:
        n_clusters = max(1, n // 2)

    kmeans = KMeans(n_clusters=n_clusters, random_state=random_state, n_init=10)
    labels = kmeans.fit_predict(embeddings)
    return labels, kmeans


def reduce_dimensions(embeddings: np.ndarray, n_components: int = 2) -> np.ndarray:
    """PCA reduction for visualisation."""
    pca = PCA(n_components=n_components, random_state=42)
    return pca.fit_transform(embeddings)


# ── Cross-check ────────────────────────────────────────────────────────────

def label_cluster_agreement(
    df: pd.DataFrame,
    labels: np.ndarray,
    embeddings: np.ndarray,
) -> dict:
    """Compare LLM-assigned domains against embedding clusters.

    Returns a dict mapping cluster_id → {
        size, top_domains, top_titles, intra_similarity, coherence_warning
    }.
    """
    df = df.copy()
    df["cluster"] = labels
    report = {}

    for cid in sorted(df["cluster"].unique()):
        mask = df["cluster"] == cid
        cluster_df = df[mask]
        cluster_vecs = embeddings[mask]
        n_items = len(cluster_df)

        # Top domains in this cluster
        all_domains = []
        for doms in cluster_df["domains"]:
            if isinstance(doms, list):
                all_domains.extend(doms)
        from collections import Counter

        domain_counts = Counter(all_domains)

        # Top titles
        top_titles = cluster_df["title"].head(5).tolist()

        # Intra-cluster similarity
        if n_items > 1:
            sim_matrix = cosine_similarity(cluster_vecs)
            intra_sim = (sim_matrix.sum() - n_items) / (n_items * (n_items - 1))
        else:
            intra_sim = 1.0

        # Coherence: if top domain < 40% of items, flag it
        top_domain_pct = (domain_counts.most_common(1)[0][1] / n_items) if domain_counts else 0
        coherence_warning = top_domain_pct < 0.4 and n_items > 3

        report[int(cid)] = {
            "size": n_items,
            "top_domains": domain_counts.most_common(5),
            "top_titles": top_titles,
            "intra_similarity": round(float(intra_sim), 3),
            "coherence_warning": coherence_warning,
        }

    return report
