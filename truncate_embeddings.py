import os
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv()
client = MongoClient(os.getenv("MONGODB_URI"))
col = client[os.getenv("MONGODB_DB", "scenemind")]["movies"]

count = 0
for doc in col.find({"embedding": {"$exists": True}}):
    emb = doc["embedding"]
    if len(emb) > 768:
        col.update_one({"_id": doc["_id"]}, {"$set": {"embedding": emb[:768]}})
        count += 1

print(f"Truncated {count} embeddings to 768 dimensions.")
