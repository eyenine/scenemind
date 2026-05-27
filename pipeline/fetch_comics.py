"""
pipeline/fetch_comics.py

Fetches comics and manga metadata from three sources:
  1. Jikan (MyAnimeList) — top manga/manhwa, no API key needed
  2. AniList GraphQL     — manga with rich emotional/psychological tags, no API key needed
  3. Comic Vine          — Western comics/graphic novels, free API key required
  4. Wikipedia REST API  — long-form plot summaries (reused from fetch_movies.py)

All documents are tagged with type="comic" for MongoDB Atlas Vector Search filtering.

Usage:
  python -m pipeline.fetch_comics              # dry-run: shows count
  python -m pipeline.fetch_comics --source all # fetch all sources
  python -m pipeline.fetch_comics --source jikan
  python -m pipeline.fetch_comics --source anilist
  python -m pipeline.fetch_comics --source comicvine
"""

import sys
import requests
import time
import os
import re
from dotenv import load_dotenv

# ── Fix Windows cp1252 console encoding ──────────────────────────────────────
# Manga/comic titles often contain Unicode chars (em-dash, Japanese, etc.)
# that crash on Windows terminals defaulting to cp1252.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

load_dotenv()

COMIC_VINE_API_KEY = os.getenv("COMIC_VINE_API_KEY", "")

# Shared headers — Wikipedia requires a descriptive User-Agent
WIKI_HEADERS = {"User-Agent": "SceneMindHackathonAgent/2.0 (contact@scenemind.com)"}


# ─────────────────────────────────────────────────────────────────────────────
# WIKIPEDIA PLOT FETCHER (reused from fetch_movies.py, adapted for comics)
# ─────────────────────────────────────────────────────────────────────────────

def clean_title_for_wiki(title: str) -> str:
    """Strip trailing year annotations like '(2020)' from titles."""
    return re.sub(r'\s*\(\d{4}\)\s*', '', title).strip()


def get_wikipedia_plot(title: str, disambiguation_hint: str = "") -> str:
    """
    Fetch a plain-text plot/summary from the Wikipedia REST API.
    Falls back to the Wikipedia search API if direct page lookup fails.
    disambiguation_hint: extra keyword appended to search (e.g. 'manga' or 'comic').
    """
    cleaned = clean_title_for_wiki(title)
    formatted = cleaned.replace(" ", "_")

    # 1. Direct page summary attempt
    url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{formatted}"
    try:
        r = requests.get(url, headers=WIKI_HEADERS, timeout=10)
        if r.status_code == 200:
            extract = r.json().get("extract", "")
            if len(extract) > 80:
                return extract
    except Exception as e:
        print(f"    [wiki] Direct lookup failed for '{title}': {e}")

    # 2. Search fallback
    search_url = "https://en.wikipedia.org/w/api.php"
    hint = disambiguation_hint or "manga comic"
    params = {
        "action": "query",
        "list": "search",
        "srsearch": f"{cleaned} {hint}",
        "format": "json",
        "srlimit": 3,
    }
    try:
        r = requests.get(search_url, params=params, headers=WIKI_HEADERS, timeout=10)
        if r.status_code == 200:
            results = r.json().get("query", {}).get("search", [])
            for result in results:
                best = result["title"].replace(" ", "_")
                r2 = requests.get(
                    f"https://en.wikipedia.org/api/rest_v1/page/summary/{best}",
                    headers=WIKI_HEADERS, timeout=10
                )
                if r2.status_code == 200:
                    extract = r2.json().get("extract", "")
                    if len(extract) > 80:
                        return extract
    except Exception as e:
        print(f"    [wiki] Search fallback failed for '{title}': {e}")

    return ""


# ─────────────────────────────────────────────────────────────────────────────
# SOURCE 1: JIKAN (MyAnimeList) — FREE, NO API KEY
# Docs: https://jikan.moe/  |  Rate limit: 3 req/sec, 60/min
# ─────────────────────────────────────────────────────────────────────────────

JIKAN_BASE = "https://api.jikan.moe/v4"

# Demographic filters that map to genre labels for richer metadata
JIKAN_DEMOGRAPHICS = [
    ("Shounen", 27),   # MAL demographic IDs
    ("Seinen",  42),
    ("Josei",   43),
    ("Shoujo",  25),
]


def _jikan_get(endpoint: str, params: dict, retries: int = 3) -> dict:
    """GET wrapper with retry + Jikan rate-limit respect (1 req/sec safe margin)."""
    url = f"{JIKAN_BASE}{endpoint}"
    for attempt in range(retries):
        try:
            r = requests.get(url, params=params, timeout=15)
            if r.status_code == 429:
                wait = 2 ** attempt
                print(f"    [jikan] Rate limited. Waiting {wait}s...")
                time.sleep(wait)
                continue
            if r.status_code == 200:
                return r.json()
            print(f"    [jikan] HTTP {r.status_code} for {url}")
            return {}
        except Exception as e:
            print(f"    [jikan] Request error (attempt {attempt+1}): {e}")
            time.sleep(2)
    return {}


def fetch_jikan_top_manga(pages: int = 4, per_page: int = 25) -> list:
    """
    Fetch top-scoring manga from Jikan (MAL).
    Returns raw Jikan items for processing.
    """
    items = []
    print(f"[Jikan] Fetching top manga ({pages} pages × {per_page}/page)...")
    for page in range(1, pages + 1):
        data = _jikan_get("/manga", {
            "order_by": "score",
            "sort": "desc",
            "limit": per_page,
            "page": page,
            "sfw": "true",   # safe-for-work filter
        })
        batch = data.get("data", [])
        items.extend(batch)
        print(f"    [Jikan] Page {page}/{pages}: fetched {len(batch)} manga")
        time.sleep(1.1)  # 1 req/sec safe margin

    return items


def fetch_jikan_by_demographic(limit_per_demo: int = 25) -> list:
    """Fetch manga segmented by demographic (Seinen, Shounen, Josei, Shoujo)."""
    items = []
    for demo_name, demo_id in JIKAN_DEMOGRAPHICS:
        print(f"[Jikan] Fetching {demo_name} manga...")
        data = _jikan_get("/manga", {
            "demographics": demo_id,
            "order_by": "score",
            "sort": "desc",
            "limit": limit_per_demo,
            "sfw": "true",
        })
        batch = data.get("data", [])
        # Tag with demographic
        for item in batch:
            item["_demographic_label"] = demo_name
        items.extend(batch)
        print(f"    [Jikan] {demo_name}: {len(batch)} items")
        time.sleep(1.1)

    return items


def jikan_item_to_doc(item: dict) -> dict:
    """Convert a raw Jikan manga item to a SceneMind pipeline document."""
    title = (
        item.get("title_english")
        or item.get("title")
        or ""
    )
    synopsis = item.get("synopsis") or ""
    # Strip MAL boilerplate from synopses
    synopsis = re.sub(r'\[Written by MAL Rewrite\]', '', synopsis).strip()

    # Genre labels from MAL
    genres = [g.get("name", "") for g in item.get("genres", [])]
    themes = [t.get("name", "") for t in item.get("themes", [])]
    demographics = [d.get("name", "") for d in item.get("demographics", [])]
    demo_label = item.get("_demographic_label", "")
    if demo_label and demo_label not in demographics:
        demographics.append(demo_label)

    # Cover image
    images = item.get("images", {})
    poster_path = (
        images.get("jpg", {}).get("large_image_url")
        or images.get("jpg", {}).get("image_url")
        or ""
    )

    # Score → normalize to 0-10 scale (MAL uses 0-10)
    score = item.get("score") or 0

    # Release year
    published = item.get("published", {})
    year = ""
    if published.get("from"):
        year = published["from"][:4]

    return {
        "type": "comic",
        "source": "jikan",
        "mal_id": item.get("mal_id"),
        "title": title,
        "overview": synopsis,
        "wiki_plot": synopsis,   # will be supplemented by Wikipedia below
        "poster_path": poster_path,
        "release_year": year,
        "vote_average": score,
        "genres": genres + themes + demographics,
        "genre_label": demographics[0] if demographics else "Manga",
    }


def build_jikan_dataset(pages: int = 4, with_demographics: bool = True) -> list:
    """
    Full Jikan pipeline:
    1. Fetch top manga by score
    2. Optionally fetch by demographic buckets
    3. Deduplicate by title
    4. Supplement with Wikipedia plot for richer text
    """
    raw = fetch_jikan_top_manga(pages=pages)
    if with_demographics:
        raw += fetch_jikan_by_demographic(limit_per_demo=20)

    # Deduplicate by MAL ID
    seen_ids = set()
    unique = []
    for item in raw:
        mid = item.get("mal_id")
        if mid not in seen_ids:
            seen_ids.add(mid)
            unique.append(item)

    print(f"[Jikan] {len(unique)} unique manga after dedup (from {len(raw)} raw items)")

    dataset = []
    for i, item in enumerate(unique):
        doc = jikan_item_to_doc(item)
        if not doc["title"]:
            continue

        # Try Wikipedia for a richer plot (MAL synopses are short)
        wiki = get_wikipedia_plot(doc["title"], disambiguation_hint="manga")
        if wiki and len(wiki) > 100:
            doc["wiki_plot"] = wiki
        else:
            doc["wiki_plot"] = doc["overview"]

        dataset.append(doc)
        print(f"    [Jikan] {i+1}/{len(unique)}: {doc['title']} ({doc['release_year']}) — plot: {len(doc['wiki_plot'])} chars")
        time.sleep(0.35)  # Wikipedia rate limit

    return dataset


# ─────────────────────────────────────────────────────────────────────────────
# SOURCE 2: ANILIST GRAPHQL — FREE, NO API KEY
# Docs: https://anilist.gitbook.io/anilist-apiv2-docs/
# Rate limit: 90 requests/minute
# Best feature: granular emotional/psychological TAGS system
# ─────────────────────────────────────────────────────────────────────────────

ANILIST_URL = "https://graphql.anilist.co"

ANILIST_QUERY = """
query ($page: Int, $perPage: Int) {
  Page(page: $page, perPage: $perPage) {
    pageInfo { hasNextPage currentPage }
    media(type: MANGA, sort: SCORE_DESC, isAdult: false) {
      id
      title { english romaji }
      description(asHtml: false)
      tags { name category rank isMediaSpoiler }
      genres
      averageScore
      popularity
      startDate { year }
      coverImage { large medium }
      countryOfOrigin
      format
    }
  }
}
"""


def fetch_anilist_manga(pages: int = 4, per_page: int = 50) -> list:
    """
    Fetch top-scoring manga from AniList GraphQL.
    AniList tags include psychological/emotional descriptors like:
    'Psychological', 'Tragedy', 'Philosophical', 'Melancholic', 'Gore', etc.
    """
    items = []
    print(f"[AniList] Fetching top manga ({pages} pages × {per_page}/page)...")

    for page in range(1, pages + 1):
        try:
            r = requests.post(
                ANILIST_URL,
                json={"query": ANILIST_QUERY, "variables": {"page": page, "perPage": per_page}},
                headers={"Content-Type": "application/json", "Accept": "application/json"},
                timeout=20,
            )
            if r.status_code == 429:
                print("    [AniList] Rate limited. Waiting 60s...")
                time.sleep(62)
                continue
            if r.status_code != 200:
                print(f"    [AniList] HTTP {r.status_code}")
                break

            data = r.json().get("data", {}).get("Page", {})
            batch = data.get("media", [])
            items.extend(batch)
            has_next = data.get("pageInfo", {}).get("hasNextPage", False)
            print(f"    [AniList] Page {page}/{pages}: fetched {len(batch)} manga")

            if not has_next:
                break
            time.sleep(0.8)  # 90 req/min = ~0.67s per req, 0.8s is safe
        except Exception as e:
            print(f"    [AniList] Error on page {page}: {e}")
            time.sleep(2)

    return items


def _clean_html(text: str) -> str:
    """Remove HTML tags from AniList descriptions."""
    if not text:
        return ""
    clean = re.sub(r'<[^>]+>', ' ', text)
    clean = re.sub(r'\s+', ' ', clean).strip()
    # Remove spoiler note
    clean = re.sub(r'\(Source:.*?\)', '', clean).strip()
    return clean


def anilist_item_to_doc(item: dict) -> dict:
    """Convert raw AniList media item to SceneMind pipeline document."""
    title_data = item.get("title", {})
    title = title_data.get("english") or title_data.get("romaji") or ""

    description = _clean_html(item.get("description", ""))

    # AniList tags — filter to non-spoiler, rank > 50 (more prominent tags)
    all_tags = item.get("tags", [])
    prominent_tags = [
        t["name"] for t in all_tags
        if not t.get("isMediaSpoiler") and t.get("rank", 0) >= 50
    ]

    genres = item.get("genres", [])
    score = (item.get("averageScore") or 0) / 10.0  # Convert 0-100 → 0-10

    start_date = item.get("startDate", {})
    year = str(start_date.get("year", "")) if start_date.get("year") else ""

    cover = item.get("coverImage", {})
    poster_path = cover.get("large") or cover.get("medium") or ""

    country = item.get("countryOfOrigin", "JP")
    fmt = item.get("format", "MANGA")
    genre_label = {
        "KR": "Manhwa",
        "CN": "Manhua",
        "JP": "Manga",
    }.get(country, "Manga")
    if fmt == "NOVEL":
        genre_label = "Light Novel"

    return {
        "type": "comic",
        "source": "anilist",
        "anilist_id": item.get("id"),
        "title": title,
        "overview": description,
        "wiki_plot": description,
        "poster_path": poster_path,
        "release_year": year,
        "vote_average": round(score, 1),
        "genres": genres,
        # Store AniList tags separately — used by enrich.py for richer emotional metadata
        "anilist_tags": prominent_tags,
        "genre_label": genre_label,
    }


def build_anilist_dataset(pages: int = 4) -> list:
    """
    Full AniList pipeline:
    1. Fetch top manga by score
    2. Supplement with Wikipedia plots
    """
    raw = fetch_anilist_manga(pages=pages)

    # Deduplicate by AniList ID
    seen_ids = set()
    unique = [item for item in raw if (item.get("id") not in seen_ids) and not seen_ids.add(item.get("id"))]

    print(f"[AniList] {len(unique)} unique manga after dedup")

    dataset = []
    for i, item in enumerate(unique):
        doc = anilist_item_to_doc(item)
        if not doc["title"]:
            continue

        # Supplement with Wikipedia for longer plots
        wiki = get_wikipedia_plot(doc["title"], disambiguation_hint="manga anime")
        if wiki and len(wiki) > 100:
            doc["wiki_plot"] = wiki
        else:
            doc["wiki_plot"] = doc["overview"]

        dataset.append(doc)
        print(f"    [AniList] {i+1}/{len(unique)}: {doc['title']} — tags: {len(doc['anilist_tags'])}, plot: {len(doc['wiki_plot'])} chars")
        time.sleep(0.35)

    return dataset


# ─────────────────────────────────────────────────────────────────────────────
# SOURCE 3: COMIC VINE — FREE API KEY (register at comicvine.gamespot.com/api)
# Docs: https://comicvine.gamespot.com/api/documentation
# Rate limit: 200 requests/hour, 1 req/second minimum interval
# ─────────────────────────────────────────────────────────────────────────────

COMIC_VINE_BASE = "https://comicvine.gamespot.com/api"

# Curated list of high-quality Western comic series/graphic novels
# Comic Vine volume IDs for iconic titles (fallback if API search is slow)
CURATED_COMIC_VINE_VOLUMES = [
    "Watchmen",
    "The Dark Knight Returns",
    "Maus",
    "Persepolis",
    "Saga",
    "Sandman",
    "Y The Last Man",
    "Preacher",
    "V for Vendetta",
    "From Hell",
    "The Walking Dead",
    "Blankets",
    "Fun Home",
    "Ghost World",
    "Batman: Year One",
    "Kingdom Come",
    "Bone",
    "Akira",
    "Transmetropolitan",
    "100 Bullets",
    "Planetary",
    "All-Star Superman",
    "Batman: The Long Halloween",
    "Daredevil: Born Again",
    "Scott Pilgrim",
    "Fables",
    "The Invisibles",
    "Promethea",
    "League of Extraordinary Gentlemen",
    "Hellboy",
]


def _comicvine_get(endpoint: str, params: dict) -> dict:
    """GET wrapper for Comic Vine API with 1-second rate limit enforcement."""
    if not COMIC_VINE_API_KEY:
        print("    [Comic Vine] WARNING: COMIC_VINE_API_KEY not set in .env — skipping Comic Vine source.")
        return {}

    url = f"{COMIC_VINE_BASE}/{endpoint}/"
    params.update({
        "api_key": COMIC_VINE_API_KEY,
        "format": "json",
    })
    try:
        r = requests.get(url, params=params, timeout=15)
        if r.status_code == 200:
            return r.json()
        print(f"    [Comic Vine] HTTP {r.status_code} for {endpoint}")
        return {}
    except Exception as e:
        print(f"    [Comic Vine] Request error: {e}")
        return {}


def fetch_comicvine_volume_by_name(name: str) -> dict | None:
    """Search Comic Vine for a volume by name and return the best match."""
    data = _comicvine_get("search", {
        "query": name,
        "resources": "volume",
        "limit": 3,
        "field_list": "id,name,description,image,publisher,start_year,count_of_issues",
    })
    results = data.get("results", [])
    if not results:
        return None

    # Pick the result whose name most closely matches
    for r in results:
        if r.get("name", "").lower() == name.lower():
            return r
    return results[0]


def _clean_comic_vine_html(text: str) -> str:
    """Comic Vine descriptions contain HTML — strip it."""
    if not text:
        return ""
    clean = re.sub(r'<[^>]+>', ' ', text)
    clean = re.sub(r'&amp;', '&', clean)
    clean = re.sub(r'&lt;', '<', clean)
    clean = re.sub(r'&gt;', '>', clean)
    clean = re.sub(r'&quot;', '"', clean)
    clean = re.sub(r'\s+', ' ', clean).strip()
    return clean


def comicvine_volume_to_doc(volume: dict, title_override: str = "") -> dict:
    """Convert a Comic Vine volume dict to a SceneMind pipeline document."""
    title = title_override or volume.get("name", "")
    description = _clean_comic_vine_html(volume.get("description", ""))

    publisher_data = volume.get("publisher") or {}
    publisher = publisher_data.get("name", "") if isinstance(publisher_data, dict) else ""

    image_data = volume.get("image") or {}
    poster_path = (
        image_data.get("medium_url")
        or image_data.get("small_url")
        or ""
    ) if isinstance(image_data, dict) else ""

    year = str(volume.get("start_year", "")) if volume.get("start_year") else ""

    return {
        "type": "comic",
        "source": "comicvine",
        "comicvine_id": volume.get("id"),
        "title": title,
        "overview": description,
        "wiki_plot": description,
        "poster_path": poster_path,
        "release_year": year,
        "vote_average": 0,
        "genres": [publisher] if publisher else [],
        "genre_label": "Graphic Novel",
        "publisher": publisher,
    }


def build_comicvine_dataset() -> list:
    """
    Fetch curated Western comics from Comic Vine by title name search.
    Supplements each with a Wikipedia plot for richer text.
    Requires COMIC_VINE_API_KEY in .env
    """
    if not COMIC_VINE_API_KEY:
        print("[Comic Vine] COMIC_VINE_API_KEY not set — skipping this source entirely.")
        print("             Register free at: https://comicvine.gamespot.com/api/")
        return []

    print(f"[Comic Vine] Fetching {len(CURATED_COMIC_VINE_VOLUMES)} curated Western comics...")
    dataset = []

    for i, name in enumerate(CURATED_COMIC_VINE_VOLUMES):
        print(f"    [Comic Vine] {i+1}/{len(CURATED_COMIC_VINE_VOLUMES)}: Searching '{name}'...")
        volume = fetch_comicvine_volume_by_name(name)

        if not volume:
            print(f"    [Comic Vine] Not found: '{name}' — skipping.")
            time.sleep(1.1)
            continue

        doc = comicvine_volume_to_doc(volume, title_override=name)

        # Always supplement with Wikipedia (Comic Vine descriptions are short/HTML-heavy)
        wiki = get_wikipedia_plot(name, disambiguation_hint="graphic novel comic book")
        if wiki and len(wiki) > 100:
            doc["wiki_plot"] = wiki
        elif not doc["overview"]:
            doc["wiki_plot"] = f"A celebrated Western comic work: {name}."

        dataset.append(doc)
        print(f"    [Comic Vine] OK: {doc['title']} ({doc['release_year']}) — plot: {len(doc['wiki_plot'])} chars")
        time.sleep(1.1)  # Comic Vine: 1 req/sec hard minimum

    return dataset


# ─────────────────────────────────────────────────────────────────────────────
# DEDUPLICATION — cross-source title-based dedup
# ─────────────────────────────────────────────────────────────────────────────

def deduplicate_by_title(datasets: list[list]) -> list:
    """
    Merge multiple source datasets and deduplicate by normalized title.
    Prefers documents with longer wiki_plot (more content).
    """
    merged: dict[str, dict] = {}

    for dataset in datasets:
        for doc in dataset:
            title_key = doc["title"].lower().strip()
            if title_key not in merged:
                merged[title_key] = doc
            else:
                # Keep the version with longer plot text
                existing_len = len(merged[title_key].get("wiki_plot", ""))
                new_len = len(doc.get("wiki_plot", ""))
                if new_len > existing_len:
                    merged[title_key] = doc

    result = list(merged.values())
    print(f"[Dedup] Final unique comic count: {len(result)}")
    return result


# ─────────────────────────────────────────────────────────────────────────────
# MAIN ENTRY POINT
# ─────────────────────────────────────────────────────────────────────────────

def build_comics_dataset(
    source: str = "all",
    jikan_pages: int = 4,
    anilist_pages: int = 4,
    include_comicvine: bool = True,
) -> list:
    """
    Master function — fetch comics from all configured sources and merge.

    Args:
        source: 'all', 'jikan', 'anilist', or 'comicvine'
        jikan_pages: number of Jikan pages (25 manga/page)
        anilist_pages: number of AniList pages (50 manga/page)
        include_comicvine: whether to include Comic Vine (requires API key)

    Returns:
        List of deduplicated comic documents ready for enrich.py + index.py
    """
    datasets = []

    if source in ("all", "jikan"):
        print("\n" + "="*60)
        print("SOURCE 1: JIKAN (MyAnimeList)")
        print("="*60)
        jikan_data = build_jikan_dataset(pages=jikan_pages)
        print(f"[Jikan] Collected {len(jikan_data)} manga documents.")
        datasets.append(jikan_data)

    if source in ("all", "anilist"):
        print("\n" + "="*60)
        print("SOURCE 2: ANILIST GRAPHQL")
        print("="*60)
        anilist_data = build_anilist_dataset(pages=anilist_pages)
        print(f"[AniList] Collected {len(anilist_data)} manga documents.")
        datasets.append(anilist_data)

    if source in ("all", "comicvine") and include_comicvine:
        print("\n" + "="*60)
        print("SOURCE 3: COMIC VINE (Western Comics)")
        print("="*60)
        cv_data = build_comicvine_dataset()
        print(f"[Comic Vine] Collected {len(cv_data)} Western comic documents.")
        datasets.append(cv_data)

    if not datasets:
        print("[ERROR] No source specified or all sources empty.")
        return []

    # Merge and deduplicate
    print("\n" + "="*60)
    print("MERGING & DEDUPLICATING")
    print("="*60)
    final = deduplicate_by_title(datasets)
    print(f"\n✓ Comics dataset ready: {len(final)} unique documents (type='comic')")

    return final


if __name__ == "__main__":
    import sys
    source = "all"
    if len(sys.argv) > 2 and sys.argv[1] == "--source":
        source = sys.argv[2]

    print(f"\nSceneMind Comics Fetch Pipeline")
    print(f"Source filter: '{source}'")
    print(f"Comic Vine API key: {'SET ✓' if COMIC_VINE_API_KEY else 'NOT SET — Western comics will be skipped'}\n")

    if "--run" in sys.argv:
        dataset = build_comics_dataset(source=source, jikan_pages=4, anilist_pages=4)
        print(f"\n{'='*60}")
        print(f"RESULT: {len(dataset)} comics fetched.")
        print(f"Run pipeline/index.py --comics to embed and upload to MongoDB.")
    else:
        # Dry run: fetch just 1 page from each source
        print("DRY RUN: Fetching 1 page from each source to verify connectivity...")
        print("(Add --run flag to fetch full dataset)\n")
        dataset = build_comics_dataset(source=source, jikan_pages=1, anilist_pages=1, include_comicvine=False)
        print(f"\nDry run result: {len(dataset)} comics fetched successfully.")
        if dataset:
            sample = dataset[0]
            print(f"\nSample document:")
            print(f"  Title:      {sample['title']}")
            print(f"  Source:     {sample['source']}")
            print(f"  Year:       {sample['release_year']}")
            print(f"  Score:      {sample['vote_average']}")
            print(f"  Plot chars: {len(sample['wiki_plot'])}")
            print(f"  Genres:     {sample['genres'][:3]}")
