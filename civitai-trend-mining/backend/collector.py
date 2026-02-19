import json
import requests
from datetime import datetime, timezone
from pathlib import Path
from config import CIVITAI_API_KEY, DATA_DIR


CIVITAI_IMAGES_URL = "https://civitai.com/api/v1/images"
CIVITAI_MODEL_URL  = "https://civitai.com/api/v1/model-versions/{version_id}"

TARGET      = 50   # this one shows how many valid entries we want
FEATURED_N  = 10   # this one shows top N by API rank get marked featured
BATCH_SIZE  = 100  # this one shows how many to request per API call :)


def _headers():
    return {"Authorization": f"Bearer {CIVITAI_API_KEY}"}


def _get_model_version_info(version_id: int) -> dict:
    try:
        r = requests.get(
            CIVITAI_MODEL_URL.format(version_id=version_id),
            headers=_headers(), timeout=15
        )
        r.raise_for_status()
        v = r.json()
        return {"model_name": v.get("model", {}).get("name", "Unknown"), "version_id": version_id}
    except Exception:
        return {"model_name": "Unknown", "version_id": version_id}


def _parse_entry(item: dict) -> dict | None:
    meta = item.get("meta") or {}

    prompt = meta.get("prompt", "").strip()
    if not prompt or len(prompt) < 10:
        return None

    resources       = meta.get("resources", []) or []
    base_model_name = meta.get("Model", "") or meta.get("model", "")
    model_info      = {}
    loras           = []

    for res in resources:
        rtype = res.get("type", "").lower()
        if rtype in ("model", "checkpoint"):
            model_info = {
                "name":       res.get("name", base_model_name or "Unknown"),
                "version_id": res.get("modelVersionId"),
            }
        elif rtype == "lora":
            name = res.get("name", "").strip()
            if name:
                loras.append({
                    "name":       name,
                    "weight":     res.get("weight", 1.0),
                    "version_id": res.get("modelVersionId"),
                })

    if not model_info:
        vid = item.get("modelVersionId")
        if vid:
            fetched    = _get_model_version_info(vid)
            model_info = {"name": fetched["model_name"], "version_id": vid}
        else:
            model_info = {"name": base_model_name or "Unknown", "version_id": None}

    return {
        "image_id":        item.get("id"),
        "url":             item.get("url"),
        "prompt":          prompt,
        "negative_prompt": meta.get("negativePrompt", "").strip(),
        "model":           model_info,
        "loras":           loras,
        "generation": {
            "sampler":   meta.get("sampler", ""),
            "steps":     meta.get("steps"),
            "cfg_scale": meta.get("cfgScale"),
            "seed":      meta.get("seed"),
        },
    }


def fetch_until_target() -> tuple[list[dict], int]:
    """
    Fetch batches from Civitai until we have TARGET valid entries.
    Returns (entries, total_skipped).
    API returns images already sorted by Most Reactions descending,
    so earlier entries = higher reaction rank.
    """
    parsed     = []
    skipped    = 0
    cursor     = None
    api_rank   = 0  

    while len(parsed) < TARGET:
        params = {
            "limit": BATCH_SIZE,
            "sort":  "Most Reactions",
            "period": "Day",
            "nsfw":  "None",
        }
        if cursor:
            params["cursor"] = cursor

        print(f"[collector] Fetching batch (have {len(parsed)}/{TARGET} so far)...")
        r = requests.get(CIVITAI_IMAGES_URL, params=params, headers=_headers(), timeout=30)
        r.raise_for_status()
        data  = r.json()
        items = data.get("items", [])

        if not items:
            print("[collector] No more items from API.")
            break

        for item in items:
            if len(parsed) >= TARGET:
                break
            api_rank += 1
            entry = _parse_entry(item)
            if entry:
                entry["api_rank"] = api_rank
                entry["featured"] = api_rank <= FEATURED_N
                parsed.append(entry)
            else:
                skipped += 1

    
        cursor = data.get("metadata", {}).get("nextCursor")
        if not cursor:
            break

    return parsed, skipped


def collect_and_save() -> str:
    print("[collector] Starting collection — target: 50 entries with prompts.")
    entries, skipped = fetch_until_target()

    featured_count = sum(1 for e in entries if e.get("featured"))
    print(f"[collector] Done. {len(entries)} collected, {skipped} skipped, {featured_count} featured.")

    out_dir = Path(__file__).parent / DATA_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d_%H-%M-%S")
    filename  = f"most_reactions_{timestamp}.json"
    filepath  = out_dir / filename

    payload = {
        "collected_at":   datetime.now(timezone.utc).isoformat(),
        "filter":         "Most Reactions",
        "period":         "Day",
        "count":          len(entries),
        "skipped":        skipped,
        "featured_count": featured_count,
        "entries":        entries,
    }

    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    print(f"[collector] Saved → {filepath}")
    return str(filepath)


if __name__ == "__main__":
    collect_and_save()