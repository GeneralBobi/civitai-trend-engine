# Civitai Trend Miner
**by [Loonalone](https://civitai.com/user/Loonalone)**

A local tool that collects trending image generation data from Civitai's API, saves it as structured JSON files, and uses a local LLM (via Ollama) to analyze the trends and suggest new prompts, models, and LoRAs.

Built as a first project by a first-year IT student. Fully local. No cloud. No subscription.

---

## What it does

**Data Collection**
- Hits the Civitai API and fetches the top 50 most-reacted images (Safe/PG only)
- Extracts prompt, negative prompt, model, LoRAs (with weights), sampler, steps, CFG scale, and seed
- Marks the top 10 ranked entries as `featured`
- Saves everything as a timestamped `.json` file to `data/collections/`
- Skips entries with no prompt metadata

**LLM Analysis**
- Reads the last 3 collected JSON files
- Builds a weighted trend summary (featured entries count double)
- Asks your local Ollama model to generate a new prompt based on what's trending
- Returns a recommended prompt, negative prompt, model, LoRA suggestions, and reasoning

**Web UI**
- Dashboard with entry count, unique models, unique LoRAs, and featured count
- Browse any collected file and inspect every entry
- Run collection and analysis from the browser
- One-click copy for prompts

---

## Requirements

- Python 3.10+
- [Ollama](https://ollama.com) running locally
- A Civitai account and API key

---

## Setup

**1. Clone the repo**
```bash
git clone https://github.com/YOUR_USERNAME/civitai-trend-mining.git
cd civitai-trend-mining
```

**2. Add your API key**

Open `backend/config.py` and fill in your details:
```python
CIVITAI_API_KEY = "YOUR_CIVITAI_API_KEY_HERE"
OLLAMA_MODEL    = "qwen2.5:7b"  # or whatever model you have pulled
```

Get your Civitai API key from: https://civitai.com/user/account → API Keys

**3. Install dependencies**
```bash
pip install -r requirements.txt
```

**4. Make sure Ollama is running**
```bash
ollama serve
```

**5. Run**

On Windows, double-click `run.bat`.

Or manually:
```bash
cd backend
python -m uvicorn main:app --host 127.0.0.1 --port 8001 --reload
```

Then open http://localhost:8001 in your browser.

---

## Project Structure

```
civitai-trend-mining/
├── backend/
│   ├── main.py        # FastAPI app
│   ├── collector.py   # Civitai API data collection
│   ├── analyzer.py    # Ollama LLM analysis
│   └── config.py      # API keys and settings (not committed)
├── frontend/
│   └── index.html     # Local web UI
├── data/
│   └── collections/   # Timestamped JSON files saved here
├── run.bat            # Windows launcher
└── requirements.txt
```

---

## Configuration

All settings are in `backend/config.py`:

| Setting | Default | Description |
|---|---|---|
| `CIVITAI_API_KEY` | — | Your Civitai API key |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |
| `OLLAMA_MODEL` | `mistral` | Model name to use for analysis |
| `DATA_DIR` | `../data/collections` | Where JSON files are saved |

---

## Notes

- Civitai's API does not return reaction counts in the response body — images are sorted by reactions server-side but the numbers aren't exposed. The top 10 by API rank are marked `featured` as a proxy.
- Your API key is never committed. `config.py` is in `.gitignore`.
- Rate limits reset at 12:00 AM UTC per Civitai support.
- This project was built with permission from Civitai (confirmed via support email).

---

## License

MIT — do whatever you want with it, just don't blame me if it breaks.
