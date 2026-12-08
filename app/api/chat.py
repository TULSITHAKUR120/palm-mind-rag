
from datetime import date, time
from email_validator import validate_email, EmailNotValidError

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.database.models import Booking
from app.services.retrieval import retrieve_relevant_chunks
from app.services.llm_service import generate_answer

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

    # Start a new booking
    if state is None:
        booking_words = [
            "book", "booking", "interview",
            "schedule", "appointment"
        ]

        if not any(word in lower_message for word in booking_words):
            return None

        save_booking_state(session_id, {"step": "name"})

        return {
            "answer": "Sure! I can help you schedule an interview. What is your full name?",
            "booking_status": "collecting_details"
        }

    step = state["step"]

    # Collect name
    if step == "name":
        if len(message) < 2:
            return {
                "answer": "Please enter your full name.",
                "booking_status": "collecting_details"
            }

        state["name"] = message
        state["step"] = "email"
        save_booking_state(session_id, state)

        return {
            "answer": "Thank you! What is your email address?",
            "booking_status": "collecting_details"
        }

    # Collect email
    if step == "email":
        try:
            email = validate_email(
                message,
                check_deliverability=False
            ).normalized
        except EmailNotValidError:
            return {
                "answer": "That email address doesn't look valid. Please enter a valid email address.",
                "booking_status": "collecting_details"
            }

        state["email"] = email
        state["step"] = "date"
        save_booking_state(session_id, state)

        return {
            "answer": "What date would you prefer? Please use YYYY-MM-DD format, for example 2026-12-20.",
            "booking_status": "collecting_details"
        }

    # Collect date
    if step == "date":
        try:
            interview_date = date.fromisoformat(message)
        except ValueError:
            return {
                "answer": "Please enter the date in YYYY-MM-DD format.",
                "booking_status": "collecting_details"
            }

        state["interview_date"] = interview_date.isoformat()
        state["step"] = "time"
        save_booking_state(session_id, state)

        return {
            "answer": "What time would you prefer? Please use HH:MM format, for example 11:00.",
            "booking_status": "collecting_details"
        }

    # Collect time
    if step == "time":
        try:
            interview_time = time.fromisoformat(message)
        except ValueError:
            return {
                "answer": "Please enter the time in HH:MM format, for example 11:00.",
                "booking_status": "collecting_details"
            }

        state["interview_time"] = interview_time.isoformat()
        state["step"] = "confirmation"
        save_booking_state(session_id, state)

        return {
            "answer": (
                f"Please confirm your interview booking:\n"
                f"Name: {state['name']}\n"
                f"Email: {state['email']}\n"
                f"Date: {state['interview_date']}\n"
                f"Time: {state['interview_time']}\n\n"
                f"Reply YES to confirm or NO to cancel."
            ),
            "booking_status": "awaiting_confirmation"
        }

    # Confirm or cancel
    if step == "confirmation":
        if lower_message in ["yes", "yes please", "confirm", "confirmed"]:
            booking = Booking(
                name=state["name"],
                email=state["email"],
                interview_date=date.fromisoformat(state["interview_date"]),
                interview_time=time.fromisoformat(state["interview_time"])
            )

            db.add(booking)
            db.commit()
            db.refresh(booking)

            result = {
                "answer": f"Your interview has been booked successfully! Your booking ID is {booking.id}.",
                "booking_status": "confirmed",
                "booking_id": booking.id
            }

            clear_booking_state(session_id)
            return result

        if lower_message in ["no", "cancel", "no thanks"]:
            clear_booking_state(session_id)

            return {
                "answer": "Your interview booking has been cancelled. You can start again whenever you like.",
                "booking_status": "cancelled"
            }

        return {
            "answer": "Please reply YES to confirm or NO to cancel your booking.",
            "booking_status": "awaiting_confirmation"
        }

    return None


@router.post("/ask")
def chat(
    request: ChatRequest,
    db: Session = Depends(get_db)
):
    try:
        # Retrieve previous conversation from Redis
        previous_history = get_chat_history(request.session_id)

        # Check interview booking conversation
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
        retrieved_chunks = retrieve_relevant_chunks(
            request.question,
            top_k=3
        )

        if not retrieved_chunks:
            answer = "No relevant information was found in the uploaded documents."

            save_chat_message(request.session_id, "user", request.question)
            save_chat_message(request.session_id, "assistant", answer)

            return {
                "session_id": request.session_id,
                "question": request.question,
                "answer": answer,
                "sources": []
            }

        context = "\n\n".join(
            item["text"] for item in retrieved_chunks
        )

        # Include previous messages to support multi-turn questions
        history_context = "\n".join(
            f"{item['role']}: {item['content']}"
            for item in previous_history[-6:]
        )

        if history_context:
            context += "\n\nPrevious conversation:\n" + history_context

        answer = generate_answer(
            question=request.question,
            context=context
        )

        # Save current conversation in Redis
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
