import os
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv()

MONGO_URI = os.getenv("MONGODB_URI")
DB_NAME = os.getenv("MONGODB_DB", "scenemind")

def check_connection():
    if not MONGO_URI:
        print("[ERROR]: MONGODB_URI is not set in your .env file!")
        return False
        
    print("Connecting to MongoDB Atlas...")
    try:
        # Hide password in connection logs
        masked_uri = MONGO_URI
        if "@" in MONGO_URI:
            parts = MONGO_URI.split("@")
            user_part = parts[0].split("//")[-1]
            masked_uri = f"mongodb+srv://{user_part.split(':')[0]}:*****@{parts[1]}"
        print(f"URI: {masked_uri}")
        
        client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
        # Force a connection check
        client.server_info()
        print("[SUCCESS]: Successfully connected to MongoDB Atlas!")
        
        # List databases
        dbs = client.list_database_names()
        print(f"Databases available: {dbs}")
        
        db = client[DB_NAME]
        print(f"Using database: '{DB_NAME}'")
        
        # Check collections
        collections = db.list_collection_names()
        print(f"Collections available: {collections}")
        
        if "movies" in collections:
            count = db["movies"].count_documents({})
            print(f"Found '{count}' documents inside the 'movies' collection.")
            
            # Check vector indexes
            print("Checking search indexes on 'movies' collection...")
            try:
                indexes = list(db["movies"].list_search_indexes())
                print(f"Search Indexes found: {indexes}")
            except Exception as ie:
                print(f"Could not list search indexes (requires advanced Atlas API keys or older cluster version): {ie}")
                print("Make sure you manually verify that 'vector_index' is created in the Atlas UI.")
        else:
            print("[WARNING]: The 'movies' collection does not exist yet. It will be created automatically when you run the pipeline.")
            
        return True
    except Exception as e:
        print("[ERROR]: Failed to connect to MongoDB Atlas!")
        print(f"Details: {e}")
        print("\nCommon fixes:")
        print("1. Whitelist IP address '0.0.0.0/0' (Allow all) in your MongoDB Atlas Network Access console.")
        print("2. Verify that your username and password do not contain special characters that aren't url-encoded.")
        return False

if __name__ == "__main__":
    check_connection()
