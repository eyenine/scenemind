import os
from google import genai
from dotenv import load_dotenv

load_dotenv()

# Initialize Google AI Studio client
api_key = os.getenv("GEMINI_API_KEY")
client = genai.Client(api_key=api_key) if api_key else None

def get_embedding(text: str) -> list[float]:
    """Convert text block to 768-dim vector using Gemini embedding model."""
    try:
        if not client:
            raise Exception("GEMINI_API_KEY is not set.")
            
        response = client.models.embed_content(
            model='gemini-embedding-2',
            contents=text
        )
        return response.embeddings[0].values[:768]  # Returns a list of 768 floats
    except Exception as e:
        print(f"Embedding generation failed: {e}")
        # Return standard 768-dimensional zeros vector as fallback
        return [0.0] * 768
