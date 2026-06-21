import csv
import io
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import and_

from db.session import get_db
from models import Booking, Resource, User, UserRole, BookingStatus
from schema import BookingCreate, BookingOut
from dependencies import get_current_user, RoleChecker

router = APIRouter(prefix="/bookings", tags=["Bookings"])


def check_resource_availability(db: Session, resource_id: int, start: datetime, end: datetime) -> bool:
    resource = db.query(Resource).filter(and_(Resource.id == resource_id, Resource.is_deleted == False)).first()
    if not resource:
        raise HTTPException(status_code=404, detail="Resource not found or removed")

    overlapping_booking = db.query(Booking).filter(
        and_(
            Booking.resource_id == resource_id,
            Booking.status.in_([BookingStatus.APPROVED, BookingStatus.PENDING]),
            Booking.start_time < end,
            Booking.end_time > start
        )
    ).first()

    return overlapping_booking is None


@router.get("/check-availability")
def verify_availability(
        resource_id: int, start_time: datetime, end_time: datetime, db: Session = Depends(get_db)
):
    if start_time >= end_time:
        raise HTTPException(status_code=400, detail="Time has to be greater than start")

    is_free = check_resource_availability(db, resource_id, start_time, end_time)
    return {"resource_id": resource_id, "available": is_free}


@router.post("/", response_model=BookingOut, status_code=status.HTTP_201_CREATED)
def create_booking(
        booking_data: BookingCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
):
    if not check_resource_availability(db, booking_data.resource_id, booking_data.start_time, booking_data.end_time):
        raise HTTPException(status_code=400, detail="This resource is not available")

    new_booking = Booking(
        user_id=current_user.id,
        resource_id=booking_data.resource_id,
        start_time=booking_data.start_time,
        end_time=booking_data.end_time,
        status=BookingStatus.PENDING
    )
    db.add(new_booking)
    db.commit()
    db.refresh(new_booking)
    return new_booking


@router.patch("/{booking_id}/status")
def update_booking_status(
        booking_id: int,
        status: BookingStatus,
        db: Session = Depends(get_db),
        _=Depends(RoleChecker([UserRole.ADMIN, UserRole.MANAGER]))
):
    booking = db.query(Booking).filter(Booking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")

    booking.status = status
    db.commit()
    return {"message": f"Booking status was successfully changed to {status}"}


@router.get("/history", response_model=list[BookingOut])
def get_booking_history(
        user_id: Optional[int] = Query(None),
        resource_id: Optional[int] = Query(None),
        limit: int = Query(20, ge=1),
        offset: int = Query(0, ge=0),
        db: Session = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    query = db.query(Booking)

    if current_user.role == UserRole.USER:
        query = query.filter(Booking.user_id == current_user.id)
    else:
        if user_id:
            query = query.filter(Booking.user_id == user_id)

    if resource_id:
        query = query.filter(Booking.resource_id == resource_id)

    return query.offset(offset).limit(limit).all()


@router.get("/export/csv")
def export_bookings_to_csv(
        db: Session = Depends(get_db),
        _=Depends(RoleChecker([UserRole.ADMIN, UserRole.MANAGER]))
):
    bookings = db.query(Booking).all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["ID", "User ID", "Resource ID", "Start Time", "End Time", "Status"])

    for b in bookings:
        writer.writerow(
            [b.id, b.user_id, b.resource_id, b.start_time.isoformat(), b.end_time.isoformat(), b.status.value])

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=bookings_export.csv"}
    )