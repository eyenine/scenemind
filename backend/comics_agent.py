import json
import os
from google import genai
from google.genai import types
from dotenv import load_dotenv
from tenacity import retry, stop_after_attempt, wait_random_exponential

from backend.embeddings import get_embedding
from backend.search import vector_search

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
client = genai.Client(api_key=api_key)

COMIC_MODEL_NAME = "gemini-2.5-flash"

# ---------------------------------------------------------------------------
# Mood Expansion — converts a short mood/emotion/weather phrase into a rich
# semantic narrative paragraph before embedding. This dramatically improves
# vector recall for terse queries like "rainy melancholy" or "euphoric chaos".
# ---------------------------------------------------------------------------
MOOD_EXPANSION_PROMPT = """
You are a mood-to-narrative translator for a comics and manga discovery engine.
A reader described their current emotional state, desired reading mood, or atmosphere as:
"{raw_query}"

Expand this into a rich 3-4 sentence narrative description of the kind of story,
atmosphere, pacing, protagonist type, and emotional journey they are most likely
seeking right now. Focus on thematic, emotional, and atmospheric vocabulary —
not genre labels or specific titles. Be evocative and precise.

Return ONLY the expanded description. No preamble, no bullet points, no commentary.
"""

# ---------------------------------------------------------------------------
# Comics Reasoning — explains WHY each comic/manga matches the reader's mood.
# ---------------------------------------------------------------------------
COMIC_REASONING_PROMPT = """
You are an expert comics and manga curator with deep knowledge of narrative mood,
art style, and emotional atmosphere across manga, manhwa, webtoons, and Western comics.

A reader described how they feel or what mood they're in:
"{query}"

These comics and manga were retrieved as potential matches from our database:
{results_block}

For each work, write 1-2 sentences explaining specifically WHY this comic or manga
suits the reader's current emotional state or mood. Reference the art style, pacing,
protagonist's inner world, atmospheric tone, or narrative rhythm. Be evocative and
precise — not generic.

Return ONLY a valid JSON array matching this exact schema:
[
  {{
    "title": "Exact title of the work",
    "explanation": "1-2 sentences of mood-matched reasoning",
    "match_score": 0.85
  }}
]

Return ONLY the JSON array. Do not include markdown fences, introductory text, or notes.
"""


@retry(wait=wait_random_exponential(min=1, max=20), stop=stop_after_attempt(4))
def _call_expand_mood_query(prompt: str) -> str:
    """Make Gemini call with automatic retry."""
    response = client.models.generate_content(
        model=COMIC_MODEL_NAME,
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0.6,
            max_output_tokens=300
        )
    )
    return response.text.strip()

def expand_mood_query(raw_query: str) -> str:
    """
    Expands a short mood/emotion/weather query into a rich semantic paragraph
    to improve vector search recall. Falls back to the original query on failure.
    """
    prompt = MOOD_EXPANSION_PROMPT.format(raw_query=raw_query)
    try:
        expanded = _call_expand_mood_query(prompt)
        print(f"[comics_agent] Expanded '{raw_query}' → '{expanded[:80]}...'")
        return expanded
    except Exception as e:
        print(f"[comics_agent] Mood expansion failed after retries: {e}. Using raw query.")
        return raw_query


@retry(wait=wait_random_exponential(min=1, max=20), stop=stop_after_attempt(4))
def _call_comic_reasoning(prompt: str) -> dict:
    """Make Gemini reasoning call with automatic retry."""
    response = client.models.generate_content(
        model=COMIC_MODEL_NAME,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.5
        )
    )
    return json.loads(response.text.strip())

def comic_search_with_reasoning(query: str) -> list:
    """
    Full comics mood search pipeline:
    1. Expand the mood query into a rich semantic paragraph.
    2. Embed the expanded paragraph.
    3. Vector search the 'comic' type collection.
    4. Apply comics-specific Gemini reasoning layer.
    Returns enriched result list with 'reason' and 'reason_score' fields.
    """
    # Step 1: Mood expansion for richer embedding
    expanded_query = expand_mood_query(query)

    # Step 2: Embed the expanded query
    query_vector = get_embedding(expanded_query)

    # Step 3: Vector search filtered to comic type
    raw_results = vector_search(query_vector, limit=8, filter_type="comic")

    if not raw_results:
        return []

    # Step 4: Build results block for reasoning prompt
    results_list = []
    for r in raw_results:
        summary = (
            f"Title: {r['title']}\n"
            f"Emotional Themes: {', '.join(r.get('emotional_themes', []))}\n"
            f"Psychological Themes: {', '.join(r.get('psychological_themes', []))}\n"
            f"Tone: {r.get('tone', '')}\n"
            f"Overview: {r.get('wiki_plot', r.get('overview', ''))[:300]}...\n"
        )
        results_list.append(summary)

    results_block = "\n---\n".join(results_list)
    prompt = COMIC_REASONING_PROMPT.format(
        query=query,
        results_block=results_block
    )

    # Step 5: Reasoning layer
    try:
        explanations = _call_comic_reasoning(prompt)

        enriched_results = []
        for doc in raw_results:
            reason = next(
                (e for e in explanations if e["title"].lower() == doc["title"].lower()),
                None
            )
            if reason:
                doc["reason"] = reason.get("explanation", "")
                doc["reason_score"] = reason.get("match_score", 0.82)
            else:
                # Fallback: construct a reason from available metadata
                themes_str = ", ".join(doc.get("emotional_themes", [])[:3])
                tone = doc.get("tone", "atmospheric")
                doc["reason"] = (
                    f"Matches your mood through its themes of {themes_str} "
                    f"and a distinctly {tone} narrative atmosphere."
                )
                doc["reason_score"] = 0.72
            enriched_results.append(doc)

        return enriched_results

    except Exception as e:
        print(f"[comics_agent] Reasoning layer failed after retries: {e}. Returning raw results.")
        for doc in raw_results:
            themes_str = ", ".join(doc.get("emotional_themes", [])[:3])
            doc["reason"] = f"Matches through themes of {themes_str}."
            doc["reason_score"] = 0.72
        return raw_results
