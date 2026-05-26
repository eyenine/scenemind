import requests
import time
import os
import re
from dotenv import load_dotenv

load_dotenv()

TMDB_KEY = os.getenv("TMDB_API_KEY")
BASE_URL = "https://api.themoviedb.org/3"

# Direct list of 24 classic Tintin albums to build a highly precise Tintin dataset
TINTIN_ALBUMS = [
    "The Crab with the Golden Claws",
    "The Secret of the Unicorn",
    "Red Rackham's Treasure",
    "The Seven Crystal Balls",
    "Prisoners of the Sun",
    "Land of Black Gold",
    "Destination Moon",
    "Explorers on the Moon",
    "The Calculus Affair",
    "The Red Sea Sharks",
    "Tintin in Tibet",
    "The Castafiore Emerald",
    "Flight 714 to Sydney",
    "Tintin and the Picaros",
    "The Black Island",
    "King Ottokar's Sceptre",
    "The Shooting Star",
    "Cigars of the Pharaoh",
    "The Blue Lotus",
    "The Broken Ear",
    "Tintin in America",
    "Tintin in the Congo",
    "Tintin in the Land of the Soviets",
    "Tintin and Alph-Art"
]

def clean_title_for_wiki(title):
    """Clean the movie title to format it nicely for Wikipedia's REST API endpoint."""
    # Remove release years in brackets e.g. "Movie (2020)" -> "Movie"
    title = re.sub(r'\s*\(\d{4}\)\s*', '', title)
    return title.strip()

def get_wikipedia_plot(title):
    """
    Fetch a clean summary/plot from Wikipedia using their REST API page summary.
    If the direct lookup fails, it tries to search Wikipedia first to resolve the correct page title.
    """
    cleaned_title = clean_title_for_wiki(title)
    
    # Try direct page summary lookup first
    formatted_title = cleaned_title.replace(" ", "_")
    url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{formatted_title}"
    try:
        r = requests.get(url, headers={"User-Agent": "SceneMindHackathonAgent/1.0 (contact@scenemind.com)"}, timeout=10)
        if r.status_code == 200:
            data = r.json()
            return data.get("extract", "")
    except Exception as e:
        print(f"Error fetching wiki direct plot for '{title}': {e}")

    # Fallback: Search Wikipedia search API to resolve the exact page title
    search_url = "https://en.wikipedia.org/w/api.php"
    params = {
        "action": "query",
        "list": "search",
        "srsearch": f"{cleaned_title} film",
        "format": "json"
    }
    try:
        r = requests.get(search_url, params=params, headers={"User-Agent": "SceneMindHackathonAgent/1.0"}, timeout=10)
        if r.status_code == 200:
            search_results = r.json().get("query", {}).get("search", [])
            if search_results:
                best_title = search_results[0]["title"]
                best_formatted = best_title.replace(" ", "_")
                url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{best_formatted}"
                r2 = requests.get(url, headers={"User-Agent": "SceneMindHackathonAgent/1.0"}, timeout=10)
                if r2.status_code == 200:
                    return r2.json().get("extract", "")
    except Exception as e:
        print(f"Fallback Wiki search failed for '{title}': {e}")
        
    return ""

def get_popular_movies(pages=15):
    """Fetch popular movies from TMDB API."""
    if not TMDB_KEY:
        raise ValueError("TMDB_API_KEY environment variable is not set. Please set it in your .env file.")
        
    movies = []
    print(f"Fetching popular movies from TMDB (pages 1 to {pages})...")
    for page in range(1, pages + 1):
        url = f"{BASE_URL}/movie/popular"
        params = {
            "api_key": TMDB_KEY,
            "page": page,
            "language": "en-US"
        }
        try:
            r = requests.get(url, params=params, timeout=10)
            if r.status_code == 200:
                results = r.json().get("results", [])
                movies.extend(results)
                print(f"Fetched page {page}/{pages}: got {len(results)} movies.")
            else:
                print(f"Failed to fetch page {page}: HTTP status {r.status_code}")
        except Exception as e:
            print(f"Error fetching page {page}: {e}")
        time.sleep(0.2)  # Respect rate limit
        
    return movies

def build_dataset(pages=15):
    """
    Build movie dataset, fetching Wikipedia plot summaries for richer content search,
    and tagging each document as type 'movie' for proper Vector Index filtering.
    """
    raw_movies = get_popular_movies(pages=pages)
    dataset = []
    print(f"Processing and enriching {len(raw_movies)} TMDB movies with Wikipedia plots...")
    
    for i, m in enumerate(raw_movies):
        title = m["title"]
        # Fetch wiki plot
        wiki_plot = get_wikipedia_plot(title)
        
        # Fallback to TMDB overview if Wikipedia lookup is blank
        final_plot = wiki_plot if wiki_plot and len(wiki_plot) > 50 else m.get("overview", "")
        
        dataset.append({
            "type": "movie",  # CRITICAL: explicit type tagging for Atlas Vector Search filtering!
            "tmdb_id": m["id"],
            "title": title,
            "overview": m.get("overview", ""),
            "wiki_plot": final_plot,
            "poster_path": m.get("poster_path", ""),
            "release_year": m.get("release_date", "")[:4] if m.get("release_date") else "",
            "vote_average": m.get("vote_average", 0),
            "genres": m.get("genre_ids", [])
        })
        print(f"Processed movie {i+1}/{len(raw_movies)}: {title}")
        time.sleep(0.1)  # Throttle to avoid hitting Wikipedia or TMDB endpoints too hard
        
    return dataset

def build_tintin_dataset():
    """
    Build Tintin dataset using classic comic book titles, fetching plots from Wikipedia
    and tagging each as type 'tintin' for proper Vector Index filtering.
    """
    print(f"Building Tintin dataset for {len(TINTIN_ALBUMS)} albums...")
    tintin_dataset = []
    
    for i, album in enumerate(TINTIN_ALBUMS):
        # Fetch plots. Tintin articles on Wikipedia are usually structured as "The_Crab_with_the_Golden_Claws"
        plot = get_wikipedia_plot(album)
        
        # Fallback description if Wikipedia lookup is blank
        final_plot = plot if plot and len(plot) > 50 else f"A classic comic book adventure of Tintin: {album}."
        
        tintin_dataset.append({
            "type": "tintin",  # Tagged as 'tintin'
            "title": album,
            "wiki_plot": final_plot,
            "poster_path": "",
            "release_year": "",
            "vote_average": 0,
            "genres": []
        })
        print(f"Processed Tintin album {i+1}/{len(TINTIN_ALBUMS)}: {album}")
        time.sleep(0.2)
        
    return tintin_dataset

if __name__ == "__main__":
    # Test dataset building with just 1 page to verify keys and requests are working
    print("Testing TMDB + Wiki connection...")
    try:
        test_movies = build_dataset(pages=1)
        print(f"Success! Fetched {len(test_movies)} movies.")
        print(f"Example movie: {test_movies[0]['title']}")
    except Exception as e:
        print(f"Test failed: {e}")
