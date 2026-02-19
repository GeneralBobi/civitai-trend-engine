import json
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware

import collector
import analyzer

app = FastAPI(title="Civitai Trend Miner")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

FRONTEND_DIR = Path(__file__).parent.parent / "frontend"
DATA_DIR     = Path(__file__).parent.parent / "data" / "collections"

# Serve static frontend
app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


@app.get("/")
def index():
    return FileResponse(str(FRONTEND_DIR / "index.html"))



@app.post("/api/collect")
def run_collect():
    """Trigger a fresh data collection run."""
    try:
        filepath = collector.collect_and_save()
        return {"status": "ok", "saved_to": filepath}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/files")
def list_files():
    """Return a list of all saved collection files."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    files = sorted(DATA_DIR.glob("most_reactions_*.json"), reverse=True)
    return [
        {
            "filename": f.name,
            "size_kb": round(f.stat().st_size / 1024, 1),
        }
        for f in files
    ]


@app.get("/api/files/{filename}")
def get_file(filename: str):
    """Return the contents of a specific collection file."""
    path = DATA_DIR / filename
    if not path.exists() or not path.is_file():
        raise HTTPException(status_code=404, detail="File not found")
    with open(path, encoding="utf-8") as f:
        return JSONResponse(content=json.load(f))


@app.get("/api/latest")
def get_latest():
    """Return the most recent collection file contents."""
    files = sorted(DATA_DIR.glob("most_reactions_*.json"), reverse=True)
    if not files:
        raise HTTPException(status_code=404, detail="No collection data yet. Run collector first.")
    with open(files[0], encoding="utf-8") as f:
        return JSONResponse(content=json.load(f))

@app.post("/api/analyze")
def run_analyze():
    """Run LLM analysis on collected data and return recommendations."""
    try:
        result = analyzer.run_analysis()
        return result
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
