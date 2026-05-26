import json
import os
from google import genai
from google.genai import types
from dotenv import load_dotenv
from tenacity import retry, stop_after_attempt, wait_random_exponential

load_dotenv()

# Initialize Google AI Studio client (Bypass Vertex AI)
api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    print("WARNING: GEMINI_API_KEY is not set!")
client = genai.Client(api_key=api_key)

ENRICHMENT_MODEL_NAME = "gemini-3.5-flash"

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
    if not plot or len(plot) < 50:
        return {}

    cleaned_plot = plot[:2500]
    prompt = ENRICH_PROMPT.format(title=title, plot=cleaned_plot)
    
    try:
        response = client.models.generate_content(
            model=ENRICHMENT_MODEL_NAME,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.2
            )
        )
        data = json.loads(response.text.strip())
        return data
    except Exception as e:
        print(f"Error calling Gemini API for enrichment on '{title}': {e}")
        raise e

def enrich_document(title, plot):
    try:
        return enrich_document_with_retry(title, plot)
    except Exception as e:
        print(f"Failed to enrich document '{title}' after multiple retries: {e}")
        return {}

if __name__ == "__main__":
    print("Testing Google AI Studio Gemini enrichment...")
    test_title = "The Dark Knight"
    test_plot = "When the menace known as the Joker wreaks havoc and chaos on the people of Gotham, Batman must accept one of the greatest psychological and physical tests of his ability to fight injustice."
    try:
        enriched_data = enrich_document(test_title, test_plot)
        print("Enrichment success! Result:")
        print(json.dumps(enriched_data, indent=2))
    except Exception as e:
        print(f"Enrichment test failed: {e}")
