import os
import vertexai
from vertexai.language_models import TextEmbeddingModel
from dotenv import load_dotenv

load_dotenv()

# Initialize Google Cloud Vertex AI
PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "scenemind-hackathon")
REGION = os.getenv("GOOGLE_CLOUD_REGION", "us-central1")

try:
    vertexai.init(project=PROJECT_ID, location=REGION)
except Exception as e:
    print(f"Vertex AI initialization warning in backend: {e}")

_embed_model = None

def get_embedding_model():
    """Singleton pattern to cache and retrieve Google's text-embedding-005 model."""
    global _embed_model
    if _embed_model is None:
        try:
            _embed_model = TextEmbeddingModel.from_pretrained("text-embedding-005")
        except Exception as e:
            print(f"Failed to load TextEmbeddingModel: {e}")
            raise e
    return _embed_model

def get_embedding(text: str) -> list:
    """Generate 768-dimensional text embedding vector."""
    if not text:
        return [0.0] * 768
    try:
        model = get_embedding_model()
        embeddings = model.get_embeddings([text])
        return embeddings[0].values
    except Exception as e:
        print(f"Error generating query embedding in backend: {e}")
        # Return fallback zero vector rather than crashing API
        return [0.0] * 768
