# SceneMind 🎬 — Emotional Semantic Search for Cinema
> AI agent that understands movies and comic adventures the way humans remember them.

SceneMind is a state-of-the-art media discovery agent built for the **Google Cloud Rapid Agent Hackathon (MongoDB Track)**. It allows users to search for films, TV series, and Tintin comic adventures using emotional, thematic, and psychological descriptions rather than rigid titles or actor tags.

---

## 🚀 Key Features

1. **Emotional Semantic Search**: Type how a story makes you feel (e.g., *"movies where friendship slowly breaks under pressure"*) and retrieve matches along with AI-generated explanations of *why* they match.
2. **Character Psychoanalysis**: Deep side-by-side comparative analysis of complex fictional characters (e.g., *"Compare Johan Liebert and Light Yagami psychologically"*).
3. **Subconscious Taste Profiling**: Analyze a list of watched titles to reveal recurring themes, protagonist preferences, and media psychological insights.
4. **Tintin Explorer**: A nostalgic, dedicated vector-indexed search mode specifically for classic Tintin comic adventures.

---

## 🛠️ The Tech Stack

* **Brain & Reasoning**: Google Vertex AI (`gemini-1.5-pro` & `gemini-1.5-flash`)
* **Vector Embeddings**: Google Vertex AI `text-embedding-005` (768 dimensions)
* **Database & Vector Engine**: MongoDB Atlas & Atlas Vector Search (Cosine Similarity)
* **Agent Integration**: Vertex AI Agent Builder & MongoDB Model Context Protocol (MCP) Server
* **Backend API**: Python FastAPI deployed on Google Cloud Run
* **Frontend UI**: Next.js with modern dark cinema styling

---

## 📂 Project Structure

```
scenemind/
├── backend/
│   ├── main.py         # FastAPI API Routing & MCP handler
│   ├── agent.py        # Vertex AI Generative reasoning layer
│   ├── search.py       # MongoDB Atlas Vector Search operations
│   └── embeddings.py   # Cached Google text-embedding-005 calls
├── pipeline/
│   ├── fetch_movies.py # TMDB API & Wikipedia plot web scrapers
│   ├── enrich.py       # Gemini thematic JSON metadata generator
│   └── index.py        # Embedding pipeline & MongoDB Atlas uploader
├── .env                # Local secrets configuration (ignored in git)
├── .env.example        # Shared template configuration
├── requirements.txt    # Python backend dependencies
├── LICENSE             # Open-source license (MIT)
└── README.md           # Onboarding documentation
```

---

## ⚙️ Quick Start Installation

### 1. Clone & Set Up Python Environment
```bash
# Create and activate virtual environment
python -m venv venv
source venv/bin/activate  # On Windows use: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configuration
Copy `.env.example` into a new file named `.env` and fill in your keys:
```env
TMDB_API_KEY=your_tmdb_api_key_here
MONGODB_URI=mongodb+srv://<user>:<password>@cluster0.xxxxx.mongodb.net/
MONGODB_DB=scenemind
GOOGLE_CLOUD_PROJECT=your-gcp-project-id
GOOGLE_CLOUD_REGION=us-central1
```

### 3. Run TMDB & Wikipedia Indexer
To run a quick test indexer on a 2-item sample:
```bash
python pipeline/index.py
```
To run the full movies (200 items) + Tintin albums (24 items) scraping, enrichment, and vector uploading pipeline:
```bash
python pipeline/index.py --run
```

### 4. Create the MongoDB Atlas Vector Search Index
Go to your MongoDB Atlas dashboard -> **Search** -> **Create Search Index** -> Select **Atlas Vector Search**. Name the index `vector_index` and map it to your `movies` collection using this exact JSON config:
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
*Note: Declaring the `type` field as a `filter` field is critical to prevent database crashes when toggling search filters (Gotcha #1).*

### 5. Launch FastAPI Backend
```bash
# From project root
uvicorn backend.main:app --reload --port 8080
```
Open [http://localhost:8080/docs](http://localhost:8080/docs) in your browser to view the interactive OpenAPI/Swagger documentation.

---

## 🛡️ Hackathon Crucial Implementation Notes

* **Tenacity Quota Safeguards**: Heavy ingestion pipelines often exhaust default Vertex AI API quotas (e.g. 15 RPM). SceneMind implements robust random exponential retries via the `tenacity` library in `pipeline/enrich.py` to ensure seamless completion.
* **Structured Output Optimization**: Rather than parsing raw markdown code fences, SceneMind configures Vertex AI GenerativeModels to emit native JSON structures directly using `response_mime_type="application/json"`.
* **Database Filtering Recovery**: The backend search pipeline (`backend/search.py`) features a dual-layer search recovery pattern. If your MongoDB index does not have type-filtering enabled, it catches the database exception gracefully and performs safe in-memory filtering.

---

## 📄 License
This project is open-source and licensed under the [MIT License](LICENSE).
