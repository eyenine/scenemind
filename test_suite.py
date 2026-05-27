"""
test_suite.py

Automated test suite validating the latency, schema, and reasoning quality
of SceneMind's core endpoints:
  1. Cinema Semantic Search (/search)
  2. Comics & Manga Mood Search (/comics/search)
  3. Character Psychoanalysis (/characters/compare)
  4. Subconscious Taste Profiler (/taste)
"""

import time
import requests
import json
import sys

# Fix Windows cp1252 console encoding
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE_URL = "http://localhost:8000"

def run_test_case(name: str, endpoint: str, payload: dict) -> dict:
    """Sends a request to an endpoint and captures response metrics."""
    url = f"{BASE_URL}{endpoint}"
    print(f"\n[TEST] Running: '{name}'")
    print(f"       POST -> {url}")
    print(f"       Payload: {json.dumps(payload)}")
    
    start_time = time.perf_counter()
    try:
        response = requests.post(url, json=payload, timeout=45)
        latency = (time.perf_counter() - start_time) * 1000
        
        status_code = response.status_code
        data = response.json() if status_code == 200 else {}
        
        print(f"       [Success] Status: {status_code} | Latency: {latency:.2f}ms")
        return {
            "name": name,
            "status_code": status_code,
            "latency_ms": latency,
            "data": data,
            "error": None
        }
    except Exception as e:
        latency = (time.perf_counter() - start_time) * 1000
        print(f"       [FAILED] Latency: {latency:.2f}ms | Error: {e}")
        return {
            "name": name,
            "status_code": 0,
            "latency_ms": latency,
            "data": {},
            "error": str(e)
        }

def validate_schema(data: dict, schema_type: str) -> list[str]:
    """Validates the output keys and structural integrity of the JSON response."""
    errors = []
    
    if schema_type == "cinema_search":
        if "results" not in data:
            errors.append("Missing key: 'results'")
            return errors
        results = data["results"]
        if not isinstance(results, list):
            errors.append("Key 'results' is not a list")
            return errors
        if len(results) == 0:
            errors.append("Search results list is empty")
        else:
            sample = results[0]
            # Required core keys returned to UI
            required_keys = ["title", "overview", "reason", "reason_score"]
            for k in required_keys:
                if k not in sample:
                    errors.append(f"Sample item missing key: '{k}'")
                    
    elif schema_type == "comic_search":
        if "results" not in data:
            errors.append("Missing key: 'results'")
            return errors
        results = data["results"]
        if not isinstance(results, list):
            errors.append("Key 'results' is not a list")
            return errors
        if len(results) == 0:
            errors.append("Comic search results list is empty")
        else:
            sample = results[0]
            # Required core keys for comics search UI
            required_keys = ["title", "reason", "reason_score"]
            for k in required_keys:
                if k not in sample:
                    errors.append(f"Sample item missing key: '{k}'")
                    
    elif schema_type == "character_compare":
        if "analysis" not in data:
            errors.append("Missing key: 'analysis'")
            return errors
        if not isinstance(data["analysis"], str) or len(data["analysis"]) < 50:
            errors.append("Analysis is empty or too short")
            
    elif schema_type == "taste_profile":
        if "profile" not in data:
            errors.append("Missing key: 'profile'")
            return errors
        profile = data["profile"]
        # Required keys mapping precisely to backend/agent.py taste profiling prompt
        required_keys = ["core_themes", "preferred_tone", "protagonist_preference", "narrative_style", "psychological_insight"]
        for k in required_keys:
            if k not in profile:
                errors.append(f"Profile missing key: '{k}'")
                
    return errors

def main():
    print("=" * 60)
    print("SCENEMIND AUTOMATED TEST SUITE")
    print("=" * 60)
    
    # ── Test Suite Definition ───────────────────────────────────────────────
    tests = [
        {
            "name": "Cinema Semantic Search (Morality Theme)",
            "endpoint": "/search",
            "payload": {"query": "movies where the hero slowly becomes morally corrupt", "filter_type": "movie"},
            "schema": "cinema_search"
        },
        {
            "name": "Cinema Semantic Search (Complex Friendship Vibe)",
            "endpoint": "/search",
            "payload": {"query": "intense friendship fracturing under high institutional pressure", "filter_type": "movie"},
            "schema": "cinema_search"
        },
        {
            "name": "Comics & Manga Mood Search (Melancholy Rain)",
            "endpoint": "/comics/search",
            "payload": {"query": "rainy afternoon melancholy and quiet wonder"},
            "schema": "comic_search"
        },
        {
            "name": "Comics & Manga Mood Search (High Adrenaline Combat)",
            "endpoint": "/comics/search",
            "payload": {"query": "extreme high energy combat adrenaline rush"},
            "schema": "comic_search"
        },
        {
            "name": "Character Psychology Comparison",
            "endpoint": "/characters/compare",
            "payload": {"char1": "Walter White", "char2": "Light Yagami"},
            "schema": "character_compare"
        },
        {
            "name": "Subconscious Taste Profiler",
            "endpoint": "/taste",
            "payload": {"titles": ["Inception", "The Dark Knight", "Goodnight Punpun", "Berserk"]},
            "schema": "taste_profile"
        }
    ]
    
    # ── Execution ────────────────────────────────────────────────────────────
    results = []
    for t in tests:
        res = run_test_case(t["name"], t["endpoint"], t["payload"])
        if res["status_code"] == 200:
            errors = validate_schema(res["data"], t["schema"])
            res["schema_errors"] = errors
            res["status"] = "PASSED" if not errors else "SCHEMA_FAILED"
        else:
            res["schema_errors"] = ["Request failed"]
            res["status"] = "FAILED"
        results.append(res)
        # 2-second sleep to respect Gemini free-tier rate limits
        time.sleep(2.0)
        
    # ── Compilation and Telemetry Report ─────────────────────────────────────
    print("\n" + "=" * 60)
    print("TELEMETRY AND RESULTS REPORT")
    print("=" * 60)
    
    passed_count = 0
    total_latency = 0.0
    
    for r in results:
        status_marker = "[PASS]" if r["status"] == "PASSED" else "[FAIL]"
        print(f"\n{status_marker} Test: {r['name']}")
        print(f"  Status:    {r['status']}")
        print(f"  Latency:   {r['latency_ms']:.2f}ms")
        if r["schema_errors"]:
            print(f"  Errors:    {', '.join(r['schema_errors'])}")
        else:
            passed_count += 1
            total_latency += r["latency_ms"]
            
    print("\n" + "=" * 60)
    print(f"Final Score: {passed_count}/{len(tests)} Tests Passed")
    if passed_count > 0:
        print(f"Average Successful Latency: {total_latency / passed_count:.2f}ms")
    print("=" * 60)

if __name__ == "__main__":
    main()
