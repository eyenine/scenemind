import json
import os
import vertexai
from vertexai.generative_models import GenerativeModel, GenerationConfig
from dotenv import load_dotenv
from tenacity import retry, stop_after_attempt, wait_random_exponential

load_dotenv()

# Initialize Google Cloud Vertex AI
PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "scenemind-hackathon")
REGION = os.getenv("GOOGLE_CLOUD_REGION", "us-central1")

try:
    vertexai.init(project=PROJECT_ID, location=REGION)
except Exception as e:
    print(f"Vertex AI initialization warning: {e}. Ensure you have the gcloud CLI configured locally.")

# Using gemini-1.5-flash for enrichment as it is incredibly fast, highly accurate for parsing schemas, and very cost-effective
ENRICHMENT_MODEL_NAME = "gemini-1.5-flash"
model = None

def get_enrichment_model():
    global model
    if model is None:
        model = GenerativeModel(ENRICHMENT_MODEL_NAME)
    return model

ENRICH_PROMPT = """
Analyze this film/show plot summary or description, and extract its underlying emotional, psychological, and moral architecture.

You must return a valid JSON object matching this schema precisely:
{{
  "emotional_themes": ["List of exactly 5 specific emotions, feelings, or moods present in the narrative (e.g., 'existential dread', 'melancholy', 'grief')"],
  "psychological_themes": ["List of exactly 5 deep psychological concepts, conflicts, or states shown (e.g., 'cognitive dissonance', 'hubris', 'paranoia')"],
  "moral_themes": ["List of exactly 3 distinct moral dilemmas, choices, or ethical character arcs"],
  "character_archetypes": ["List of major character archetypes present (e.g., 'tragic antihero', 'corrupted mentor', 'unwitting catalyst')"],
  "tone": "One word only: dark, hopeful, tense, comedic, nostalgic, epic, whimsical, bittersweet, or melancholic",
  "comparable_works": ["List of 2-3 globally recognized similar film/show/book titles"]
}}

Return ONLY valid JSON. Do not include markdown code fences or introductory text.

Title: {title}
Plot Summary: {plot}
"""

@retry(wait=wait_random_exponential(min=1, max=60), stop=stop_after_attempt(5))
def enrich_document_with_retry(title, plot):
    """
    Call Gemini model to generate high-value psychological/emotional metadata.
    Uses exponential backoff retries via Tenacity to bypass default 15 RPM quota constraints (Gotcha #2).
    """
    if not plot or len(plot) < 50:
        return {}

    cleaned_plot = plot[:2500]  # Limit context token count
    prompt = ENRICH_PROMPT.format(title=title, plot=cleaned_plot)
    
    # Configure generation parameters to force native JSON output directly (Gotcha #3)
    config = GenerationConfig(
        response_mime_type="application/json",
        temperature=0.2  # Lower temperature leads to more consistent, schema-compliant structures
    )
    
    try:
        model_instance = get_enrichment_model()
        response = model_instance.generate_content(prompt, generation_config=config)
        
        # Load directly. Since response_mime_type is JSON, the response will be pure JSON content
        data = json.loads(response.text.strip())
        return data
    except json.JSONDecodeError as je:
        print(f"JSON decode failed for '{title}'. Retrying... Raw output: {response.text}")
        raise je
    except Exception as e:
        print(f"Error calling Vertex AI for enrichment on '{title}': {e}")
        raise e

def enrich_document(title, plot):
    """Safe wrapper around retry block to return a blank dict on ultimate failure."""
    try:
        return enrich_document_with_retry(title, plot)
    except Exception as e:
        print(f"Failed to enrich document '{title}' after multiple retries: {e}")
        return {}

if __name__ == "__main__":
    # Small test query
    print("Testing Vertex AI Gemini enrichment...")
    test_title = "The Dark Knight"
    test_plot = "When the menace known as the Joker wreaks havoc and chaos on the people of Gotham, Batman must accept one of the greatest psychological and physical tests of his ability to fight injustice."
    
    try:
        enriched_data = enrich_document(test_title, test_plot)
        print("Enrichment success! Result:")
        print(json.dumps(enriched_data, indent=2))
    except Exception as e:
        print(f"Enrichment test failed: {e}. Check GCP billing, authentication, and quotas.")
