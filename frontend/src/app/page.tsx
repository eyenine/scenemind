"use client";

import React, { useState, useEffect } from "react";
import Image from "next/image";
import { 
  Search, 
  Users, 
  Compass, 
  Sparkles, 
  Film, 
  BookOpen, 
  Brain, 
  HelpCircle, 
  Plus, 
  X, 
  Loader2, 
  ChevronRight, 
  AlertCircle,
  ThumbsUp,
  Award
} from "lucide-react";

// API Base URL (adjust for production)
const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8080";

const EXAMPLE_PILLS = [
  "Slow moral decay",
  "Institutional power & quiet resistance",
  "High stakes friendship under pressure",
  "Existential dread & cosmic isolation",
  "Bittersweet redemption arcs",
  "Machiavellian antiheroes",
  "Hidden treasure & spy conspiracies"
];

const WRITING_PLACEHOLDERS = [
  "movies where the protagonist slowly loses their moral compass...",
  "episodes about quiet resistance against absolute power...",
  "films where intense friendship fractures under extreme pressure...",
  "Tintin adventures with Cold War geopolitics and espionage...",
  "stories about existential isolation in vast, empty spaces..."
];

export default function Home() {
  // Navigation tabs
  const [activeTab, setActiveTab] = useState<"search" | "compare" | "tintin" | "taste">("search");
  
  // Search Mode States
  const [searchQuery, setSearchQuery] = useState("");
  const [searchResults, setSearchResults] = useState<any[]>([]);
  const [isSearching, setIsSearching] = useState(false);
  const [searchError, setSearchError] = useState("");
  
  // Character Compare States
  const [char1, setChar1] = useState("Walter White");
  const [char2, setChar2] = useState("Light Yagami");
  const [compareResult, setCompareResult] = useState("");
  const [isComparing, setIsComparing] = useState(false);
  const [compareError, setCompareError] = useState("");
  
  // Taste Profiler States
  const [tasteInput, setTasteInput] = useState("");
  const [lovedTitles, setLovedTitles] = useState<string[]>([
    "Breaking Bad", 
    "The Dark Knight", 
    "Inception"
  ]);
  const [tasteProfile, setTasteProfile] = useState<any>(null);
  const [isProfiling, setIsProfiling] = useState(false);
  const [profileError, setProfileError] = useState("");
  
  // Typewriter effect state
  const [placeholderText, setPlaceholderText] = useState("");
  const [placeholderIndex, setPlaceholderIndex] = useState(0);
  const [charIndex, setCharIndex] = useState(0);
  const [isDeleting, setIsDeleting] = useState(false);

  // Typewriter effect logic
  useEffect(() => {
    const currentText = WRITING_PLACEHOLDERS[placeholderIndex];
    let timer: any;

    if (isDeleting) {
      timer = setTimeout(() => {
        setPlaceholderText(currentText.substring(0, charIndex - 1));
        setCharIndex(charIndex - 1);
      }, 30);
    } else {
      timer = setTimeout(() => {
        setPlaceholderText(currentText.substring(0, charIndex + 1));
        setCharIndex(charIndex + 1);
      }, 70);
    }

    if (!isDeleting && charIndex === currentText.length) {
      timer = setTimeout(() => setIsDeleting(true), 2500); // Wait before backspacing
    } else if (isDeleting && charIndex === 0) {
      setIsDeleting(false);
      setPlaceholderIndex((placeholderIndex + 1) % WRITING_PLACEHOLDERS.length);
    }

    return () => clearTimeout(timer);
  }, [charIndex, isDeleting, placeholderIndex]);

  // --- Handlers ---
  
  const handleSearch = async (queryToSearch: string, mode: "movie" | "tintin") => {
    if (!queryToSearch.trim()) return;
    setIsSearching(true);
    setSearchError("");
    setSearchResults([]);
    
    try {
      const response = await fetch(`${API_URL}/search`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          query: queryToSearch,
          filter_type: mode
        })
      });
      
      if (!response.ok) {
        throw new Error("The backend server is either offline or returning error codes.");
      }
      
      const data = await response.json();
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
      const response = await fetch(`${API_URL}/characters/compare`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ char1, char2 })
      });
      
      if (!response.ok) {
        throw new Error("Unable to execute deep psychological analysis.");
      }
      
      const data = await response.json();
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
      const response = await fetch(`${API_URL}/taste`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ titles: lovedTitles })
      });
      
      if (!response.ok) {
        throw new Error("Unable to synthesize taste profile.");
      }
      
      const data = await response.json();
      setTasteProfile(data.profile || null);
    } catch (err: any) {
      setProfileError(err.message || "Failed to build taste profile.");
    } finally {
      setIsProfiling(false);
    }
  };

  const selectPill = (pillText: string) => {
    setSearchQuery(pillText);
    if (activeTab === "tintin") {
      handleSearch(pillText, "tintin");
    } else {
      handleSearch(pillText, "movie");
    }
  };

  return (
    <div className={`min-h-screen flex flex-col transition-colors duration-300 ${
      activeTab === "tintin" ? "bg-amber-50 text-stone-900" : "bg-[#050508] text-gray-100"
    }`}>
      
      {/* Header */}
      <header className={`sticky top-0 z-40 border-b backdrop-blur-md transition-colors duration-300 ${
        activeTab === "tintin" 
          ? "bg-amber-100/80 border-stone-300" 
          : "bg-[#050508]/80 border-stone-900"
      }`}>
        <div className="max-w-7xl mx-auto px-6 h-18 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <Film className={`w-8 h-8 ${activeTab === "tintin" ? "text-stone-900" : "text-gold-primary animate-pulse"}`} />
            <div>
              <h1 className={`text-2xl font-bold tracking-tight ${activeTab === "tintin" ? "font-serif text-stone-900" : "text-gold-primary text-glow-gold"}`}>
                SceneMind
              </h1>
              <p className={`text-xs ${activeTab === "tintin" ? "text-stone-600" : "text-stone-400"}`}>
                Emotional Semantic Discovery Engine
              </p>
            </div>
          </div>
          
          {/* Navigation Tabs */}
          <nav className="flex items-center gap-1 md:gap-2">
            <button
              onClick={() => setActiveTab("search")}
              className={`flex items-center gap-2 px-3 py-2 rounded-lg text-xs md:text-sm font-medium transition-all ${
                activeTab === "search"
                  ? (activeTab === "tintin" ? "bg-stone-900 text-white" : "bg-gold-glow text-gold-primary border border-gold-primary/30")
                  : (activeTab === "tintin" ? "text-stone-600 hover:bg-stone-200" : "text-stone-400 hover:text-white hover:bg-white/5")
              }`}
            >
              <Search className="w-4 h-4" />
              <span className="hidden sm:inline">Cinema Search</span>
            </button>
            
            <button
              onClick={() => setActiveTab("compare")}
              className={`flex items-center gap-2 px-3 py-2 rounded-lg text-xs md:text-sm font-medium transition-all ${
                activeTab === "compare"
                  ? "bg-gold-glow text-gold-primary border border-gold-primary/30"
                  : (activeTab === "tintin" ? "text-stone-600 hover:bg-stone-200" : "text-stone-400 hover:text-white hover:bg-white/5")
              }`}
            >
              <Brain className="w-4 h-4" />
              <span className="hidden sm:inline">Character Psychology</span>
            </button>

            <button
              onClick={() => setActiveTab("taste")}
              className={`flex items-center gap-2 px-3 py-2 rounded-lg text-xs md:text-sm font-medium transition-all ${
                activeTab === "taste"
                  ? "bg-gold-glow text-gold-primary border border-gold-primary/30"
                  : (activeTab === "tintin" ? "text-stone-600 hover:bg-stone-200" : "text-stone-400 hover:text-white hover:bg-white/5")
              }`}
            >
              <Sparkles className="w-4 h-4" />
              <span className="hidden sm:inline">Taste Profile</span>
            </button>

            <button
              onClick={() => {
                setActiveTab("tintin");
                setSearchResults([]);
              }}
              className={`flex items-center gap-2 px-3 py-2 rounded-lg text-xs md:text-sm font-medium transition-all comic-tab ${
                activeTab === "tintin"
                  ? "bg-stone-900 text-amber-100 border border-stone-800"
                  : "text-stone-400 hover:text-stone-900 hover:bg-amber-100"
              }`}
            >
              <Compass className="w-4 h-4" />
              <span>Tintin Explorer</span>
            </button>
          </nav>
        </div>
      </header>

      {/* Main Body */}
      <main className="flex-1 max-w-7xl w-full mx-auto px-6 py-12">
        
        {/* ========================================================
            TAB 1: SEMANTIC SEARCH & TAB 3: TINTIN NOSTALGIA
           ======================================================== */}
        {(activeTab === "search" || activeTab === "tintin") && (
          <div className="flex flex-col items-center">
            
            {/* Title / Description */}
            <div className="text-center max-w-2xl mb-12">
              <h2 className={`text-3xl md:text-4xl font-extrabold tracking-tight mb-4 ${
                activeTab === "tintin" ? "font-serif text-stone-900" : "text-white"
              }`}>
                {activeTab === "tintin" ? "Adventure Explorer Mode" : "Narrative & Emotional Semantic Search"}
              </h2>
              <p className={`text-base leading-relaxed ${
                activeTab === "tintin" ? "text-stone-700" : "text-stone-400"
              }`}>
                {activeTab === "tintin" 
                  ? "Browse the classic 24 Tintin graphic albums from a geopolitical or thematic perspective. Powered by vector indexing of complex plots."
                  : "Type how a story made you feel or describe a specific type of moral struggle. Our AI vector engine handles the rest."
                }
              </p>
            </div>

            {/* Glowing Search Box Container */}
            <div className="w-full max-w-3xl mb-8">
              <form 
                onSubmit={(e) => {
                  e.preventDefault();
                  handleSearch(searchQuery, activeTab === "tintin" ? "tintin" : "movie");
                }}
                className="relative"
              >
                <input
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder={placeholderText}
                  className={`w-full h-16 pl-14 pr-32 rounded-full text-base font-medium outline-none transition-all ${
                    activeTab === "tintin"
                      ? "bg-white border-3 border-stone-900 text-stone-900 placeholder-stone-500 shadow-[4px_4px_0px_#1c1917]"
                      : "bg-[#0c0c14] border border-stone-900 text-white placeholder-stone-600 focus:border-gold-primary glow-gold-strong"
                  }`}
                />
                <div className="absolute left-6 top-1/2 -translate-y-1/2">
                  <Search className={`w-6 h-6 ${activeTab === "tintin" ? "text-stone-900" : "text-stone-600"}`} />
                </div>
                <button
                  type="submit"
                  disabled={isSearching}
                  className={`absolute right-3 top-1/2 -translate-y-1/2 h-11 px-6 rounded-full font-bold flex items-center justify-center gap-2 transition-all ${
                    activeTab === "tintin"
                      ? "bg-stone-900 text-amber-100 hover:bg-stone-800"
                      : "bg-gold-primary text-background hover:bg-gold-secondary"
                  }`}
                >
                  {isSearching ? <Loader2 className="w-5 h-5 animate-spin" /> : "Discovery"}
                </button>
              </form>
            </div>

            {/* Popular example queries pills */}
            <div className="w-full max-w-3xl flex flex-wrap justify-center gap-2 mb-12">
              <span className={`text-xs font-semibold self-center mr-1 ${
                activeTab === "tintin" ? "text-stone-600" : "text-stone-500"
              }`}>
                Suggestions:
              </span>
              {EXAMPLE_PILLS.map((pill, idx) => (
                <button
                  key={idx}
                  onClick={() => selectPill(pill)}
                  className={`text-xs px-3 py-1.5 rounded-full font-medium transition-all ${
                    activeTab === "tintin"
                      ? "bg-amber-100 border border-stone-300 text-stone-800 hover:bg-stone-200"
                      : "bg-[#0d0d14]/60 border border-stone-900 text-stone-400 hover:text-white hover:border-gold-primary/30"
                  }`}
                >
                  {pill}
                </button>
              ))}
            </div>

            {/* Error Message */}
            {searchError && (
              <div className="w-full max-w-3xl flex items-center gap-3 p-4 rounded-xl mb-8 border border-red-900/30 bg-red-950/20 text-red-400">
                <AlertCircle className="w-6 h-6 flex-shrink-0" />
                <div>
                  <p className="text-sm font-semibold">Discovery Interrupted</p>
                  <p className="text-xs text-red-500 mt-1">{searchError}</p>
                </div>
              </div>
            )}

            {/* Loaders */}
            {isSearching && (
              <div className="flex flex-col items-center gap-4 py-20">
                <Loader2 className={`w-12 h-12 animate-spin ${activeTab === "tintin" ? "text-stone-950" : "text-gold-primary"}`} />
                <p className={`text-sm ${activeTab === "tintin" ? "text-stone-700" : "text-gold-primary/80 animate-pulse text-glow-gold"}`}>
                  Reasoning thematic pathways...
                </p>
              </div>
            )}

            {/* Vector results grid */}
            {!isSearching && searchResults.length > 0 && (
              <div className="w-full max-w-6xl">
                <h3 className={`text-xl font-bold mb-6 ${
                  activeTab === "tintin" ? "font-serif text-stone-900" : "text-stone-400"
                }`}>
                  Semantically Matched Narrative Results ({searchResults.length}):
                </h3>
                
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                  {searchResults.map((result, index) => (
                    <div 
                      key={index} 
                      className={`overflow-hidden transition-all flex flex-col md:flex-row ${
                        activeTab === "tintin"
                          ? "bg-white comic-panel"
                          : "bg-card-bg border border-card-border rounded-2xl hover:border-gold-primary/30"
                      }`}
                    >
                      {/* Poster image */}
                      <div className={`relative h-64 md:h-auto w-full md:w-44 flex-shrink-0 ${
                        activeTab === "tintin" ? "bg-amber-100 border-r-3 border-stone-900" : "bg-[#181824]"
                      }`}>
                        {result.poster_path ? (
                          <img 
                            src={`https://image.tmdb.org/t/p/w300${result.poster_path}`} 
                            alt={result.title}
                            className="w-full h-full object-cover"
                          />
                        ) : (
                          <div className={`w-full h-full flex flex-col justify-center items-center p-4 text-center ${
                            activeTab === "tintin" ? "bg-amber-100" : "bg-gradient-to-br from-stone-950 to-[#12121b]"
                          }`}>
                            <BookOpen className={`w-8 h-8 mb-2 ${activeTab === "tintin" ? "text-stone-900" : "text-gold-primary"}`} />
                            <span className={`text-xs font-bold leading-tight ${activeTab === "tintin" ? "text-stone-900" : "text-gold-primary"}`}>
                              {result.title}
                            </span>
                          </div>
                        )}
                      </div>

                      {/* Content details */}
                      <div className="p-6 flex flex-col justify-between flex-1">
                        <div>
                          {/* Heading block */}
                          <div className="flex items-start justify-between gap-4 mb-2">
                            <h4 className={`text-lg font-bold leading-snug ${
                              activeTab === "tintin" ? "font-serif text-stone-900" : "text-white"
                            }`}>
                              {result.title}
                            </h4>
                            {result.release_year && (
                              <span className={`text-xs font-semibold px-2 py-0.5 rounded-full ${
                                activeTab === "tintin" ? "bg-stone-200 text-stone-700" : "bg-white/5 text-stone-400"
                              }`}>
                                {result.release_year}
                              </span>
                            )}
                          </div>

                          {/* Ratings and Similarity scores */}
                          <div className="flex items-center gap-3 mb-4">
                            {result.vote_average > 0 && (
                              <span className="text-xs font-bold text-amber-400 flex items-center gap-1">
                                ★ {result.vote_average.toFixed(1)}
                              </span>
                            )}
                            <span className={`text-xs font-semibold px-2 py-0.5 rounded-md ${
                              activeTab === "tintin" ? "bg-stone-200 text-stone-800" : "bg-gold-glow text-gold-primary"
                            }`}>
                              {((result.score || result.reason_score || 0.8) * 100).toFixed(0)}% Semantic Match
                            </span>
                          </div>

                          {/* Reasoning block - The highlight! */}
                          {result.reason && (
                            <div className={`p-4 rounded-xl mb-4 text-xs italic ${
                              activeTab === "tintin"
                                ? "bg-stone-100 border border-stone-200 text-stone-800"
                                : "bg-[#141420]/80 border border-gold-primary/10 text-gold-primary/90 leading-relaxed"
                            }`}>
                              <span className="font-semibold block not-italic text-[10px] uppercase tracking-wider text-stone-400 mb-1">
                                Narrative Connection:
                              </span>
                              "{result.reason}"
                            </div>
                          )}

                          {/* Plot excerpt */}
                          <p className={`text-xs line-clamp-3 mb-4 ${
                            activeTab === "tintin" ? "text-stone-700" : "text-stone-400"
                          }`}>
                            {result.wiki_plot || result.overview}
                          </p>
                        </div>

                        {/* Theme pills */}
                        {result.emotional_themes && result.emotional_themes.length > 0 && (
                          <div className="flex flex-wrap gap-1.5 pt-2">
                            {result.emotional_themes.slice(0, 3).map((tag: string, idx: number) => (
                              <span 
                                key={idx} 
                                className={`text-[10px] font-semibold px-2 py-0.5 rounded-full ${
                                  activeTab === "tintin" 
                                    ? "bg-amber-100 text-stone-700" 
                                    : "bg-white/5 text-stone-400"
                                }`}
                              >
                                {tag}
                              </span>
                            ))}
                          </div>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {/* ========================================================
            TAB 2: CHARACTER PSYCHOLOGICAL COMPONENT
           ======================================================== */}
        {activeTab === "compare" && (
          <div className="flex flex-col items-center">
            
            {/* Title / Description */}
            <div className="text-center max-w-2xl mb-12">
              <h2 className="text-3xl md:text-4xl font-extrabold tracking-tight text-white mb-4">
                Psychoanalytic Character Compare
              </h2>
              <p className="text-base text-stone-400 leading-relaxed">
                Compare two fictional characters side-by-side. Our narrative AI compiles worldview, moral framework, manipulate structures, and tragic downfalls.
              </p>
            </div>

            {/* Inputs Form */}
            <div className="w-full max-w-3xl bg-[#0c0c14] border border-card-border p-8 rounded-3xl mb-10">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-6">
                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wider text-stone-500 mb-2">
                    Character A
                  </label>
                  <input
                    type="text"
                    value={char1}
                    onChange={(e) => setChar1(e.target.value)}
                    placeholder="e.g. Walter White"
                    className="w-full h-12 px-4 rounded-xl bg-background border border-stone-900 text-white outline-none focus:border-gold-primary"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wider text-stone-500 mb-2">
                    Character B
                  </label>
                  <input
                    type="text"
                    value={char2}
                    onChange={(e) => setChar2(e.target.value)}
                    placeholder="e.g. Light Yagami"
                    className="w-full h-12 px-4 rounded-xl bg-background border border-stone-900 text-white outline-none focus:border-gold-primary"
                  />
                </div>
              </div>

              <button
                onClick={handleCompare}
                disabled={isComparing}
                className="w-full h-12 rounded-xl bg-gold-primary text-background font-bold flex items-center justify-center gap-2 hover:bg-gold-secondary transition-all"
              >
                {isComparing ? (
                  <>
                    <Loader2 className="w-5 h-5 animate-spin" />
                    Assembling Psychoanalytic Chart...
                  </>
                ) : (
                  <>
                    <Brain className="w-5 h-5" />
                    Compare Worldview & Motivations
                  </>
                )}
              </button>
            </div>

            {/* Error Message */}
            {compareError && (
              <div className="w-full max-w-3xl flex items-center gap-3 p-4 rounded-xl mb-8 border border-red-900/30 bg-red-950/20 text-red-400">
                <AlertCircle className="w-6 h-6 flex-shrink-0" />
                <p className="text-xs">{compareError}</p>
              </div>
            )}

            {/* Results Display */}
            {isComparing && (
              <div className="flex flex-col items-center gap-4 py-20">
                <Loader2 className="w-12 h-12 animate-spin text-gold-primary" />
                <p className="text-sm text-gold-primary/80 animate-pulse text-glow-gold">
                  Mapping mental systems and justifications...
                </p>
              </div>
            )}

            {!isComparing && compareResult && (
              <div className="w-full max-w-3xl bg-[#0c0c14] border border-card-border p-8 rounded-3xl leading-relaxed">
                <div className="flex items-center gap-3 mb-6 pb-4 border-b border-stone-900">
                  <Award className="w-6 h-6 text-gold-primary" />
                  <h3 className="text-xl font-bold text-white">
                    Psychological Comparison: {char1} vs {char2}
                  </h3>
                </div>
                
                {/* Formatted Text rendering */}
                <div className="text-sm text-stone-300 whitespace-pre-wrap leading-relaxed space-y-4">
                  {compareResult}
                </div>
              </div>
            )}
          </div>
        )}

        {/* ========================================================
            TAB 4: NARRATIVE TASTE PROFILE GENERATOR
           ======================================================== */}
        {activeTab === "taste" && (
          <div className="flex flex-col items-center">
            
            {/* Title / Description */}
            <div className="text-center max-w-2xl mb-12">
              <h2 className="text-3xl md:text-4xl font-extrabold tracking-tight text-white mb-4">
                Subconscious Taste Profiler
              </h2>
              <p className="text-base text-stone-400 leading-relaxed">
                Add titles of films, TV series, or characters you loved. SceneMind analyzes your list to compile a subconscious psychological media profile!
              </p>
            </div>

            {/* Inputs Box */}
            <div className="w-full max-w-3xl bg-[#0c0c14] border border-card-border p-8 rounded-3xl mb-10">
              <div className="mb-6">
                <label className="block text-xs font-semibold uppercase tracking-wider text-stone-500 mb-2">
                  Add Watched & Loved Titles
                </label>
                <div className="flex gap-3">
                  <input
                    type="text"
                    value={tasteInput}
                    onChange={(e) => setTasteInput(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === "Enter") {
                        e.preventDefault();
                        addLovedTitle();
                      }
                    }}
                    placeholder="Type movie, anime, or series title..."
                    className="flex-1 h-12 px-4 rounded-xl bg-background border border-stone-900 text-white outline-none focus:border-gold-primary"
                  />
                  <button
                    onClick={addLovedTitle}
                    className="h-12 w-12 rounded-xl bg-stone-900 border border-stone-800 text-gold-primary hover:text-white flex items-center justify-center transition-all"
                  >
                    <Plus className="w-6 h-6" />
                  </button>
                </div>
              </div>

              {/* Added Pills List */}
              <div className="flex flex-wrap gap-2 mb-8">
                {lovedTitles.map((title, index) => (
                  <span 
                    key={index} 
                    className="flex items-center gap-1.5 text-xs font-semibold px-3 py-1.5 rounded-full bg-gold-glow text-gold-primary border border-gold-primary/20"
                  >
                    {title}
                    <button 
                      onClick={() => removeLovedTitle(index)}
                      className="hover:text-red-400 transition-colors"
                    >
                      <X className="w-3.5 h-3.5" />
                    </button>
                  </span>
                ))}
                {lovedTitles.length === 0 && (
                  <span className="text-xs text-stone-600 italic">No titles added yet. Type above!</span>
                )}
              </div>

              <button
                onClick={generateTasteProfile}
                disabled={isProfiling || lovedTitles.length === 0}
                className="w-full h-12 rounded-xl bg-gold-primary text-background font-bold flex items-center justify-center gap-2 hover:bg-gold-secondary transition-all disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {isProfiling ? (
                  <>
                    <Loader2 className="w-5 h-5 animate-spin" />
                    Decrypting Subconscious Taste...
                  </>
                ) : (
                  <>
                    <Sparkles className="w-5 h-5" />
                    Generate Subconscious Taste Portrait
                  </>
                )}
              </button>
            </div>

            {/* Error Message */}
            {profileError && (
              <div className="w-full max-w-3xl flex items-center gap-3 p-4 rounded-xl mb-8 border border-red-900/30 bg-red-950/20 text-red-400">
                <AlertCircle className="w-6 h-6 flex-shrink-0" />
                <p className="text-xs">{profileError}</p>
              </div>
            )}

            {/* Results Display */}
            {isProfiling && (
              <div className="flex flex-col items-center gap-4 py-20">
                <Loader2 className="w-12 h-12 animate-spin text-gold-primary" />
                <p className="text-sm text-gold-primary/80 animate-pulse text-glow-gold">
                  Mapping recurring motifs and psychological mirrors...
                </p>
              </div>
            )}

            {!isProfiling && tasteProfile && (
              <div className="w-full max-w-3xl bg-[#0c0c14] border border-card-border p-8 rounded-3xl">
                <div className="flex items-center gap-3 mb-8 pb-4 border-b border-stone-900">
                  <Award className="w-6 h-6 text-gold-primary" />
                  <h3 className="text-xl font-bold text-white">Your Media Taste Portrait</h3>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-8">
                  <div className="space-y-4">
                    <div>
                      <h4 className="text-xs font-bold uppercase tracking-wider text-stone-500 mb-1">
                        Core Thematic Preferences
                      </h4>
                      <div className="flex flex-wrap gap-1.5">
                        {tasteProfile.core_themes && tasteProfile.core_themes.map((t: string, idx: number) => (
                          <span key={idx} className="text-xs font-semibold px-2.5 py-1 rounded-full bg-white/5 text-stone-300">
                            {t}
                          </span>
                        ))}
                      </div>
                    </div>

                    <div>
                      <h4 className="text-xs font-bold uppercase tracking-wider text-stone-500 mb-1">
                        Preferred Narrative Pacing
                      </h4>
                      <p className="text-sm font-semibold text-gold-primary">
                        {tasteProfile.narrative_style}
                      </p>
                    </div>
                  </div>

                  <div className="space-y-4">
                    <div>
                      <h4 className="text-xs font-bold uppercase tracking-wider text-stone-500 mb-1">
                        Preferred Protagonist Types
                      </h4>
                      <p className="text-sm font-semibold text-white">
                        {tasteProfile.character_preference || tasteProfile.protagonist_preference}
                      </p>
                    </div>

                    <div>
                      <h4 className="text-xs font-bold uppercase tracking-wider text-stone-500 mb-1">
                        Preferred Atmosphere & Tone
                      </h4>
                      <p className="text-sm font-semibold text-stone-300">
                        {tasteProfile.preferred_tone}
                      </p>
                    </div>
                  </div>
                </div>

                {/* Subconscious Insight Block */}
                <div className="p-6 rounded-2xl bg-gold-glow border border-gold-primary/10">
                  <h4 className="text-xs font-bold uppercase tracking-wider text-gold-primary mb-2 flex items-center gap-1.5">
                    <Brain className="w-4 h-4" />
                    Subconscious Narrative Desire
                  </h4>
                  <p className="text-sm text-stone-300 italic leading-relaxed">
                    "{tasteProfile.psychological_insight || tasteProfile.insight}"
                  </p>
                </div>
              </div>
            )}
          </div>
        )}
      </main>

      {/* Footer */}
      <footer className={`py-8 text-center text-xs border-t transition-colors duration-300 ${
        activeTab === "tintin" 
          ? "bg-amber-100/50 border-stone-200 text-stone-600" 
          : "bg-[#050508]/40 border-stone-900 text-stone-600"
      }`}>
        <p>© 2026 SceneMind Discovery. All Rights Reserved. Built for the Google Cloud Rapid Agent Hackathon.</p>
      </footer>
    </div>
  );
}
