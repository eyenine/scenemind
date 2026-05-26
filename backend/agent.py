import json
import os
from google import genai
from google.genai import types
from dotenv import load_dotenv
from tenacity import retry, stop_after_attempt, wait_random_exponential

# Import backend modules
from backend.embeddings import get_embedding
from backend.search import vector_search

load_dotenv()

# Initialize Google AI Studio client
api_key = os.getenv("GEMINI_API_KEY")
client = genai.Client(api_key=api_key)

REASONING_MODEL_NAME = "gemini-2.5-flash"

REASONING_PROMPT = """
You are SceneMind, an emotionally intelligent cinema and storytelling expert.
A user has executed an emotional semantic search with this query: "{query}"

We queried our vector database and retrieved the top matching results:
{results_block}

Your job is to analyze each movie/album against the user's search intent.
Provide a highly specific, 1-2 sentence explanation clarifying WHY this work matches the user's emotional query.
Connect the work's theme, protagonist's conflict, or tone directly to the user's query keywords. Do not speak in generic terms.

You must return a valid JSON array matching this exact schema:
[
  {{
    "title": "Exact Title of the movie/album",
    "explanation": "1-2 sentences of emotional/psychological connection mapping",
    "match_score": 0.85
  }}
]

Return ONLY the JSON array. Do not include markdown fences, introductory text, or concluding notes.
"""

@retry(wait=wait_random_exponential(min=1, max=20), stop=stop_after_attempt(4))
def _call_movie_reasoning(prompt: str) -> dict:
    """Make Gemini reasoning call with automatic retry."""
    response = client.models.generate_content(
        model=REASONING_MODEL_NAME,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.3
        )
    )
    return json.loads(response.text.strip())

def semantic_search_with_reasoning(query: str, filter_type: str = "movie"):
    query_vector = get_embedding(query)
    raw_results = vector_search(query_vector, limit=6, filter_type=filter_type)
    
    if not raw_results:
        return []
        
    results_list = []
    for r in raw_results:
        summary = (
            f"Title: {r['title']}\n"
            f"Themes: {', '.join(r.get('emotional_themes', []))} | {', '.join(r.get('psychological_themes', []))}\n"
            f"Moral Conflict: {', '.join(r.get('moral_themes', []))}\n"
            f"Tone: {r.get('tone', '')}\n"
            f"Overview: {r.get('wiki_plot', '')[:300]}...\n"
        )
        results_list.append(summary)
        
    results_block = "\n---\n".join(results_list)
    prompt = REASONING_PROMPT.format(query=query, results_block=results_block)
    
    try:
        explanations = _call_movie_reasoning(prompt)
        
        enriched_results = []
        for doc in raw_results:
            reason = next((e for e in explanations if e["title"].lower() == doc["title"].lower()), None)
            if reason:
                doc["reason"] = reason.get("explanation", "")
                doc["reason_score"] = reason.get("match_score", 0.85)
            else:
                themes_str = ", ".join(doc.get("emotional_themes", [])[:3])
                doc["reason"] = f"Matches the query's underlying vibes through its central themes of {themes_str} and a {doc.get('tone', 'immersive')} atmosphere."
                doc["reason_score"] = 0.75
            enriched_results.append(doc)
            
        return enriched_results
    except Exception as e:
        print(f"Reasoning layer failed after retries: {e}. Returning raw search results.")
        for doc in raw_results:
            doc["reason"] = doc.get("overview", "")[:150] + "..."
            doc["reason_score"] = 0.8
        return raw_results

CHARACTER_COMPARE_PROMPT = """
You are an expert in narrative psychology, character design, and psychoanalysis.
Conduct an in-depth psychological comparison between these two characters:
1. Character A: {char1}
2. Character B: {char2}

Provide a structured psychological breakdown covering:
1. Core Motivation and Worldview (What drives them? What is their fundamental belief about humanity?)
2. Moral Framework (How do they rationalize their extreme or complex actions?)
3. Manipulation and Relational Tactics (How do they interact with others to achieve their goals?)
4. Tragic Flaw or Psychological Downfall (What causes their narrative decay or ultimate failure?)
5. Narrative Appeal (Why do audiences find them compelling?)

Use precise psychological terms (e.g., Machiavellianism, cognitive dissonance, projection, hubris) and refer specifically to their actions in their respective works.
Ensure the output is highly readable with clear section headings.
"""

@retry(wait=wait_random_exponential(min=1, max=20), stop=stop_after_attempt(4))
def _call_character_compare(prompt: str) -> str:
    """Make Gemini character comparison call with automatic retry."""
    response = client.models.generate_content(
        model=REASONING_MODEL_NAME,
        contents=prompt
    )
    return response.text

def compare_characters(char1: str, char2: str) -> str:
    prompt = CHARACTER_COMPARE_PROMPT.format(char1=char1, char2=char2)
    try:
        return _call_character_compare(prompt)
    except Exception as e:
        print(f"Character comparison failed after retries: {e}")
        return f"Psychological analysis could not be completed at this time due to API service timeouts."

TASTE_PROFILE_PROMPT = """
You are a media psychologist. A user has provided a list of movies, shows, or characters they love:
{titles_list}

Analyze these titles to extract the hidden common threads, psychological motifs, and structural choices they share.
Map their subconscious narrative preferences.

You must return a valid JSON object matching this schema precisely:
{{
  "core_themes": ["List of 4 key narrative or emotional themes they seek (e.g. 'institutional corruption', 'found family')"],
  "preferred_tone": "Description of the overarching tone they gravitate toward",
  "protagonist_preference": "Type of main characters they enjoy (e.g. 'cynical idealists', 'morally gray strategists')",
  "narrative_style": "Storytelling style (e.g. 'non-linear slow-burns', 'intense high-stakes pacing')",
  "psychological_insight": "A compassionate, insightful, single-paragraph analysis (5-6 sentences) explaining what their media taste reveals about their current emotional or intellectual desires."
}}

Return ONLY valid JSON. Do not include markdown code fences or introductory text.
"""

@retry(wait=wait_random_exponential(min=1, max=20), stop=stop_after_attempt(4))
def _call_taste_analysis(prompt: str) -> dict:
    """Make Gemini taste analysis call with automatic retry."""
    response = client.models.generate_content(
        model=REASONING_MODEL_NAME,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.3
        )
    )
    return json.loads(response.text.strip())

def analyze_taste(titles: list) -> dict:
    if not titles:
        return {}
        
    titles_list = ", ".join(f"'{t}'" for t in titles)
    prompt = TASTE_PROFILE_PROMPT.format(titles_list=titles_list)
    
    try:
        return _call_taste_analysis(prompt)
    except Exception as e:
        print(f"Taste profile generation failed after retries: {e}")
        return {
            "core_themes": ["complex character studies", "moral ambiguities"],
            "preferred_tone": "immersive and thought-provoking",
            "protagonist_preference": "emotionally deep and gray characters",
            "narrative_style": "reflective and atmosphere-driven",
            "psychological_insight": "Your selection indicates a strong appreciation for characters facing high moral stakes. You prefer narratives that don't offer simple right-and-wrong answers, choosing instead to witness how complex figures justify their compromises."
        }
