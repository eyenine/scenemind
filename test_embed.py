import os
from google import genai
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
client = genai.Client(api_key=api_key)

try:
    models = client.models.list()
    for m in models:
        if 'embed' in m.name.lower():
            print(f"Found embedding model: {m.name}")
except Exception as e:
    print(f"Failed to list models: {e}")
