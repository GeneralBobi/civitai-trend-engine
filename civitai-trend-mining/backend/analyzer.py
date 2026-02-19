import json
import os
import requests
from pathlib import Path
from collections import Counter
from config import OLLAMA_BASE_URL, OLLAMA_MODEL, DATA_DIR


def _load_latest_files(n: int = 3) -> list[dict]:
    """Load the N most recent collection JSON files."""
    data_dir = Path(__file__).parent / DATA_DIR
    files = sorted(data_dir.glob("most_reactions_*.json"), reverse=True)[:n]
    entries = []
    for f in files:
        with open(f, encoding="utf-8") as fh:
            data = json.load(fh)
            entries.extend(data.get("entries", []))
    return entries


def _build_trend_summary(entries: list[dict]) -> dict:
    """Aggregate model, LoRA, and keyword frequencies."""
    model_counter = Counter()
    lora_counter = Counter()
    prompt_words = Counter()

    for e in entries:
        model_name = e.get("model", {}).get("name", "")
        if model_name and model_name != "Unknown":
            model_counter[model_name] += 1

        for lora in e.get("loras", []):
            lname = lora.get("name", "")
            if lname:
                lora_counter[lname] += 1

        prompt = e.get("prompt", "")
        words = [w.strip("(),.:!?").lower() for w in prompt.split() if len(w) > 4]
        prompt_words.update(words)

    return {
        "top_models": model_counter.most_common(10),
        "top_loras": lora_counter.most_common(10),
        "top_keywords": prompt_words.most_common(30),
        "sample_prompts": [e["prompt"] for e in entries[:5]],
    }


def _build_llm_prompt(summary: dict) -> str:
    top_models = ", ".join(f"{m} ({c}x)" for m, c in summary["top_models"]) or "N/A"
    top_loras  = ", ".join(f"{l} ({c}x)" for l, c in summary["top_loras"])  or "N/A"
    top_kw     = ", ".join(w for w, _ in summary["top_keywords"])            or "N/A"

    samples = "\n".join(f"- {p[:200]}" for p in summary["sample_prompts"])

    featured_count = summary.get("featured_count", 0)

    return f"""You are an expert AI image generation prompt engineer.

Below is a trend summary from Civitai. The {featured_count} featured entries are the highest-ranked images by reaction count and are weighted double in the frequency data below.

=== TREND DATA ===
Most used models: {top_models}
Most used LoRAs:  {top_loras}
Most common prompt keywords: {top_kw}

Sample prompts from top-ranked (featured) images:
{samples}

=== YOUR TASK ===
Based on these trends, generate ONE high-quality image generation prompt that would likely perform well.

Respond ONLY in this exact JSON format (no extra text, no markdown):
{{
  "recommended_prompt": "...",
  "negative_prompt": "...",
  "recommended_model": "...",
  "recommended_loras": [
    {{"name": "...", "weight": 0.8}},
    {{"name": "...", "weight": 0.6}}
  ],
  "reasoning": "..."
}}
"""


def _call_ollama(prompt: str) -> str:
    url = f"{OLLAMA_BASE_URL}/api/generate"
    payload = {
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
    }
    r = requests.post(url, json=payload, timeout=120)
    r.raise_for_status()
    return r.json().get("response", "")


def _extract_json(raw: str) -> dict:
    """Try to extract valid JSON from LLM response."""
    raw = raw.strip()
    # Find first { ... }
    start = raw.find("{")
    end = raw.rfind("}") + 1
    if start == -1 or end == 0:
        raise ValueError("No JSON object found in LLM response.")
    return json.loads(raw[start:end])


def run_analysis() -> dict:
    """Full pipeline: load data → summarize → LLM → return result dict."""
    print("[analyzer] Loading recent collection files...")
    entries = _load_latest_files(n=3)
    if not entries:
        raise FileNotFoundError("No collection data found. Run the collector first.")

    print(f"[analyzer] Analyzing {len(entries)} entries...")
    summary = _build_trend_summary(entries)

    print(f"[analyzer] Calling Ollama ({OLLAMA_MODEL})...")
    llm_prompt = _build_llm_prompt(summary)
    raw_response = _call_ollama(llm_prompt)

    print("[analyzer] Parsing LLM response...")
    result = _extract_json(raw_response)

    # Attach metadata
    result["_meta"] = {
        "entries_analyzed": len(entries),
        "top_models": summary["top_models"],
        "top_loras": summary["top_loras"],
    }

    return result


if __name__ == "__main__":
    result = run_analysis()
    print(json.dumps(result, indent=2))