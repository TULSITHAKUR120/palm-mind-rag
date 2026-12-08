
from datetime import date, time
import re

from email_validator import validate_email, EmailNotValidError
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.database.models import Booking
from app.services.retrieval import retrieve_relevant_chunks
from app.services.llm_service import (
    generate_answer,
    extract_booking_details
)
from app.services.redis_memory import (
    save_booking_state,
    get_booking_state,
    clear_booking_state,
    save_chat_message,
    get_chat_history
)

router = APIRouter(
    prefix="/chat",
    tags=["Conversational RAG"]
)


class ChatRequest(BaseModel):
    question: str
    session_id: str = "default"


def booking_reply(question: str, session_id: str, db: Session):
    message = question.strip()
    lower_message = message.lower()

    state = get_booking_state(session_id)

    # Start a new booking conversation
    if state is None:
        booking_words = [
            "book",
            "booking",
            "interview",
            "schedule",
            "appointment"
        ]

        if not any(word in lower_message for word in booking_words):
            return None

        state = {"step": "collecting"}
        save_booking_state(session_id, state)

    # Handle confirmation or cancellation
    if state.get("step") == "confirmation":

        if lower_message in ["yes", "yes please", "confirm", "confirmed"]:
            booking = Booking(
                name=state["name"],
                email=state["email"],
                interview_date=date.fromisoformat(
                    state["interview_date"]
                ),
                interview_time=time.fromisoformat(
                    state["interview_time"]
                )
            )

            db.add(booking)
            db.commit()
            db.refresh(booking)

            result = {
                "answer": (
                    f"Your interview has been booked successfully! "
                    f"Your booking ID is {booking.id}."
                ),
                "booking_status": "confirmed",
                "booking_id": booking.id
            }

            clear_booking_state(session_id)
            return result

        if lower_message in ["no", "cancel", "no thanks"]:
            clear_booking_state(session_id)

            return {
                "answer": "Your interview booking has been cancelled.",
                "booking_status": "cancelled"
            }

        # User may want to correct booking details
        state["step"] = "collecting"

    # Prepare existing booking information
    current_details = {
        "name": state.get("name"),
        "email": state.get("email"),
        "interview_date": state.get("interview_date"),
        "interview_time": state.get("interview_time")
    }

    # Use Gemini to extract booking information
    try:
        extracted = extract_booking_details(
            message,
            current_details
        )
    except Exception:
        extracted = {}

    updated = False

    if isinstance(extracted, dict):

        # Extract name
        name = extracted.get("name")

        if isinstance(name, str) and name.strip():
            state["name"] = name.strip()
            updated = True

        # Extract and validate email
        email = extracted.get("email")

        if isinstance(email, str) and email.strip():
            try:
                state["email"] = validate_email(
                    email,
                    check_deliverability=False
                ).normalized
                updated = True
            except EmailNotValidError:
                return {
                    "answer": "Please provide a valid email address.",
                    "booking_status": "collecting_details"
                }

        # Extract and validate date
        interview_date = extracted.get("interview_date")

        if isinstance(interview_date, str) and interview_date.strip():
            try:
                state["interview_date"] = date.fromisoformat(
                    interview_date.strip()
                ).isoformat()
                updated = True
            except ValueError:
                return {
                    "answer": "Please enter the date in YYYY-MM-DD format.",
                    "booking_status": "collecting_details"
                }

        # Extract and validate time
        interview_time = extracted.get("interview_time")

        if isinstance(interview_time, str) and interview_time.strip():
            try:
                state["interview_time"] = time.fromisoformat(
                    interview_time.strip()
                ).isoformat()
                updated = True
            except ValueError:
                return {
                    "answer": "Please enter the time in HH:MM format.",
                    "booking_status": "collecting_details"
                }


    # Correctly extract an explicitly stated name
            name_match = re.search(
                r"\bmy name is\s+([A-Za-z][A-Za-z .'-]*?)(?=,\s*(?:my email|i prefer)|$)",
                message,
                re.IGNORECASE
            )

            if name_match:
                state["name"] = name_match.group(1).strip()
                updated = True


    # Fallback to guided collection if Gemini extracts nothing
    if not updated:

        step = state.get("step", "name")

        if step == "name":
            if len(message) < 2:
                return {
                    "answer": "Please enter your full name.",
                    "booking_status": "collecting_details"
                }

            state["name"] = message

        elif step == "email":
            try:
                state["email"] = validate_email(
                    message,
                    check_deliverability=False
                ).normalized
            except EmailNotValidError:
                return {
                    "answer": "That email address doesn't look valid. Please enter a valid email address.",
                    "booking_status": "collecting_details"
                }

        elif step == "date":
            try:
                state["interview_date"] = date.fromisoformat(
                    message
                ).isoformat()
            except ValueError:
                return {
                    "answer": "Please enter the date in YYYY-MM-DD format.",
                    "booking_status": "collecting_details"
                }

        elif step == "time":
            try:
                state["interview_time"] = time.fromisoformat(
                    message
                ).isoformat()
            except ValueError:
                return {
                    "answer": "Please enter the time in HH:MM format.",
                    "booking_status": "collecting_details"
                }

    # Ask for missing booking information
    if not state.get("name"):
        state["step"] = "name"
        save_booking_state(session_id, state)

        return {
            "answer": "What is your full name?",
            "booking_status": "collecting_details"
        }

    if not state.get("email"):
        state["step"] = "email"
        save_booking_state(session_id, state)

        return {
            "answer": "What is your email address?",
            "booking_status": "collecting_details"
        }

    if not state.get("interview_date"):
        state["step"] = "date"
        save_booking_state(session_id, state)

        return {
            "answer": "What date would you prefer? Please use YYYY-MM-DD format.",
            "booking_status": "collecting_details"
        }

    if not state.get("interview_time"):
        state["step"] = "time"
        save_booking_state(session_id, state)

        return {
            "answer": "What time would you prefer? Please use HH:MM format.",
            "booking_status": "collecting_details"
        }

    # All details collected: ask for confirmation
    state["step"] = "confirmation"
    save_booking_state(session_id, state)

    return {
        "answer": (
            "Please confirm your interview booking:\n"
            f"Name: {state['name']}\n"
            f"Email: {state['email']}\n"
            f"Date: {state['interview_date']}\n"
            f"Time: {state['interview_time']}\n\n"
            "Reply YES to confirm or NO to cancel."
        ),
        "booking_status": "awaiting_confirmation"
    }


@router.post("/ask")
def chat(
    request: ChatRequest,
    db: Session = Depends(get_db)
):
    try:
        # Retrieve previous conversation from Redis
        previous_history = get_chat_history(request.session_id)

        # Check whether this is an interview booking conversation
        booking_response = booking_reply(
            request.question,
            request.session_id,
            db
        )

        if booking_response is not None:
            answer = booking_response["answer"]

            save_chat_message(
                request.session_id,
                "user",
                request.question
            )

            save_chat_message(
                request.session_id,
                "assistant",
                answer
            )

            return {
                "session_id": request.session_id,
                **booking_response
            }

        # Retrieve relevant document chunks
       # Improve retrieval for follow-up questions
        retrieved_chunks = retrieve_relevant_chunks(
    request.question,
    top_k=3
)


        if not retrieved_chunks:
            answer = (
                "No relevant information was found "
                "in the uploaded documents."
            )

            save_chat_message(
                request.session_id,
                "user",
                request.question
            )

            save_chat_message(
                request.session_id,
                "assistant",
                answer
            )

            return {
                "session_id": request.session_id,
                "question": request.question,
                "answer": answer,
                "sources": []
            }

        # Prepare retrieved document context
        context = "\n\n".join(
            item["text"] for item in retrieved_chunks
        )

        # Include previous messages for multi-turn conversation
        history_context = "\n".join(
            f"{item['role']}: {item['content']}"
            for item in previous_history[-6:]
        )

        if history_context:
            context += (
                "\n\nPrevious conversation:\n"
                + history_context
            )

        # Generate answer using Gemini
        answer = generate_answer(
            question=request.question,
            context=context
        )

        # Save conversation in Redis
        save_chat_message(
            request.session_id,
            "user",
            request.question
        )

        save_chat_message(
            request.session_id,
            "assistant",
            answer
        )

        return {
            "session_id": request.session_id,
            "question": request.question,
            "answer": answer,
            "sources": [
                {
                    "filename": item["filename"],
                    "score": item["score"]
                }
                for item in retrieved_chunks
            ]
        }

    except Exception as error:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail=str(error)
        )
