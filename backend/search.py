import os
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv()

# MongoDB configuration
MONGO_URI = os.getenv("MONGODB_URI")
DB_NAME = os.getenv("MONGODB_DB", "scenemind")

client = None
db = None
collection = None

def get_db_collection():
    global client, db, collection
    if collection is None:
        if not MONGO_URI:
            raise ValueError("MONGODB_URI is not set. Please specify it in your .env file.")
        client = MongoClient(MONGO_URI)
        db = client[DB_NAME]
        collection = db["movies"]
    return collection

def vector_search(query_embedding, limit=8, filter_type="movie"):
    """
    Perform a MongoDB Atlas Vector Search against the enriched movies collection.
    Matches documents using cosine similarity on the 'embedding' field.
    
    Parameters:
    - query_embedding: list of 768 floats (query vector).
    - limit: maximum matching documents to return.
    - filter_type: 'movie', 'tintin', or 'all' / None (excludes filter).
    """
    col = get_db_collection()
    
    # Base vector search configuration
    vector_search_stage = {
        "index": "vector_index",
        "path": "embedding",
        "queryVector": query_embedding,
        "numCandidates": 60,
        "limit": limit
    }
    
    # Apply type filter if specified (e.g. searching ONLY movies or ONLY Tintin)
    # WARNING (Gotcha #1): Atlas Vector Search requires declaring the filter field ('type')
    # in the index configuration. If not declared, queries with filters will fail.
    if filter_type in ["movie", "tintin"]:
        vector_search_stage["filter"] = {"type": {"$eq": filter_type}}
        
    pipeline = [
        {
            "$vectorSearch": vector_search_stage
        },
        {
            "$project": {
                "_id": {"$toString": "$_id"},  # Convert ObjectId to string for easy JSON serializing
                "type": 1,
                "title": 1,
                "wiki_plot": 1,
                "overview": 1,
                "emotional_themes": 1,
                "psychological_themes": 1,
                "moral_themes": 1,
                "character_archetypes": 1,
                "tone": 1,
                "poster_path": 1,
                "release_year": 1,
                "vote_average": 1,
                "comparable_works": 1,
                "score": {"$meta": "vectorSearchScore"}
            }
        }
    ]
    
    try:
        results = list(col.aggregate(pipeline))
        return results
    except Exception as e:
        error_msg = str(e)
        # Check if the crash is due to missing 'filter' properties in the Atlas search index config (Gotcha #1)
        if "filter" in error_msg.lower() or "index" in error_msg.lower():
            print("\n" + "="*80)
            print("CRITICAL DATABASE EXCEPTION OCCURRED DURING VECTOR SEARCH!")
            print("This usually means you enabled filtering, but your MongoDB Atlas Vector Search Index")
            print("does not declare the 'type' field as a filter field.")
            print("\nTo fix this, edit your Vector Index configuration in the Atlas UI to include:")
            print("  { \"type\": \"filter\", \"path\": \"type\" }")
            print("="*80 + "\n")
            
            # Safe Fallback: Re-run vector search WITHOUT the filter stage to avoid crashing the server,
            # then filter in-memory as a recovery mechanism!
            print("Executing fallback search without filter, and resolving type filters in-memory...")
            fallback_stage = {
                "index": "vector_index",
                "path": "embedding",
                "queryVector": query_embedding,
                "numCandidates": 100,  # Grab larger candidate set
                "limit": 100
            }
            fallback_pipeline = [
                {"$vectorSearch": fallback_stage},
                {
                    "$project": {
                        "_id": {"$toString": "$_id"},
                        "type": 1,
                        "title": 1,
                        "wiki_plot": 1,
                        "overview": 1,
                        "emotional_themes": 1,
                        "psychological_themes": 1,
                        "moral_themes": 1,
                        "character_archetypes": 1,
                        "tone": 1,
                        "poster_path": 1,
                        "release_year": 1,
                        "vote_average": 1,
                        "comparable_works": 1,
                        "score": {"$meta": "vectorSearchScore"}
                    }
                }
            ]
            raw_results = list(col.aggregate(fallback_pipeline))
            
            # Filter in-memory
            if filter_type in ["movie", "tintin"]:
                filtered = [r for r in raw_results if r.get("type") == filter_type]
            else:
                filtered = raw_results
                
            return filtered[:limit]
            
        else:
            print(f"Database error during Vector Search: {e}")
            raise e
