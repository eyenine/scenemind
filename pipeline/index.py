"""
pipeline/index.py

Orchestrates the full data pipeline:
  1. Fetch raw documents (movies or comics)
  2. Enrich with Gemini (emotional_themes, psychological_themes, tone, etc.)
  3. Build a context-dense embedding text block
  4. Generate 768-dim embedding via Gemini Embedding
  5. Upsert into MongoDB Atlas with type tag for vector index filtering

Usage:
  python -m pipeline.index                    # test: 1 movie + dry run
  python -m pipeline.index --movies           # full movie pipeline (~200 docs)
  python -m pipeline.index --comics           # full comics pipeline (all sources)
  python -m pipeline.index --comics --source jikan     # manga only
  python -m pipeline.index --comics --source anilist   # AniList manga only
  python -m pipeline.index --comics --source comicvine # Western comics only
  python -m pipeline.index --all              # movies + comics together
"""

import os
import sys
import time
from pymongo import MongoClient
from dotenv import load_dotenv

# Fix Windows cp1252 console encoding (manga titles contain Unicode chars)
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from pipeline.fetch_movies import build_dataset
from pipeline.fetch_comics import build_comics_dataset
from pipeline.enrich import enrich_document
from backend.embeddings import get_embedding

load_dotenv()


# ─────────────────────────────────────────────────────────────────────────────
# EMBEDDING TEXT BUILDER
# ─────────────────────────────────────────────────────────────────────────────

def build_embedding_text(doc: dict) -> str:
    """
    Compile all enriched emotional/psychological metadata into one
    context-dense text block for vectorization.

    Embedding enriched structures performs significantly better than
    embedding raw plot text alone — this is the core of the semantic search.

    For comics, we additionally include:
    - anilist_tags: rich emotional/psychological descriptors
    - reading_mood: specific reading situations (e.g. 'rainy afternoon')
    - genre_label: Manga / Manhwa / Graphic Novel etc.
    """
    parts = [
        doc.get("title", ""),
        doc.get("wiki_plot", "")[:600],
        " ".join(doc.get("emotional_themes", [])),
        " ".join(doc.get("psychological_themes", [])),
        " ".join(doc.get("moral_themes", [])),
        " ".join(doc.get("character_archetypes", [])),
        doc.get("tone", ""),
        " ".join(doc.get("comparable_works", [])),
    ]

    # Comics-specific extras
    if doc.get("type") == "comic":
        parts += [
            " ".join(doc.get("anilist_tags", [])),
            " ".join(doc.get("reading_mood", [])),
            doc.get("genre_label", ""),
            " ".join(doc.get("genres", [])[:5]),
        ]

    return " | ".join(filter(None, parts))


# ─────────────────────────────────────────────────────────────────────────────
# CORE UPLOADER
# ─────────────────────────────────────────────────────────────────────────────

def upload_and_index_dataset(dataset: list, label: str = "documents"):
    """
    Process, enrich, vectorize, and upsert documents to MongoDB Atlas.

    Args:
        dataset: List of raw documents from fetch_movies.py or fetch_comics.py
        label:   Human-readable label for logging (e.g. 'movies', 'comics')
    """
    mongo_uri = os.getenv("MONGODB_URI")
    db_name = os.getenv("MONGODB_DB", "scenemind")

    if not mongo_uri:
        print("ERROR: MONGODB_URI environment variable is blank.")
        print("Set your MONGODB_URI connection string in the .env file.")
        return

    masked = mongo_uri.split("@")[-1] if "@" in mongo_uri else mongo_uri
    print(f"Connecting to MongoDB Atlas: {masked}")

    mongo_client = MongoClient(mongo_uri)
    db = mongo_client[db_name]
    collection = db["movies"]   # All content lives in the 'movies' collection

    total = len(dataset)
    print(f"\nStarting {label} pipeline. Processing {total} documents...\n")

    successful = 0
    skipped = 0
    failed = 0

    for i, doc in enumerate(dataset):
        title = doc.get("title", f"[untitled-{i}]")
        doc_type = doc.get("type", "movie")
        print(f"\n--- [{i+1}/{total}] {doc_type.upper()}: '{title}' ---")

        try:
            # 1. Enrich with Gemini
            extra_tags = doc.get("anilist_tags", []) + doc.get("genres", [])
            enriched = enrich_document(
                title=title,
                plot=doc.get("wiki_plot", ""),
                doc_type=doc_type,
                extra_tags=extra_tags if doc_type == "comic" else None,
            )

            if not enriched:
                print(f"    [index] Skipping '{title}' — enrichment returned empty.")
                skipped += 1
                time.sleep(4.0)
                continue

            doc.update(enriched)

            # 2. Build context-dense embedding text
            embedding_text = build_embedding_text(doc)
            doc["embedding_text"] = embedding_text

            # 3. Generate 768-dim embedding
            doc["embedding"] = get_embedding(embedding_text)

            # 4. Upsert into MongoDB (idempotent — safe to re-run)
            query = {"title": title, "type": doc_type}
            collection.update_one(query, {"$set": doc}, upsert=True)

            successful += 1
            tone = doc.get("tone", "?")
            themes_preview = ", ".join(doc.get("emotional_themes", [])[:2])
            print(f"    ✓ Indexed: tone={tone} | themes: {themes_preview}")

        except Exception as e:
            print(f"    ✗ FAILED to process '{title}': {e}")
            failed += 1

        # Throttle: Gemini free tier is ~15 RPM = 1 call per 4s
        # Each doc uses 1 enrichment call + 1 embedding call = 2 calls
        # 4s gap keeps us comfortably within quota
        time.sleep(4.0)

    print(f"\n{'='*60}")
    print(f"Pipeline Complete — {label}")
    print(f"  ✓ Successful: {successful}/{total}")
    print(f"  ⚠ Skipped:   {skipped}/{total}")
    print(f"  ✗ Failed:    {failed}/{total}")
    print(f"{'='*60}")
    print(f"\nIMPORTANT: Ensure your MongoDB Atlas Vector Search Index")
    print(f"('vector_index') declares the 'type' field as a filter field.")
    print(f"In Atlas UI: Search Indexes → vector_index → Edit → add filter path 'type'")


# ─────────────────────────────────────────────────────────────────────────────
# MAIN ENTRY POINT
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    args = sys.argv[1:]

    run_movies    = "--movies" in args or "--all" in args
    run_comics    = "--comics" in args or "--all" in args
    run_full      = "--run" in args or "--movies" in args or "--comics" in args or "--all" in args

    # Comic source filter (default: all)
    comic_source = "all"
    if "--source" in args:
        idx = args.index("--source")
        if idx + 1 < len(args):
            comic_source = args[idx + 1]

    print("="*60)
    print("SceneMind Data Pipeline")
    print("="*60)
    print(f"  Mode:         {'Full run' if run_full else 'Dry run (1-page test)'}")
    print(f"  Movies:       {'Yes' if run_movies else 'No'}")
    print(f"  Comics:       {'Yes' if run_comics else 'No'}")
    if run_comics:
        print(f"  Comic source: {comic_source}")
    print()

    if not run_full:
        # Default: no flags → dry run test with 1 movie
        print("No mode specified. Running dry-run test with 1 movie document.")
        print("Flags available:")
        print("  --movies          : Run full movie pipeline (~200 docs)")
        print("  --comics          : Run full comics pipeline (all sources)")
        print("  --comics --source jikan|anilist|comicvine")
        print("  --all             : Run both movies and comics")
        print()

        try:
            print("Fetching 1 test movie...")
            test_movies = build_dataset(pages=1)[:1]
            upload_and_index_dataset(test_movies, label="test (1 movie)")
        except Exception as e:
            print(f"Dry run test failed: {e}")
        sys.exit(0)

    # ── Full pipeline runs ─────────────────────────────────────────────────

    all_docs = []

    if run_movies:
        print("="*60)
        print("FETCHING MOVIES (TMDB + Wikipedia)")
        print("="*60)
        movies = build_dataset(pages=10)   # ~200 movies
        print(f"Fetched {len(movies)} movies.\n")
        all_docs.extend(movies)

    if run_comics:
        print("="*60)
        print(f"FETCHING COMICS (source={comic_source})")
        print("="*60)
        comics = build_comics_dataset(
            source=comic_source,
            jikan_pages=4,    # ~100 manga
            anilist_pages=4,  # ~200 manga (50/page)
            include_comicvine=True,
        )
        print(f"Fetched {len(comics)} comics.\n")
        all_docs.extend(comics)

    if not all_docs:
        print("No documents to process. Exiting.")
        sys.exit(1)

    # Split by type for labelled logging
    movies_only = [d for d in all_docs if d.get("type") == "movie"]
    comics_only = [d for d in all_docs if d.get("type") == "comic"]

    if movies_only and comics_only:
        print(f"\nProcessing combined dataset: {len(movies_only)} movies + {len(comics_only)} comics")
        upload_and_index_dataset(all_docs, label=f"movies+comics ({len(all_docs)} docs)")
    elif movies_only:
        upload_and_index_dataset(movies_only, label=f"movies ({len(movies_only)} docs)")
    elif comics_only:
        upload_and_index_dataset(comics_only, label=f"comics ({len(comics_only)} docs)")
