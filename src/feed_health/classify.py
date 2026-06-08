"""LLM-powered feed item classification.

Supports OpenAI-compatible APIs. Reads the classify prompt from prompts/classify_item.md.
"""

import json
import os
import re
import time
from pathlib import Path
from typing import Optional

import pandas as pd
from openai import OpenAI

# ── Prompt loading ─────────────────────────────────────────────────────────

_PROMPT_PATH = Path(__file__).parent.parent.parent / "prompts" / "classify_item.md"


def _load_system_prompt() -> str:
    if _PROMPT_PATH.exists():
        return _PROMPT_PATH.read_text(encoding="utf-8")
    # Fallback (should not happen if repo is intact)
    return "Classify the feed item. Return JSON only."


# ── Client ─────────────────────────────────────────────────────────────────

def _get_client() -> OpenAI:
    return OpenAI(
        api_key=os.getenv("LLM_API_KEY", "sk-placeholder"),
        base_url=os.getenv("LLM_BASE_URL", "https://api.openai.com/v1"),
    )


# ── JSON extraction ────────────────────────────────────────────────────────

def _extract_json(text: str) -> Optional[dict]:
    """Robust JSON extraction from LLM output that may contain markdown fences."""
    # Try direct parse
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    # Try ```json ... ``` fence
    m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if m:
        try:
            return json.loads(m.group(1))
        except json.JSONDecodeError:
            pass
    # Try first { ... } block
    m = re.search(r"\{.*\}", text, re.DOTALL)
    if m:
        try:
            return json.loads(m.group(0))
        except json.JSONDecodeError:
            pass
    return None


# ── Main API ───────────────────────────────────────────────────────────────

def classify_items(
    df: pd.DataFrame,
    model: Optional[str] = None,
    delay_sec: float = 0.3,
    verbose: bool = True,
) -> pd.DataFrame:
    """Classify every item in the DataFrame using the LLM.

    Adds columns: domains, affect_tone, agency_mode, depth, loop_type, classification_rationale.
    Returns a new DataFrame (does not mutate original).
    """
    client = _get_client()
    model_name = model or os.getenv("LLM_MODEL", "gpt-4o-mini")
    system_prompt = _load_system_prompt()

    results = []
    total = len(df)

    for i, (_, row) in enumerate(df.iterrows()):
        user_message = f"Item title: {row['title']}\nPlatform: {row['platform']}\nAction: {row['user_action']}\nSource mode: {row['source_mode']}"

        try:
            resp = client.chat.completions.create(
                model=model_name,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message},
                ],
                temperature=0.2,
                max_tokens=300,
            )
            raw = resp.choices[0].message.content or ""
            parsed = _extract_json(raw)
        except Exception as e:
            if verbose:
                print(f"  [classify] API error on row {i}: {e}")
            raw = ""
            parsed = None

        if parsed is None:
            if verbose:
                print(f"  [classify] JSON parse failed for row {i}, raw: {raw[:120]}")
            parsed = {
                "domains": ["other"],
                "affect_tone": "neutral",
                "agency_mode": "passive_scroll",
                "depth": "shallow_dopamine",
                "loop_type": "none",
                "rationale": "classification failed — using defaults",
            }

        results.append(parsed)

        if verbose and (i + 1) % 10 == 0:
            print(f"  [classify] {i + 1}/{total} items classified...")

        time.sleep(delay_sec)

    # Attach results to a copy of the DataFrame
    out = df.copy()
    out["domains"] = [r.get("domains", []) for r in results]
    out["affect_tone"] = [r.get("affect_tone", "neutral") for r in results]
    out["agency_mode"] = [r.get("agency_mode", "passive_scroll") for r in results]
    out["depth"] = [r.get("depth", "shallow_dopamine") for r in results]
    out["loop_type"] = [r.get("loop_type", "none") for r in results]
    out["classification_rationale"] = [r.get("rationale", "") for r in results]

    if verbose:
        print(f"  [classify] Done — {total} items classified.")
    return out
