
import os

from dotenv import load_dotenv
from google import genai

load_dotenv()

api_key = (
    os.getenv("GEMINI_API_KEY")
    or os.getenv("GOOGLE_API_KEY")
)

if not api_key:
    raise RuntimeError("Gemini API key not configured.")

client = genai.Client(api_key=api_key)

print("=" * 60)
print("AVAILABLE GEMINI MODELS")
print("=" * 60)

count = 0

for model in client.models.list():

    actions = getattr(model, "supported_actions", []) or []

    if "generateContent" in actions:
        print(model.name)
        count += 1

print("=" * 60)
print(f"Total generation models: {count}")
