
import os
import time
from dotenv import load_dotenv
from google import genai

# Load environment variables
load_dotenv()

# Get API key
api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("GEMINI_API_KEY not found in .env file")

# Connect to Gemini
client = genai.Client(api_key=api_key)

# Select Gemini model
MODEL_NAME = "gemini-3.1-flash-lite"


def ask_gemini(question):

    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=question
            )

            return response.text

        except Exception as e:
            print("Gemini API Error:", e)

            # Retry temporarily unavailable service
            if "503" in str(e) and attempt < 2:
                wait_time = 2 ** (attempt + 1)
                print(f"Retrying in {wait_time} seconds...")
                time.sleep(wait_time)
                continue

            return "AI service is temporarily unavailable."

    return "Please try again later."
