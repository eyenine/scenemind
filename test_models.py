import os
import vertexai
from vertexai.generative_models import GenerativeModel

PROJECT_ID = "scenemind-497505"
REGIONS = ["us-central1", "us-east1", "us-east4", "us-west1", "us-west4"]
MODELS = ["gemini-1.5-flash-001", "gemini-1.5-flash-002", "gemini-1.5-pro-001", "gemini-1.5-pro-002", "gemini-3.5-flash"]

for region in REGIONS:
    print(f"\n--- Testing region {region} ---")
    try:
        vertexai.init(project=PROJECT_ID, location=region)
        for model_name in MODELS:
            try:
                model = GenerativeModel(model_name)
                # Just fetching the model object might not trigger the API call, so we do a tiny generation
                response = model.generate_content("Say hi")
                print(f"SUCCESS: {model_name} in {region}")
                break # If one model works, the region is good
            except Exception as e:
                if "404" in str(e) or "403" in str(e):
                    pass # Expected if model not found
                else:
                    print(f"Error {model_name}: {e}")
    except Exception as e:
        print(f"Failed to init region {region}: {e}")
