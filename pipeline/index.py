import os
import time
import vertexai
from vertexai.language_models import TextEmbeddingModel
from pymongo import MongoClient
from dotenv import load_dotenv

# Import our scrapers and enrichers
from fetch_movies import build_dataset, build_tintin_dataset
from enrich import enrich_document

load_dotenv()

# Initialize GCP & Vertex AI
PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "scenemind-hackathon")
REGION = os.getenv("GOOGLE_CLOUD_REGION", "us-central1")

try:
    vertexai.init(project=PROJECT_ID, location=REGION)
except Exception as e:
    print(f"Vertex AI initialization warning: {e}")

# Stable Google Text Embedding Model
embed_model = None

def get_embed_model():
    global embed_model
    if embed_model is None:
        embed_model = TextEmbeddingModel.from_pretrained("text-embedding-005")
    return embed_model

def get_embedding(text):
    """Convert text block to 768-dim vector using Google's embedding model."""
    try:
        model = get_embed_model()
        embeddings = model.get_embeddings([text])
        return embeddings[0].values  # Returns a list of 768 floats
    except Exception as e:
        print(f"Embedding generation failed: {e}")
        # Return standard 768-dimensional zeros vector as fallback to avoid crashing pipeline
        return [0.0] * 768

def build_embedding_text(doc):
    """
    Combine enriched emotional metadata, psychological themes, moral dilemmas,
    and plot snippets into one highly context-dense text block for vectorization.
    Embedding enriched structures performs significantly better than embedding raw plot text!
    """
    parts = [
        doc.get("title", ""),
        doc.get("wiki_plot", "")[:600],  # Keep core plot outline
        " ".join(doc.get("emotional_themes", [])),
        " ".join(doc.get("psychological_themes", [])),
        " ".join(doc.get("moral_themes", [])),
        " ".join(doc.get("character_archetypes", [])),
        doc.get("tone", ""),
        " ".join(doc.get("comparable_works", []))
    ]
    return " | ".join(filter(None, parts))

def upload_and_index_dataset(dataset):
    """
    Process, enrich, vectorize, and upload documents to MongoDB Atlas.
    """
    mongo_uri = os.getenv("MONGODB_URI")
    db_name = os.getenv("MONGODB_DB", "scenemind")
    
    if not mongo_uri:
        print("ERROR: MONGODB_URI environment variable is blank. Skipping DB upload.")
        print("Set your MONGODB_URI connection string inside the .env file.")
        return
        
    print(f"Connecting to MongoDB Atlas at: {mongo_uri.split('@')[-1]}") # Hide credentials in output
    client = MongoClient(mongo_uri)
    db = client[db_name]
    collection = db["movies"]
    
    # Optional: Clear collection first if you want a clean database re-index
    # collection.delete_many({})
    
    total_docs = len(dataset)
    print(f"Starting pipeline. Processing {total_docs} total documents...")
    
    successful_count = 0
    for i, doc in enumerate(dataset):
        title = doc["title"]
        print(f"\n--- [{i+1}/{total_docs}] Processing: '{title}' ---")
        
        try:
            # 1. Generate deep narrative and thematic metadata via Gemini 1.5 Flash
            enriched = enrich_document(title, doc["wiki_plot"])
            doc.update(enriched)
            
            # 2. Compile everything into a context-dense block
            embedding_text = build_embedding_text(doc)
            doc["embedding_text"] = embedding_text
            
            # 3. Create 768-dimensional text embedding
            doc["embedding"] = get_embedding(embedding_text)
            
            # 4. Insert/update in MongoDB Atlas
            # Use update_one with upsert to prevent double-inserting if run multiple times
            query = {"title": title, "type": doc["type"]}
            collection.update_one(query, {"$set": doc}, upsert=True)
            
            successful_count += 1
            print(f"Indexed successfully: {title} (Type: {doc['type']})")
        except Exception as e:
            print(f"Failed to process and index document '{title}': {e}")
            
        # Throttling to guarantee we remain comfortably within Gemini RPM quotas (e.g. 15 RPM limits)
        time.sleep(4.0)
        
    print(f"\n==========================================")
    print(f"Pipeline Completed! Successfully indexed {successful_count}/{total_docs} documents.")
    print(f"Vector search index must be named 'vector_index' and defined on the 'embedding' field in the Atlas UI.")
    print(f"==========================================")

if __name__ == "__main__":
    # Test option: user can run python index.py directly to execute indexer
    print("Do you want to run the full movies + Tintin indexing pipeline?")
    print("Ensure you have set GOOGLE_CLOUD_PROJECT and MONGODB_URI in your .env first.")
    
    # We will build and upload a subset for testing or let the user choose
    import sys
    run_full = False
    if len(sys.argv) > 1 and sys.argv[1] == "--run":
        run_full = True
        
    if run_full:
        # Fetch raw movie and Tintin pages
        print("Gathering raw datasets...")
        movies = build_dataset(pages=10) # ~200 movies
        tintin = build_tintin_dataset() # 24 albums
        all_docs = movies + tintin
        
        upload_and_index_dataset(all_docs)
    else:
        print("\nTo run the full indexing pipeline, execute this script with the --run flag:")
        print("python index.py --run")
        print("\nLoading small test sample of 2 items to verify data pipelines...")
        try:
            movies = build_dataset(pages=1)[:1] # 1 movie
            tintin = build_tintin_dataset()[:1]  # 1 Tintin album
            test_docs = movies + tintin
            
            upload_and_index_dataset(test_docs)
        except Exception as e:
            print(f"Sample test indexing failed: {e}")
