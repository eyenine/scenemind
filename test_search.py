import os
import json
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv()
client = MongoClient(os.getenv("MONGODB_URI"))
db = client[os.getenv("MONGODB_DB", "scenemind")]
col = db["movies"]

print(f"Total documents in DB: {col.count_documents({})}")
doc = col.find_one({})
if doc:
    print(f"Sample doc title: {doc.get('title')}")
    emb = doc.get("embedding", [])
    print(f"Sample embedding length: {len(emb)}")
    if len(emb) > 0:
        print(f"Sample embedding start: {emb[:3]}")

# Try a basic vector search
try:
    dummy_vector = [0.1] * 768
    pipeline = [
        {
            "$vectorSearch": {
                "index": "vector_index",
                "path": "embedding",
                "queryVector": dummy_vector,
                "numCandidates": 10,
                "limit": 5
            }
        }
    ]
    res = list(col.aggregate(pipeline))
    print(f"Vector search results count: {len(res)}")
except Exception as e:
    print(f"Vector search failed: {e}")
