import os
from google import genai
from dotenv import load_dotenv
from tenacity import retry, stop_after_attempt, wait_random_exponential

load_dotenv()

# Initialize Google AI Studio client
api_key = os.getenv("GEMINI_API_KEY")
client = genai.Client(api_key=api_key) if api_key else None

@retry(wait=wait_random_exponential(min=1, max=30), stop=stop_after_attempt(4))
def _call_embed_content(text: str) -> list[float]:
    """Helper to call embedding API with tenacity retry."""
    if not client:
        raise Exception("GEMINI_API_KEY is not set.")
    response = client.models.embed_content(
        model='gemini-embedding-2',
        contents=text
    )
    return response.embeddings[0].values[:768]

def get_embedding(text: str) -> list[float]:
    """Convert text block to 768-dim vector using Gemini embedding model with automatic retry."""
    try:
        return _call_embed_content(text)
    except Exception as e:
        print(f"Embedding generation failed after retries: {e}")
        # Return standard 768-dimensional zeros vector as fallback
        return [0.0] * 768

