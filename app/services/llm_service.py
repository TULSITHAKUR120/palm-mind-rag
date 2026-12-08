
import os
import json
from pathlib import Path
from dotenv import load_dotenv
from google import genai

BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("GEMINI_API_KEY is missing from .env")

client = genai.Client(api_key=api_key)

MODEL_NAME = "gemini-3.8-flash"


def generate_answer(question: str, context: str) -> str:
    prompt = f"""
You are a helpful document question-answering assistant.

Answer using only the provided context.
If the answer is unavailable, say it was not found
in the uploaded documents.

Context:
{context}

User question:
{question}

Answer:
"""

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt
    )

    return response.text or "I could not generate an answer."


def extract_booking_details(
    message: str,
    current_details: dict
) -> dict:

    prompt = f"""
You are an interview booking information extraction assistant.

Extract booking details from the user's latest message.

Existing booking details:
{json.dumps(current_details)}

Latest user message:
{message}

Return ONLY valid JSON with these four keys:
{{
    "name": null,
    "email": null,
    "interview_date": null,
    "interview_time": null
}}

Rules:
- Extract only information explicitly provided or clearly stated.
- Keep existing details if the user does not change them.
- Date must use YYYY-MM-DD format.
- Time must use 24-hour HH:MM format.
- Convert expressions like "11 in the morning" to "11:00".
- Do not invent missing information.
- Use null for information that is not available.
"""

    try:
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=prompt,
            config={"response_mime_type": "application/json"}
        )

        return json.loads(response.text)

    except Exception:
        # Booking can continue using the existing guided flow
        return {}
