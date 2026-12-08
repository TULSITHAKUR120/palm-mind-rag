
import os
from dotenv import load_dotenv
from google import genai

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("GEMINI_API_KEY is missing from .env")

client = genai.Client(api_key=api_key)


def generate_answer(question: str, context: str) -> str:

    prompt = f"""
    You are a helpful document question-answering assistant.

    Answer the user's question using only the provided context.

    If the answer is not available in the context,
    clearly say that the information was not found
    in the uploaded documents.

    Context:
    {context}

    User question:
    {question}

    Answer:
    """

    response = client.models.generate_content(
        model="gemini-3.8-flash",
        contents=prompt
    )

    return response.text or "I could not generate an answer."
