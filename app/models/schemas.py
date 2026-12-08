
from datetime import date, time
from pydantic import BaseModel, EmailStr, Field


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1)
    session_id: str = "default"


class BookingRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    interview_date: date
    interview_time: time


class BookingResponse(BaseModel):
    message: str
    booking_id: int
    name: str
    email: str
    interview_date: date
    interview_time: time
