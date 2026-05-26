from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional

# Import agent pipeline operations
from backend.agent import (
    semantic_search_with_reasoning,
    compare_characters,
    analyze_taste
)
from backend.comics_agent import comic_search_with_reasoning

app = FastAPI(
    title="SceneMind API",
    description="FastAPI Backend for emotionally intelligent cinema and comics semantic search, narrative psychology, and mood-based discovery.",
    version="2.0.0"
)

# CORS middleware configuration to enable smooth, unblocked connections from Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Pydantic Data Validation Schemas ---

class SearchRequest(BaseModel):
    query: str = Field(..., example="movies about friendship slowly breaking under pressure")
    filter_type: str = Field("movie", description="Filter dataset to search in: 'movie' or 'all'")

class ComicMoodRequest(BaseModel):
    query: str = Field(
        ...,
        example="rainy evening melancholy with a sense of quiet wonder and gentle sadness"
    )

class CharacterRequest(BaseModel):
    char1: str = Field(..., example="Walter White")
    char2: str = Field(..., example="Light Yagami")

class TasteRequest(BaseModel):
    titles: List[str] = Field(..., example=["Inception", "Breaking Bad", "The Dark Knight"])

class MCPToolRequest(BaseModel):
    tool_name: str = Field(..., example="search_movies")
    params: Dict[str, Any] = Field(default_factory=dict, example={"query": "cold war espionage"})

# --- REST Endpoints ---

@app.get("/")
def read_root():
    return {
        "status": "online",
        "service": "SceneMind API Core",
        "version": "2.0.0",
        "endpoints": ["/search", "/comics/search", "/characters/compare", "/taste", "/mcp/tool", "/health"]
    }

@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "SceneMind"}

@app.post("/search")
def search(req: SearchRequest):
    """
    Core Semantic search endpoint. Takes natural language emotional query,
    vectorizes it, searches MongoDB, and passes candidates to Gemini for reasoning.
    Searches movies and series (filter_type='movie').
    """
    if not req.query.strip():
        raise HTTPException(status_code=400, detail="Query string cannot be empty.")
    try:
        results = semantic_search_with_reasoning(req.query, filter_type=req.filter_type)
        return {"query": req.query, "filter_type": req.filter_type, "results": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Search pipeline failed: {str(e)}")

@app.post("/comics/search")
def comic_mood_search(req: ComicMoodRequest):
    """
    Mood-based comics and manga discovery endpoint.
    Accepts an emotional/mood/weather/feeling description in natural language.
    The query is first expanded by Gemini into a rich semantic paragraph,
    then embedded and vector-searched against the comics collection.
    Results are enriched with mood-matched reasoning explanations.
    """
    if not req.query.strip():
        raise HTTPException(status_code=400, detail="Mood query cannot be empty.")
    try:
        results = comic_search_with_reasoning(req.query)
        return {"query": req.query, "results": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Comic mood search failed: {str(e)}")

@app.post("/characters/compare")
def character_compare(req: CharacterRequest):
    """
    Side-by-side psychological psychoanalysis between two complex fictional characters.
    """
    if not req.char1.strip() or not req.char2.strip():
        raise HTTPException(status_code=400, detail="Both character names must be specified.")
    try:
        analysis = compare_characters(req.char1, req.char2)
        return {
            "char1": req.char1,
            "char2": req.char2,
            "analysis": analysis
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Character comparison failed: {str(e)}")

@app.post("/taste")
def taste_profile(req: TasteRequest):
    """
    Extract common narrative/emotional threads and provide psychological media insights.
    """
    if not req.titles:
        raise HTTPException(status_code=400, detail="Title list cannot be empty.")
    try:
        profile = analyze_taste(req.titles)
        return {
            "titles": req.titles,
            "profile": profile
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Taste profile generation failed: {str(e)}")

@app.post("/mcp/tool")
def mcp_tool_handler(req: MCPToolRequest):
    """
    Model Context Protocol (MCP) Tool Call Endpoint.
    Routes Vertex AI Agent Builder tool actions directly into Python logic.
    """
    tool_name = req.tool_name
    params = req.params

    print(f"Received MCP Tool Request - Name: '{tool_name}', Params: {params}")

    try:
        if tool_name in ["search_movies", "search"]:
            query = params.get("query", "")
            filter_type = params.get("filter_type", "movie")
            if not query:
                return {"error": "Missing parameter 'query' for search tool."}
            results = semantic_search_with_reasoning(query, filter_type=filter_type)
            return {"results": results}

        elif tool_name in ["search_comics", "comic_search"]:
            query = params.get("query", "")
            if not query:
                return {"error": "Missing parameter 'query' for comic search tool."}
            results = comic_search_with_reasoning(query)
            return {"results": results}

        elif tool_name in ["compare_characters", "character_compare"]:
            char1 = params.get("char1", "")
            char2 = params.get("char2", "")
            if not char1 or not char2:
                return {"error": "Missing parameter 'char1' or 'char2' for character comparison tool."}
            analysis = compare_characters(char1, char2)
            return {"analysis": analysis}

        elif tool_name in ["taste_profile", "taste"]:
            titles = params.get("titles", [])
            if not titles:
                return {"error": "Missing parameter 'titles' list for taste profiling tool."}
            profile = analyze_taste(titles)
            return {"profile": profile}

        else:
            return {"error": f"Unknown tool '{tool_name}' requested."}

    except Exception as e:
        print(f"MCP tool execution failed: {e}")
        return {"error": f"Tool execution failed internally: {str(e)}"}
