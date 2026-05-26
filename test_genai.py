from google import genai
from google.genai import types

PROJECT_ID = "scenemind-497505"
REGION = "us-central1"

print("Testing google.genai SDK...")
try:
    client = genai.Client(vertexai=True, project=PROJECT_ID, location=REGION)
    print("Client initialized. Testing gemini-1.5-flash...")
    response = client.models.generate_content(
        model='gemini-1.5-flash',
        contents='Say hello'
    )
    print(f"1.5-flash SUCCESS: {response.text}")
except Exception as e:
    print(f"1.5-flash FAILED: {e}")

try:
    print("Testing gemini-3.5-flash...")
    response = client.models.generate_content(
        model='gemini-3.5-flash',
        contents='Say hello'
    )
    print(f"3.5-flash SUCCESS: {response.text}")
except Exception as e:
    print(f"3.5-flash FAILED: {e}")
