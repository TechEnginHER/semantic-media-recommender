# Moodboard Media

Moodboard Media is a small local web app for the Semantic Media Recommender. Enter a feeling or short sentence and it recommends one book, movie, song, and poem using the existing Chroma vector store.

The API prefers the existing Chroma collection. If Chroma cannot open locally, it falls back to an in-memory semantic search over `data/media.json` so the demo still runs.

## Run the Backend

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

If the Chroma collection is missing, run:

```powershell
python embed.py
```

## Run the Frontend

Use Node 20.19 or newer for the current Astro dependency tree.

```powershell
cd frontend
npm install
npm run dev
```

Open `http://127.0.0.1:4321`.
# semantic-media-recommender
