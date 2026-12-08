
from datetime import date, time

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.database.models import Booking

router = APIRouter(
    prefix="/bookings",
    tags=["Interview Booking"]
)


class BookingRequest(BaseModel):
    name: str
    email: str
    interview_date: date
    interview_time: time


@router.post("/")
def create_booking(
    request: BookingRequest,
    db: Session = Depends(get_db)
):
    try:
        booking = Booking(
            name=request.name,
            email=request.email,
            interview_date=request.interview_date,
            interview_time=request.interview_time
        )

        db.add(booking)
        db.commit()
        db.refresh(booking)

        return {
            "message": "Interview booked successfully!",
            "booking_id": booking.id,
            "name": booking.name,
            "email": booking.email,
            "interview_date": str(booking.interview_date),
            "interview_time": str(booking.interview_time)
        }

    except Exception as error:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


@router.get("/")
def get_bookings(db: Session = Depends(get_db)):
    return db.query(Booking).all()
