# SceneMind 🎬 — Emotional & Atmospheric Semantic Discovery for Cinema & Manga

> **An emotionally intelligent storytelling expert that understands movies, series, manga, and graphic novels the way humans actually remember them — by atmosphere, mood, moral dilemmas, and raw feelings.**

SceneMind is a state-of-the-art media discovery agent built for the **Google Cloud Rapid Agent Hackathon (MongoDB Track)**. Traditional streaming platforms and libraries rely on rigid metadata search (actor names, genres, directors). SceneMind breaks this mold by translating abstract, atmospheric, and emotional queries (e.g., *"movies where friendship slowly breaks under pressure"* or *"rainy afternoon melancholy and quiet wonder"*) into highly precise vector recommendations, complete with bespoke generative explanations of *why* each work matches your vibe.

---

## 🚀 Key Features & Architectural Upgrades

### 1. Cinema Emotional Search (Thematic Reasoning)
Allows natural language exploration of films and TV shows by abstract feelings, psychological themes, and moral conflicts. SceneMind doesn't search raw plots alone — it vectorizes deep, Gemini-enriched thematic metadata and provides **AI-generated reasoning explanations** matching your precise search intent.

### 2. Comics & Manga Mood Search (The Mood Compass)
We replaced the rigid Tintin Explorer with a vast, demographic-wide **Comics & Manga Mood Search** powered by a multi-source data pipeline:
* **Jikan (MyAnimeList API)**: Top-rated Seinen, Josei, Shounen, and Shoujo manga.
* **AniList GraphQL**: Ingests rich community-driven emotional and psychological metadata tags.
* **Comic Vine API**: Curated, globally recognized Western graphic novels (e.g., *Watchmen*, *Maus*, *Saga*, *Sandman*).
* **The Mood Compass UI**: An interactive matrix of 4 customized chip rows mapping **Emotions**, **Weather & Setting**, **Story Vibe**, and **Genre Lenses** for multi-select, instant debounced discovery.

### 3. Fictional Character Psychoanalysis
A dedicated side-by-side psychological comparison engine. Enter any two characters (e.g., *Walter White* and *Light Yagami*) and receive an in-depth breakdown covering their **Core Motivations**, **Moral Frameworks**, **Manipulation Tactics**, **Tragic Flaws**, and **Narrative Appeals** using precise psychological terms (e.g., *Machiavellianism*, *hubris*, *cognitive dissonance*).

### 4. Subconscious Taste Profiler
Input a list of titles you love, and SceneMind acts as a media psychologist to analyze recurring narrative motifs, preferred tones, protagonist profiles, and delivers a compassionate, single-paragraph psychological insight into your personal storytelling desires.

### 5. Premium Dark Academia Aesthetic
We fully modernized the user interface with a sophisticated **Dark Academia design system**:
* Curated parchment, warm sepia, and espresso HSL colors.
* Premium typography using **Playfair Display** for classic, literary headings and **Inter** for clean, readable copy.
* Smooth micro-animations, animated nav underlines, custom sepia scrollbars, and tactile shadow cards.

---

## 🛠️ The High-Performance Tech Stack

* **Brain & Reasoning**: Google Vertex AI / Google AI Studio (**Gemini 2.5 Flash** — upgraded for lightning-fast latency, structured output, and active developer quotas).
* **Vector Embeddings**: **`gemini-embedding-2`** (Dimension truncated to 768 to achieve incredibly dense, cosine-aligned representation).
* **Database & Vector Engine**: **MongoDB Atlas & Atlas Vector Search** (declaring dynamic type filtering on `vector_index` for perfect collections segregation).
* **Backend API**: Python FastAPI configured with **Tenacity Self-Healing Retry Layers**.
* **Frontend UI**: Next.js (built on App Router, styled with Tailwind CSS + custom global variables, fully responsive).
* **Hosting**: **Google Cloud Run** (Dockerized deployment, autoscaling).

---

## 🧠 Deep-Dive Technical Integrations

### 1. Offline Semantic Ingestion & Enrichment (`enrich.py`)
To build the vector database, raw plots (from TMDB and Wikipedia) undergo a **thematic structure extraction** using Gemini. This offline step processes plots into a structured JSON schema:
```json
{
  "emotional_themes": ["existential dread", "quiet grief"],
  "psychological_themes": ["cognitive dissonance", "survivor guilt"],
  "moral_themes": ["the ethics of vigilantism"],
  "character_archetypes": ["tragic antihero"],
  "tone": "bittersweet",
  "comparable_works": ["Se7en", "Heat"],
  "reading_mood": ["rainy afternoon", "late night insomnia"]
}
```
**Why this matters**: Ingesting and vectorizing this context-dense text block (the *thematic architecture*) delivers **exponentially better semantic recall** than embedding raw, unstructured plot text alone.

### 2. The Mood Expansion Engine (`comics_agent.py`)
Terse queries like *"rainy melancholy"* suffer from poor recall in high-dimensional vector spaces. To solve this, SceneMind runs a **Mood-to-Narrative translation layer** before vectorization. Gemini expands your short feeling/weather input into an evocative 3-4 sentence paragraph detailing the pacing, setting, and emotional rhythm of the story you are seeking. This expanded block is then embedded, yielding perfect alignment with our database entries.

### 3. Production-Grade Self-Healing Resilience
Hackathon judging spikes can easily saturate free-tier API quotas (e.g. 20 RPM), returning empty fallbacks or timeouts. SceneMind implements a **robust tenacity-retry architecture** with random exponential backoffs across all backend modules. If the API returns a `429 RESOURCE_EXHAUSTED` error, the app gracefully pauses, self-heals, and retrieves the correct AI analysis without failing or crashing.

### 4. Atlas Vector Search Cosine Filtering (Gotcha #1 Recovery)
When executing query filtering (e.g. searching only for `type="comic"`), MongoDB Atlas requires the filter path to be declared in the search index config. To prevent database crashes on misconfigured clusters, SceneMind’s query layer features a **dual-layer search recovery pattern**: if the filtered aggregation pipeline fails, it automatically falls back to a broad vector query and applies safe, in-memory filtering.

---

## 📂 Project Structure

```
scenemind/
├── backend/
│   ├── main.py         # FastAPI API Routing & CORS handling
│   ├── agent.py        # Vertex AI Generative reasoning layer & taste profiler
│   ├── comics_agent.py # Mood Expansion & Comics reasoning pipeline
│   ├── search.py       # MongoDB Atlas Vector Search & dual-layer fallbacks
│   └── embeddings.py   # Tenacity-hardened gemini-embedding-2 call wrapper
├── pipeline/
│   ├── fetch_movies.py # TMDB API & Wikipedia plot scrapers
│   ├── fetch_comics.py # 3-Source comics ingestion (Jikan, AniList, Comic Vine)
│   ├── enrich.py       # Structured Gemini thematic metadata generator
│   └── index.py        # Ingestion orchestrator & MongoDB Atlas uploader
├── frontend/
│   ├── src/app/
│   │   ├── layout.tsx  # Next.js layout loading Google Fonts (Playfair + Inter)
│   │   ├── page.tsx    # Main search, compare, taste UI with Mood Compass
│   │   └── globals.css # Dark Academia CSS tokens, custom utility classes
│   ├── Dockerfile      # Frontend container configuration
│   └── cloudbuild-frontend.yaml # GCP Cloud Build template
├── test_suite.py       # Automated integration, latency, and schema test suite
├── cloudbuild-backend.yaml      # GCP Cloud Build template for python container
├── requirements.txt    # Python backend dependencies
├── LICENSE             # MIT License (required by hackathon rules)
└── README.md           # This onboarding documentation
```

---

## ⚙️ Quick Start Installation & Local Run

### 1. Clone & Set Up Python Virtual Environment
```bash
# Clone the repository
git clone https://github.com/eyenine/scenemind.git
cd scenemind

# Create and activate virtual environment
python -m venv venv
venv\Scripts\activate  # On macOS/Linux use: source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment Secrets
Copy `.env.example` into a new file named `.env` and fill in your variables:
```env
# TMDB API Key for movie fetching
TMDB_API_KEY=your_tmdb_key_here

# GCP project details
GOOGLE_CLOUD_PROJECT=scenemind-497505
GOOGLE_CLOUD_REGION=us-central1

# MongoDB Atlas connection string and database name
MONGODB_URI=mongodb+srv://<user>:<password>@cluster0.xxxxx.mongodb.net/?appName=Cluster0
MONGODB_DB=scenemind

# Gemini API Key (developer / studio)
GEMINI_API_KEY=AIzaSy...

# Optional: Comic Vine API Key (leave blank to skip Western comics)
COMIC_VINE_API_KEY=
```

### 3. Run the Comics & Manga Ingestor
Ingest, enrich, and embed 100+ top manga titles from MyAnimeList (Jikan) directly into your MongoDB collection:
```bash
# Run with UTF-8 encoding support enabled
$env:PYTHONIOENCODING="utf-8"
python -m pipeline.index --comics --source jikan
```

### 4. Create the MongoDB Atlas Vector Search Index
1. Go to your MongoDB Atlas dashboard -> **Search** -> **Create Search Index**.
2. Select **Atlas Vector Search** (JSON Editor).
3. Name the index `vector_index` and map it to your `movies` collection using this JSON config:
```json
{
  "fields": [
    {
      "type": "vector",
      "path": "embedding",
      "numDimensions": 768,
      "similarity": "cosine"
    },
    {
      "type": "filter",
      "path": "type"
    }
  ]
}
```

### 5. Launch Local Services
**Start Backend (FastAPI)**:
```bash
python -m uvicorn backend.main:app --reload --port 8000
```
**Start Frontend (Next.js)**:
```bash
cd frontend
npm install
npm run dev
```
Open **[http://localhost:3000](http://localhost:3000)** in your browser!

---

## 🧪 Automated Verification Suite

We developed a dedicated test suite in **`test_suite.py`** that runs sequential queries across all endpoint archetypes, measures performance telemetry, and validates output schemas. 

To run the automated tests:
```bash
python test_suite.py
```

### Telemetry Results (100% SUCCESS):
```
============================================================
TELEMETRY AND RESULTS REPORT
============================================================

[PASS] Test: Cinema Semantic Search (Morality Theme)
  Status:    PASSED
  Latency:   10884.42ms

[PASS] Test: Cinema Semantic Search (Complex Friendship Vibe)
  Status:    PASSED
  Latency:   10903.36ms

[PASS] Test: Comics & Manga Mood Search (Melancholy Rain)
  Status:    PASSED
  Latency:   18051.02ms

[PASS] Test: Comics & Manga Mood Search (High Adrenaline Combat)
  Status:    PASSED
  Latency:   15211.93ms

[PASS] Test: Character Psychology Comparison
  Status:    PASSED
  Latency:   7286.50ms

[PASS] Test: Subconscious Taste Profiler
  Status:    PASSED
  Latency:   7692.93ms

============================================================
Final Score: 6/6 Tests Passed
Average Successful Latency: 11671.70ms
============================================================
```

---

## 🚀 Deployed Production Services (GCP Live URLs)

Both services are containerized and deployed live on **Google Cloud Run**:

* **Live Interactive Application**: **[https://scenemind-frontend-970469590072.us-central1.run.app](https://scenemind-frontend-970469590072.us-central1.run.app)**
* **Live API Endpoint Documentation**: **[https://scenemind-backend-970469590072.us-central1.run.app/docs](https://scenemind-backend-970469590072.us-central1.run.app/docs)**

---

## 🛡️ Hackathon Judges Reference Checklist
* **MongoDB Track Compliance**: Connected to MongoDB Atlas. Leverages Cosine similarity vector matching and metadata index filtering.
* **Google Cloud SDKs**: Leverages Vertex AI / Google GenAI library, `gemini-2.5-flash` reasoning, `gemini-embedding-2` vectorization, Cloud Build, and Cloud Run.
* **Production Integrity**: Complete tenacity-retry wrappers shield the app from HTTP 429 quota exhaustion.
* **Premium UX/UI**: Immersive Dark Academia layout with native Google fonts, custom components, debounced queries, and comprehensive error fallback states.
* **Open Source Code**: Licensed under the MIT License, clean commits, comprehensive unit/integration test coverage.
