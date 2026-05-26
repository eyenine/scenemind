"use client";

import React, { useState, useEffect, useCallback, useRef } from "react";
import {
  Search,
  Brain,
  Sparkles,
  Film,
  BookOpen,
  Plus,
  X,
  Loader2,
  AlertCircle,
  Award,
  BookMarked,
} from "lucide-react";

// API Base URL
const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

// ── Cinema Search ──────────────────────────────────────────────────────────
const CINEMA_PILLS = [
  "Slow moral decay",
  "Institutional power & quiet resistance",
  "High stakes friendship under pressure",
  "Existential dread & cosmic isolation",
  "Bittersweet redemption arcs",
  "Machiavellian antiheroes",
];

const CINEMA_PLACEHOLDERS = [
  "movies where the protagonist slowly loses their moral compass...",
  "episodes about quiet resistance against absolute power...",
  "films where intense friendship fractures under extreme pressure...",
  "stories about existential isolation in vast, empty spaces...",
  "narratives of bittersweet redemption and second chances...",
];

// ── Comics & Manga Mood Compass ────────────────────────────────────────────
const MOOD_CHIPS = {
  emotion: [
    { label: "Melancholy", emoji: "🌧" },
    { label: "Euphoria", emoji: "✨" },
    { label: "Rage", emoji: "🔥" },
    { label: "Tenderness", emoji: "🌸" },
    { label: "Existential Dread", emoji: "🌑" },
    { label: "Wonder", emoji: "🌌" },
    { label: "Nostalgia", emoji: "📼" },
    { label: "Anxiety", emoji: "🌀" },
    { label: "Quiet Grief", emoji: "🕯" },
    { label: "Hopeful Longing", emoji: "🌅" },
  ],
  weather: [
    { label: "Rainy Day", emoji: "🌧" },
    { label: "Stormy Night", emoji: "⛈" },
    { label: "Golden Autumn", emoji: "🍂" },
    { label: "Winter Silence", emoji: "❄️" },
    { label: "Blazing Summer", emoji: "☀️" },
    { label: "Foggy Morning", emoji: "🌫" },
    { label: "Quiet Dawn", emoji: "🌄" },
    { label: "Spring Rain", emoji: "🌱" },
  ],
  vibe: [
    { label: "Slow Burn", emoji: "🕯" },
    { label: "Adrenaline Rush", emoji: "⚡" },
    { label: "Cozy & Gentle", emoji: "☕" },
    { label: "Surreal & Dreamlike", emoji: "🌀" },
    { label: "Dark & Gritty", emoji: "🖤" },
    { label: "Bittersweet", emoji: "🍋" },
    { label: "Philosophical", emoji: "📖" },
    { label: "Epic & Vast", emoji: "🏔" },
  ],
  genre: [
    { label: "Shonen", emoji: "⚔️" },
    { label: "Seinen", emoji: "🧠" },
    { label: "Josei", emoji: "🌷" },
    { label: "Shojo", emoji: "💫" },
    { label: "Graphic Novel", emoji: "📚" },
    { label: "Western Comic", emoji: "🦸" },
    { label: "Manhwa", emoji: "🇰🇷" },
    { label: "Webtoon", emoji: "📱" },
  ],
};

const MOOD_SECTION_META: Record<string, { label: string; icon: string }> = {
  emotion: { label: "Emotion", icon: "🎭" },
  weather: { label: "Weather & Setting", icon: "🌤" },
  vibe: { label: "Story Vibe", icon: "🧠" },
  genre: { label: "Genre Lens", icon: "📚" },
};

// ── Helpers ────────────────────────────────────────────────────────────────
function ScoreBar({ score }: { score: number }) {
  const pct = Math.round((score || 0.75) * 100);
  return (
    <span
      className="text-xs font-semibold px-2 py-0.5 rounded-md"
      style={{
        background: "rgba(139,105,20,0.12)",
        color: "var(--sepia)",
        border: "1px solid rgba(139,105,20,0.2)",
      }}
    >
      {pct}% Match
    </span>
  );
}

// ── Main Component ─────────────────────────────────────────────────────────
export default function Home() {
  const [activeTab, setActiveTab] = useState<"search" | "compare" | "taste" | "comic">("search");

  // Cinema Search
  const [searchQuery, setSearchQuery] = useState("");
  const [searchResults, setSearchResults] = useState<any[]>([]);
  const [isSearching, setIsSearching] = useState(false);
  const [searchError, setSearchError] = useState("");

  // Character Compare
  const [char1, setChar1] = useState("Walter White");
  const [char2, setChar2] = useState("Light Yagami");
  const [compareResult, setCompareResult] = useState("");
  const [isComparing, setIsComparing] = useState(false);
  const [compareError, setCompareError] = useState("");

  // Taste Profiler
  const [tasteInput, setTasteInput] = useState("");
  const [lovedTitles, setLovedTitles] = useState<string[]>(["Breaking Bad", "The Dark Knight", "Inception"]);
  const [tasteProfile, setTasteProfile] = useState<any>(null);
  const [isProfiling, setIsProfiling] = useState(false);
  const [profileError, setProfileError] = useState("");

  // Comics & Manga
  const [comicQuery, setComicQuery] = useState("");
  const [selectedMoods, setSelectedMoods] = useState<string[]>([]);
  const [comicResults, setComicResults] = useState<any[]>([]);
  const [isComicSearching, setIsComicSearching] = useState(false);
  const [comicError, setComicError] = useState("");
  const comicDebounceRef = useRef<any>(null);

  // Typewriter effect
  const [placeholderText, setPlaceholderText] = useState("");
  const [placeholderIndex, setPlaceholderIndex] = useState(0);
  const [charIndex, setCharIndex] = useState(0);
  const [isDeleting, setIsDeleting] = useState(false);

  useEffect(() => {
    const currentText = CINEMA_PLACEHOLDERS[placeholderIndex];
    let timer: any;
    if (isDeleting) {
      timer = setTimeout(() => {
        setPlaceholderText(currentText.substring(0, charIndex - 1));
        setCharIndex((c) => c - 1);
      }, 30);
    } else {
      timer = setTimeout(() => {
        setPlaceholderText(currentText.substring(0, charIndex + 1));
        setCharIndex((c) => c + 1);
      }, 70);
    }
    if (!isDeleting && charIndex === currentText.length) {
      timer = setTimeout(() => setIsDeleting(true), 2500);
    } else if (isDeleting && charIndex === 0) {
      setIsDeleting(false);
      setPlaceholderIndex((i) => (i + 1) % CINEMA_PLACEHOLDERS.length);
    }
    return () => clearTimeout(timer);
  }, [charIndex, isDeleting, placeholderIndex]);

  // ── Handlers ──────────────────────────────────────────────────────────────

  const handleSearch = async (query: string) => {
    if (!query.trim()) return;
    setIsSearching(true);
    setSearchError("");
    setSearchResults([]);
    try {
      const res = await fetch(`${API_URL}/search`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query, filter_type: "movie" }),
      });
      if (!res.ok) throw new Error("The backend server is offline or returning errors.");
      const data = await res.json();
      setSearchResults(data.results || []);
    } catch (err: any) {
      setSearchError(err.message || "Failed to complete vector search.");
    } finally {
      setIsSearching(false);
    }
  };

  const handleCompare = async () => {
    if (!char1.trim() || !char2.trim()) return;
    setIsComparing(true);
    setCompareError("");
    setCompareResult("");
    try {
      const res = await fetch(`${API_URL}/characters/compare`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ char1, char2 }),
      });
      if (!res.ok) throw new Error("Unable to execute deep psychological analysis.");
      const data = await res.json();
      setCompareResult(data.analysis || "");
    } catch (err: any) {
      setCompareError(err.message || "Failed to complete comparison.");
    } finally {
      setIsComparing(false);
    }
  };

  const addLovedTitle = () => {
    if (tasteInput.trim() && !lovedTitles.includes(tasteInput.trim())) {
      setLovedTitles([...lovedTitles, tasteInput.trim()]);
      setTasteInput("");
    }
  };

  const removeLovedTitle = (index: number) => {
    setLovedTitles(lovedTitles.filter((_, i) => i !== index));
  };

  const generateTasteProfile = async () => {
    if (lovedTitles.length === 0) return;
    setIsProfiling(true);
    setProfileError("");
    setTasteProfile(null);
    try {
      const res = await fetch(`${API_URL}/taste`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ titles: lovedTitles }),
      });
      if (!res.ok) throw new Error("Unable to synthesize taste profile.");
      const data = await res.json();
      setTasteProfile(data.profile || null);
    } catch (err: any) {
      setProfileError(err.message || "Failed to build taste profile.");
    } finally {
      setIsProfiling(false);
    }
  };

  const handleComicSearch = useCallback(async (query: string) => {
    if (!query.trim()) return;
    setIsComicSearching(true);
    setComicError("");
    setComicResults([]);
    try {
      const res = await fetch(`${API_URL}/comics/search`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query }),
      });
      if (!res.ok) throw new Error("The backend server is offline or returning errors.");
      const data = await res.json();
      setComicResults(data.results || []);
    } catch (err: any) {
      setComicError(err.message || "Failed to complete comic mood search.");
    } finally {
      setIsComicSearching(false);
    }
  }, []);

  const toggleMoodChip = (label: string) => {
    setSelectedMoods((prev) => {
      const next = prev.includes(label) ? prev.filter((m) => m !== label) : [...prev, label];
      // Auto-search with debounce
      if (comicDebounceRef.current) clearTimeout(comicDebounceRef.current);
      if (next.length > 0) {
        comicDebounceRef.current = setTimeout(() => {
          handleComicSearch(next.join(", "));
        }, 450);
      }
      return next;
    });
  };

  const composedComicQuery = selectedMoods.length > 0 ? selectedMoods.join(", ") : comicQuery;

  const selectCinemaPill = (pill: string) => {
    setSearchQuery(pill);
    handleSearch(pill);
  };

  // ── Render ────────────────────────────────────────────────────────────────
  return (
    <div className="min-h-screen flex flex-col" style={{ background: "var(--parchment)" }}>

      {/* ── Header ──────────────────────────────────────────────────────── */}
      <header className="site-header sticky top-0 z-40">
        <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between gap-4">
          {/* Logo */}
          <div className="flex items-center gap-3 flex-shrink-0">
            <Film className="w-8 h-8" style={{ color: "var(--sepia)" }} />
            <div>
              <h1
                className="font-serif-display text-2xl font-bold tracking-wide"
                style={{ color: "var(--espresso)", lineHeight: 1.1 }}
              >
                SceneMind
              </h1>
              <p className="text-xs" style={{ color: "var(--espresso-muted)" }}>
                Emotional Semantic Discovery
              </p>
            </div>
          </div>

          {/* Nav */}
          <nav className="flex items-center gap-2 md:gap-3 flex-wrap justify-end">
            <button
              onClick={() => setActiveTab("search")}
              className={`nav-link ${activeTab === "search" ? "active" : ""}`}
            >
              <Search className="w-4 h-4 flex-shrink-0" />
              <span className="hidden sm:inline">Cinema</span>
            </button>

            <button
              onClick={() => setActiveTab("comic")}
              className={`nav-link ${activeTab === "comic" ? "active" : ""}`}
            >
              <BookMarked className="w-4 h-4 flex-shrink-0" />
              <span className="hidden sm:inline">Comics & Manga</span>
            </button>

            <button
              onClick={() => setActiveTab("compare")}
              className={`nav-link ${activeTab === "compare" ? "active" : ""}`}
            >
              <Brain className="w-4 h-4 flex-shrink-0" />
              <span className="hidden sm:inline">Psychology</span>
            </button>

            <button
              onClick={() => setActiveTab("taste")}
              className={`nav-link ${activeTab === "taste" ? "active" : ""}`}
            >
              <Sparkles className="w-4 h-4 flex-shrink-0" />
              <span className="hidden sm:inline">Taste Profile</span>
            </button>
          </nav>
        </div>
      </header>

      {/* ── Main ────────────────────────────────────────────────────────── */}
      <main className="flex-1 max-w-7xl w-full mx-auto px-6 py-12">

        {/* ════════════════════════════════════════════════════════════════
            TAB 1 — CINEMA SEMANTIC SEARCH
            ════════════════════════════════════════════════════════════════ */}
        {activeTab === "search" && (
          <div className="flex flex-col items-center">
            {/* Hero */}
            <div className="relative text-center max-w-2xl mb-12 w-full">
              <div className="hero-glow" />
              <div className="relative z-10">
                <h2
                  className="font-serif-display text-4xl md:text-5xl font-bold mb-5"
                  style={{ color: "var(--espresso)", letterSpacing: "-0.01em", lineHeight: 1.15 }}
                >
                  Narrative & Emotional<br />Semantic Search
                </h2>
                <p
                  className="text-sm md:text-base leading-7"
                  style={{ color: "var(--espresso-muted)" }}
                >
                  Describe how a story made you feel, or the kind of moral struggle you want to explore.
                  Our AI vector engine finds the films that match your inner world.
                </p>
              </div>
            </div>

            {/* Search bar */}
            <div className="w-full max-w-3xl mb-8">
              <form
                onSubmit={(e) => { e.preventDefault(); handleSearch(searchQuery); }}
                className="relative"
              >
                <div className="absolute left-6 top-1/2 -translate-y-1/2 z-10">
                  <Search className="w-5 h-5" style={{ color: "var(--espresso-muted)" }} />
                </div>
                <input
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder={placeholderText}
                  className="search-input"
                />
                <button type="submit" disabled={isSearching} className="discovery-btn">
                  {isSearching ? <Loader2 className="w-5 h-5 animate-spin" /> : "Discover"}
                </button>
              </form>
            </div>

            {/* Suggestion pills */}
            <div className="w-full max-w-3xl flex flex-wrap justify-center gap-3 mb-12">
              <span className="text-xs font-semibold self-center mr-1" style={{ color: "var(--espresso-muted)" }}>
                Try:
              </span>
              {CINEMA_PILLS.map((pill, idx) => (
                <button key={idx} onClick={() => selectCinemaPill(pill)} className="suggestion-chip">
                  {pill}
                </button>
              ))}
            </div>

            {/* Error */}
            {searchError && <ErrorBox message={searchError} title="Discovery Interrupted" />}

            {/* Loading */}
            {isSearching && <LoadingSpinner label="Reasoning thematic pathways..." />}

            {/* Results */}
            {!isSearching && searchResults.length > 0 && (
              <div className="w-full max-w-6xl">
                <h3
                  className="font-serif-display text-xl font-bold mb-6"
                  style={{ color: "var(--espresso-mid)" }}
                >
                  Semantically Matched Results ({searchResults.length})
                </h3>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                  {searchResults.map((result, idx) => (
                    <CinemaResultCard key={idx} result={result} />
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {/* ════════════════════════════════════════════════════════════════
            TAB 2 — COMICS & MANGA MOOD SEARCH
            ════════════════════════════════════════════════════════════════ */}
        {activeTab === "comic" && (
          <div className="flex flex-col items-center">
            {/* Hero */}
            <div className="relative text-center max-w-2xl mb-10 w-full">
              <div className="hero-glow" />
              <div className="relative z-10">
                <h2
                  className="font-serif-display text-4xl md:text-5xl font-bold mb-5"
                  style={{ color: "var(--espresso)", letterSpacing: "-0.01em", lineHeight: 1.15 }}
                >
                  Comics & Manga<br />Mood Discovery
                </h2>
                <p
                  className="text-sm md:text-base leading-7"
                  style={{ color: "var(--espresso-muted)" }}
                >
                  Tell us how you feel, what weather surrounds you, or what kind of story calls to you.
                  Select moods below or type freely — our AI finds the comic that fits your soul right now.
                </p>
              </div>
            </div>

            {/* Free-text search */}
            <div className="w-full max-w-3xl mb-8">
              <form
                onSubmit={(e) => { e.preventDefault(); handleComicSearch(composedComicQuery); }}
                className="relative"
              >
                <div className="absolute left-6 top-1/2 -translate-y-1/2 z-10">
                  <BookOpen className="w-5 h-5" style={{ color: "var(--espresso-muted)" }} />
                </div>
                <input
                  type="text"
                  value={comicQuery}
                  onChange={(e) => { setComicQuery(e.target.value); setSelectedMoods([]); }}
                  placeholder="rainy evening melancholy with quiet wonder..."
                  className="search-input"
                />
                <button type="submit" disabled={isComicSearching} className="discovery-btn">
                  {isComicSearching ? <Loader2 className="w-5 h-5 animate-spin" /> : "Discover"}
                </button>
              </form>
            </div>

            {/* Mood Compass */}
            <div className="w-full max-w-3xl mb-10">
              <div
                className="academia-card p-6"
                style={{ borderRadius: "20px" }}
              >
                <p
                  className="font-serif-display text-sm font-bold mb-5 text-center"
                  style={{ color: "var(--espresso-muted)", letterSpacing: "0.05em" }}
                >
                  ✦ Mood Compass — select one or more ✦
                </p>

                {(Object.keys(MOOD_CHIPS) as Array<keyof typeof MOOD_CHIPS>).map((section) => (
                  <div key={section} className="mood-compass-section">
                    <p className="mood-section-label">
                      <span>{MOOD_SECTION_META[section].icon}</span>
                      {MOOD_SECTION_META[section].label}
                    </p>
                    <div className="flex flex-wrap gap-2">
                      {MOOD_CHIPS[section].map(({ label, emoji }) => (
                        <button
                          key={label}
                          onClick={() => toggleMoodChip(label)}
                          className={`mood-chip ${selectedMoods.includes(label) ? "selected" : ""}`}
                        >
                          {emoji} {label}
                        </button>
                      ))}
                    </div>
                  </div>
                ))}

                {selectedMoods.length > 0 && (
                  <div className="mt-4 pt-4" style={{ borderTop: "1px solid var(--parchment-deep)" }}>
                    <p className="text-xs" style={{ color: "var(--espresso-muted)" }}>
                      <span className="font-semibold" style={{ color: "var(--sepia)" }}>Active mood query: </span>
                      {selectedMoods.join(" · ")}
                    </p>
                  </div>
                )}
              </div>
            </div>

            {/* Error */}
            {comicError && <ErrorBox message={comicError} title="Discovery Interrupted" />}

            {/* Loading */}
            {isComicSearching && <LoadingSpinner label="Matching your mood to the perfect story..." />}

            {/* Results */}
            {!isComicSearching && comicResults.length > 0 && (
              <div className="w-full max-w-4xl">
                <h3
                  className="font-serif-display text-xl font-bold mb-6"
                  style={{ color: "var(--espresso-mid)" }}
                >
                  Comics Matched to Your Mood ({comicResults.length})
                </h3>
                <div className="flex flex-col gap-5">
                  {comicResults.map((result, idx) => (
                    <ComicResultCard key={idx} result={result} />
                  ))}
                </div>
              </div>
            )}

            {/* Empty state */}
            {!isComicSearching && comicResults.length === 0 && !comicError && (
              <div className="text-center py-16 opacity-60">
                <BookMarked className="w-16 h-16 mx-auto mb-4" style={{ color: "var(--sepia-light)" }} />
                <p className="font-serif-display text-lg font-semibold" style={{ color: "var(--espresso-mid)" }}>
                  Select a mood or type a feeling above
                </p>
                <p className="text-sm mt-2" style={{ color: "var(--espresso-muted)" }}>
                  Our AI will find comics and manga that resonate with you right now.
                </p>
              </div>
            )}
          </div>
        )}

        {/* ════════════════════════════════════════════════════════════════
            TAB 3 — CHARACTER PSYCHOLOGICAL COMPARE
            ════════════════════════════════════════════════════════════════ */}
        {activeTab === "compare" && (
          <div className="flex flex-col items-center">
            <div className="text-center max-w-2xl mb-12">
              <h2
                className="font-serif-display text-4xl md:text-5xl font-bold mb-5"
                style={{ color: "var(--espresso)", letterSpacing: "-0.01em" }}
              >
                Psychoanalytic<br />Character Compare
              </h2>
              <p className="text-sm md:text-base leading-7" style={{ color: "var(--espresso-muted)" }}>
                Compare two fictional characters side-by-side. Our AI compiles worldview,
                moral framework, manipulation structures, and tragic downfalls.
              </p>
            </div>

            <div
              className="academia-card w-full max-w-3xl p-8 mb-10"
              style={{ borderRadius: "24px" }}
            >
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-6">
                <div>
                  <label className="block text-xs font-bold uppercase tracking-wider mb-2" style={{ color: "var(--espresso-muted)" }}>
                    Character A
                  </label>
                  <input
                    type="text"
                    value={char1}
                    onChange={(e) => setChar1(e.target.value)}
                    placeholder="e.g. Walter White"
                    className="academia-input"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold uppercase tracking-wider mb-2" style={{ color: "var(--espresso-muted)" }}>
                    Character B
                  </label>
                  <input
                    type="text"
                    value={char2}
                    onChange={(e) => setChar2(e.target.value)}
                    placeholder="e.g. Light Yagami"
                    className="academia-input"
                  />
                </div>
              </div>

              <button onClick={handleCompare} disabled={isComparing} className="academia-btn-primary">
                {isComparing ? (
                  <><Loader2 className="w-5 h-5 animate-spin" /> Assembling Psychoanalytic Chart...</>
                ) : (
                  <><Brain className="w-5 h-5" /> Compare Worldview &amp; Motivations</>
                )}
              </button>
            </div>

            {compareError && <ErrorBox message={compareError} title="Analysis Interrupted" />}
            {isComparing && <LoadingSpinner label="Mapping mental systems and justifications..." />}

            {!isComparing && compareResult && (
              <div
                className="academia-card w-full max-w-3xl p-8"
                style={{ borderRadius: "24px" }}
              >
                <div
                  className="flex items-center gap-3 mb-6 pb-5"
                  style={{ borderBottom: "1px solid var(--parchment-deep)" }}
                >
                  <Award className="w-6 h-6" style={{ color: "var(--sepia)" }} />
                  <h3 className="font-serif-display text-xl font-bold" style={{ color: "var(--espresso)" }}>
                    {char1} vs {char2}
                  </h3>
                </div>
                <div
                  className="text-sm whitespace-pre-wrap leading-relaxed space-y-4"
                  style={{ color: "var(--espresso-mid)" }}
                >
                  {compareResult}
                </div>
              </div>
            )}
          </div>
        )}

        {/* ════════════════════════════════════════════════════════════════
            TAB 4 — NARRATIVE TASTE PROFILER
            ════════════════════════════════════════════════════════════════ */}
        {activeTab === "taste" && (
          <div className="flex flex-col items-center">
            <div className="text-center max-w-2xl mb-12">
              <h2
                className="font-serif-display text-4xl md:text-5xl font-bold mb-5"
                style={{ color: "var(--espresso)", letterSpacing: "-0.01em" }}
              >
                Subconscious<br />Taste Profiler
              </h2>
              <p className="text-sm md:text-base leading-7" style={{ color: "var(--espresso-muted)" }}>
                Add films, series, or titles you loved. SceneMind analyzes the hidden narrative
                threads to compile your subconscious psychological media portrait.
              </p>
            </div>

            <div
              className="academia-card w-full max-w-3xl p-8 mb-10"
              style={{ borderRadius: "24px" }}
            >
              <div className="mb-6">
                <label className="block text-xs font-bold uppercase tracking-wider mb-2" style={{ color: "var(--espresso-muted)" }}>
                  Add Watched &amp; Loved Titles
                </label>
                <div className="flex gap-3">
                  <input
                    type="text"
                    value={tasteInput}
                    onChange={(e) => setTasteInput(e.target.value)}
                    onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); addLovedTitle(); } }}
                    placeholder="Type a movie, anime, or series title..."
                    className="academia-input flex-1"
                  />
                  <button
                    onClick={addLovedTitle}
                    style={{
                      height: "48px",
                      width: "48px",
                      borderRadius: "12px",
                      background: "var(--card-bg)",
                      border: "1.5px solid var(--parchment-deep)",
                      color: "var(--sepia)",
                      cursor: "pointer",
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "center",
                      transition: "background 0.15s",
                    }}
                  >
                    <Plus className="w-5 h-5" />
                  </button>
                </div>
              </div>

              <div className="flex flex-wrap gap-2 mb-8">
                {lovedTitles.map((title, idx) => (
                  <span
                    key={idx}
                    className="flex items-center gap-1.5 text-xs font-semibold px-3 py-1.5 rounded-full"
                    style={{
                      background: "rgba(139,105,20,0.1)",
                      border: "1px solid rgba(139,105,20,0.22)",
                      color: "var(--sepia)",
                    }}
                  >
                    {title}
                    <button onClick={() => removeLovedTitle(idx)} style={{ color: "inherit", cursor: "pointer" }}>
                      <X className="w-3.5 h-3.5" />
                    </button>
                  </span>
                ))}
                {lovedTitles.length === 0 && (
                  <span className="text-xs italic" style={{ color: "var(--espresso-muted)" }}>
                    No titles added yet. Type above!
                  </span>
                )}
              </div>

              <button
                onClick={generateTasteProfile}
                disabled={isProfiling || lovedTitles.length === 0}
                className="academia-btn-primary"
              >
                {isProfiling ? (
                  <><Loader2 className="w-5 h-5 animate-spin" /> Decrypting Subconscious Taste...</>
                ) : (
                  <><Sparkles className="w-5 h-5" /> Generate My Taste Portrait</>
                )}
              </button>
            </div>

            {profileError && <ErrorBox message={profileError} title="Analysis Interrupted" />}
            {isProfiling && <LoadingSpinner label="Mapping recurring motifs and psychological mirrors..." />}

            {!isProfiling && tasteProfile && (
              <div
                className="academia-card w-full max-w-3xl p-8"
                style={{ borderRadius: "24px" }}
              >
                <div
                  className="flex items-center gap-3 mb-8 pb-5"
                  style={{ borderBottom: "1px solid var(--parchment-deep)" }}
                >
                  <Award className="w-6 h-6" style={{ color: "var(--sepia)" }} />
                  <h3 className="font-serif-display text-xl font-bold" style={{ color: "var(--espresso)" }}>
                    Your Media Taste Portrait
                  </h3>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-8">
                  <div className="space-y-5">
                    <div>
                      <h4 className="text-xs font-bold uppercase tracking-wider mb-2" style={{ color: "var(--espresso-muted)" }}>Core Thematic Preferences</h4>
                      <div className="flex flex-wrap gap-1.5">
                        {tasteProfile.core_themes?.map((t: string, idx: number) => (
                          <span key={idx} className="emotion-tag">{t}</span>
                        ))}
                      </div>
                    </div>
                    <div>
                      <h4 className="text-xs font-bold uppercase tracking-wider mb-1" style={{ color: "var(--espresso-muted)" }}>Preferred Narrative Pacing</h4>
                      <p className="text-sm font-semibold font-serif-display" style={{ color: "var(--sepia)" }}>{tasteProfile.narrative_style}</p>
                    </div>
                  </div>
                  <div className="space-y-5">
                    <div>
                      <h4 className="text-xs font-bold uppercase tracking-wider mb-1" style={{ color: "var(--espresso-muted)" }}>Preferred Protagonist Types</h4>
                      <p className="text-sm font-semibold" style={{ color: "var(--espresso)" }}>{tasteProfile.character_preference || tasteProfile.protagonist_preference}</p>
                    </div>
                    <div>
                      <h4 className="text-xs font-bold uppercase tracking-wider mb-1" style={{ color: "var(--espresso-muted)" }}>Preferred Atmosphere &amp; Tone</h4>
                      <p className="text-sm font-semibold" style={{ color: "var(--espresso-mid)" }}>{tasteProfile.preferred_tone}</p>
                    </div>
                  </div>
                </div>

                <div
                  className="p-6 rounded-2xl"
                  style={{ background: "rgba(139,105,20,0.07)", border: "1px solid rgba(139,105,20,0.14)" }}
                >
                  <h4
                    className="text-xs font-bold uppercase tracking-wider mb-3 flex items-center gap-2"
                    style={{ color: "var(--sepia)" }}
                  >
                    <Brain className="w-4 h-4" /> Subconscious Narrative Desire
                  </h4>
                  <p className="text-sm italic leading-relaxed" style={{ color: "var(--espresso-mid)" }}>
                    "{tasteProfile.psychological_insight || tasteProfile.insight}"
                  </p>
                </div>
              </div>
            )}
          </div>
        )}
      </main>

      {/* ── Footer ────────────────────────────────────────────────────── */}
      <footer
        className="py-8 text-center text-xs"
        style={{
          background: "var(--parchment-dark)",
          borderTop: "1px solid var(--parchment-deep)",
          color: "var(--espresso-muted)",
        }}
      >
        <p>© 2026 SceneMind Discovery. Built for the Google Cloud Rapid Agent Hackathon.</p>
      </footer>
    </div>
  );
}

// ── Sub-components ─────────────────────────────────────────────────────────

function ErrorBox({ message, title }: { message: string; title: string }) {
  return (
    <div
      className="w-full max-w-3xl flex items-center gap-3 p-4 rounded-xl mb-8"
      style={{
        border: "1px solid rgba(180,60,40,0.25)",
        background: "rgba(180,60,40,0.06)",
        color: "#9b2c2c",
      }}
    >
      <AlertCircle className="w-6 h-6 flex-shrink-0" />
      <div>
        <p className="text-sm font-semibold">{title}</p>
        <p className="text-xs mt-1" style={{ opacity: 0.8 }}>{message}</p>
      </div>
    </div>
  );
}

function LoadingSpinner({ label }: { label: string }) {
  return (
    <div className="flex flex-col items-center gap-4 py-20">
      <Loader2 className="w-12 h-12 animate-spin" style={{ color: "var(--sepia)" }} />
      <p
        className="text-sm font-serif-display animate-pulse"
        style={{ color: "var(--sepia)", opacity: 0.8 }}
      >
        {label}
      </p>
    </div>
  );
}

function CinemaResultCard({ result }: { result: any }) {
  return (
    <div className="academia-card flex flex-col md:flex-row overflow-hidden">
      {/* Poster */}
      <div
        className="relative h-64 md:h-auto w-full md:w-44 flex-shrink-0"
        style={{ background: "var(--parchment-dark)" }}
      >
        {result.poster_path ? (
          <img
            src={`https://image.tmdb.org/t/p/w300${result.poster_path}`}
            alt={result.title}
            className="w-full h-full object-cover"
          />
        ) : (
          <div
            className="w-full h-full flex flex-col justify-center items-center p-4 text-center"
            style={{ background: "linear-gradient(160deg, var(--parchment-dark) 0%, var(--parchment-deep) 100%)" }}
          >
            <Film className="w-8 h-8 mb-2" style={{ color: "var(--sepia-light)" }} />
            <span className="text-xs font-bold leading-tight" style={{ color: "var(--espresso-mid)" }}>
              {result.title}
            </span>
          </div>
        )}
      </div>

      {/* Content */}
      <div className="p-6 flex flex-col justify-between flex-1">
        <div>
          <div className="flex items-start justify-between gap-4 mb-2">
            <h4 className="font-serif-display text-lg font-bold leading-snug" style={{ color: "var(--espresso)" }}>
              {result.title}
            </h4>
            {result.release_year && (
              <span
                className="text-xs font-semibold px-2 py-0.5 rounded-full flex-shrink-0"
                style={{ background: "var(--parchment-deep)", color: "var(--espresso-muted)" }}
              >
                {result.release_year}
              </span>
            )}
          </div>

          <div className="flex items-center gap-3 mb-4">
            {result.vote_average > 0 && (
              <span className="text-xs font-bold" style={{ color: "#b45309" }}>
                ★ {result.vote_average.toFixed(1)}
              </span>
            )}
            <ScoreBar score={result.score || result.reason_score} />
          </div>

          {result.reason && (
            <div className="reason-block">
              <span className="reason-block-label">Narrative Connection</span>
              "{result.reason}"
            </div>
          )}

          <p className="text-xs line-clamp-3 mb-4" style={{ color: "var(--espresso-muted)", lineHeight: 1.6 }}>
            {result.wiki_plot || result.overview}
          </p>
        </div>

        {result.emotional_themes?.length > 0 && (
          <div className="flex flex-wrap gap-1.5 pt-2">
            {result.emotional_themes.slice(0, 3).map((tag: string, idx: number) => (
              <span key={idx} className="emotion-tag">{tag}</span>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

function ComicResultCard({ result }: { result: any }) {
  return (
    <div className="academia-card comic-result-card">
      {/* Cover */}
      <div className="comic-cover">
        {result.poster_path ? (
          <img
            src={result.poster_path.startsWith("http") ? result.poster_path : `https://image.tmdb.org/t/p/w300${result.poster_path}`}
            alt={result.title}
          />
        ) : (
          <div className="comic-cover-placeholder">
            <BookOpen className="w-8 h-8" style={{ color: "var(--sepia-light)" }} />
            <span className="text-xs font-bold text-center leading-tight" style={{ color: "var(--espresso-mid)" }}>
              {result.title}
            </span>
          </div>
        )}
        <span className="comic-genre-badge">
          {result.type === "comic" ? "Comic" : "Manga"}
        </span>
      </div>

      {/* Info */}
      <div className="comic-info">
        <div>
          <div className="flex items-start justify-between gap-3 mb-1">
            <h4 className="font-serif-display text-base font-bold leading-snug" style={{ color: "var(--espresso)" }}>
              {result.title}
            </h4>
            {result.release_year && (
              <span
                className="text-xs font-semibold px-2 py-0.5 rounded-full flex-shrink-0"
                style={{ background: "var(--parchment-deep)", color: "var(--espresso-muted)" }}
              >
                {result.release_year}
              </span>
            )}
          </div>
          <ScoreBar score={result.score || result.reason_score} />
          {result.reason && (
            <div className="mood-match-reason mt-2">"{result.reason}"</div>
          )}
        </div>

        {result.emotional_themes?.length > 0 && (
          <div className="flex flex-wrap gap-1.5 pt-1">
            {result.emotional_themes.slice(0, 4).map((tag: string, idx: number) => (
              <span key={idx} className="emotion-tag">{tag}</span>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
