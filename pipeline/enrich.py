"""
pipeline/enrich.py

Uses Gemini to extract emotional, psychological, and moral metadata
from raw plot text. Works for both movies and comics/manga.

The enriched fields (emotional_themes, psychological_themes, moral_themes,
character_archetypes, tone, comparable_works) are what get embedded —
not the raw plot text. This dramatically improves vector search quality.
"""

import json
import os
from google import genai
from google.genai import types
from dotenv import load_dotenv
from tenacity import retry, stop_after_attempt, wait_random_exponential

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    print("WARNING: GEMINI_API_KEY is not set!")
client = genai.Client(api_key=api_key)

ENRICHMENT_MODEL_NAME = "gemini-2.0-flash"

# ─────────────────────────────────────────────────────────────────────────────
# MOVIE / TV ENRICHMENT PROMPT (original, unchanged logic)
# ─────────────────────────────────────────────────────────────────────────────

MOVIE_ENRICH_PROMPT = """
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

# ─────────────────────────────────────────────────────────────────────────────
# COMIC / MANGA ENRICHMENT PROMPT (comics-specific vocabulary)
# ─────────────────────────────────────────────────────────────────────────────

COMIC_ENRICH_PROMPT = """
Analyze this comic book or manga's plot summary and any provided tags/genres.
Extract its underlying emotional atmosphere, psychological depth, and thematic architecture
as a reader would *feel* it — optimized for mood-based discovery.

You must return a valid JSON object matching this schema precisely:
{{
  "emotional_themes": ["List of exactly 5 specific emotions or moods a reader experiences (e.g., 'melancholy', 'quiet grief', 'euphoric freedom', 'existential dread', 'nostalgic warmth')"],
  "psychological_themes": ["List of exactly 5 psychological concepts, inner conflicts, or mental states depicted (e.g., 'identity crisis', 'trauma recovery', 'obsessive desire', 'moral bankruptcy', 'survivor guilt')"],
  "moral_themes": ["List of exactly 3 moral dilemmas, ethical choices, or philosophical questions raised"],
  "character_archetypes": ["List of main character archetypes (e.g., 'reluctant hero', 'fallen antihero', 'wise mentor', 'tragic villain', 'everyman observer')"],
  "tone": "One word only: dark, hopeful, tense, comedic, nostalgic, epic, whimsical, bittersweet, melancholic, or gritty",
  "comparable_works": ["List of 2-3 similar manga, comics, or novels a fan would also enjoy"],
  "reading_mood": ["List of 3 specific reading moods or weather/settings where this work fits perfectly (e.g., 'rainy afternoon', 'late night insomnia', 'cozy winter day', 'stormy evening')"]
}}

Return ONLY valid JSON. Do not include markdown code fences or introductory text.

Title: {title}
Source Tags/Genres: {tags}
Plot Summary: {plot}
"""


@retry(wait=wait_random_exponential(min=1, max=60), stop=stop_after_attempt(5))
def _call_gemini_enrich(prompt: str) -> dict:
    """Call Gemini with retry logic for enrichment."""
    response = client.models.generate_content(
        model=ENRICHMENT_MODEL_NAME,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.2,
        ),
    )
    return json.loads(response.text.strip())


def enrich_document(title: str, plot: str, doc_type: str = "movie", extra_tags: list = None) -> dict:
    """
    Enrich a single document via Gemini.

    Args:
        title:      Document title
        plot:       Plot/synopsis text (min 50 chars recommended)
        doc_type:   'movie' or 'comic' — selects the appropriate prompt
        extra_tags: Optional list of source tags (e.g. AniList tags, genres)
                    Only used when doc_type='comic'

    Returns:
        Dict with enriched fields, or {} on failure.
    """
    if not plot or len(plot) < 30:
        print(f"    [enrich] Skipping '{title}' — plot too short ({len(plot)} chars)")
        return {}

    cleaned_plot = plot[:2500]

    if doc_type == "comic":
        tags_str = ", ".join(extra_tags) if extra_tags else "none"
        prompt = COMIC_ENRICH_PROMPT.format(
            title=title,
            tags=tags_str,
            plot=cleaned_plot,
        )
    else:
        prompt = MOVIE_ENRICH_PROMPT.format(title=title, plot=cleaned_plot)

    try:
        return _call_gemini_enrich(prompt)
    except Exception as e:
        print(f"    [enrich] Failed to enrich '{title}' after retries: {e}")
        return {}


# Keep legacy function name for backward compatibility with existing index.py calls
def enrich_document_with_retry(title: str, plot: str) -> dict:
    """Legacy wrapper — calls enrich_document with doc_type='movie'."""
    return enrich_document(title, plot, doc_type="movie")


if __name__ == "__main__":
    print("Testing Gemini enrichment — Movie mode...")
    result = enrich_document(
        title="The Dark Knight",
        plot="When the menace known as the Joker wreaks havoc and chaos on the people of Gotham, Batman must accept one of the greatest psychological and physical tests of his ability to fight injustice.",
        doc_type="movie",
    )
    print("Movie enrichment result:")
    print(json.dumps(result, indent=2))

    print("\nTesting Gemini enrichment — Comic mode...")
    result2 = enrich_document(
        title="Berserk",
        plot="Guts is a lone mercenary warrior who joins the Band of the Hawk, led by the charismatic Griffith. As they rise to power, Guts discovers his own desire for purpose — only for that world to be destroyed in a catastrophic betrayal that leaves him cursed and hunted by demons.",
        doc_type="comic",
        extra_tags=["Psychological", "Dark Fantasy", "Tragedy", "Seinen", "Gore", "Revenge"],
    )
    print("Comic enrichment result:")
    print(json.dumps(result2, indent=2))
