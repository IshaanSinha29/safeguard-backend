from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import SOSAlert, EmergencyContact, User
from schemas import SOSRequest, SOSResponse
from notifications import dispatch_sos_notifications

router = APIRouter(prefix="/sos", tags=["SOS Alerts"])


@router.post("/trigger", response_model=SOSResponse, status_code=201)
async def trigger_sos(payload: SOSRequest, db: Session = Depends(get_db)):
    """
    Trigger SOS alert:
    1. Save alert to DB
    2. Fetch emergency contacts
    3. Dispatch SMS + Email + WhatsApp via notification service
    """
    user = db.query(User).filter(User.id == payload.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    maps_link = f"https://www.google.com/maps?q={payload.latitude},{payload.longitude}"

    # Save to DB
    alert = SOSAlert(
        user_id=payload.user_id,
        latitude=payload.latitude,
        longitude=payload.longitude,
        maps_link=maps_link,
        status="sent",
    )
    db.add(alert)
    db.commit()
    db.refresh(alert)

    # Get contacts
    contacts = db.query(EmergencyContact).filter(
        EmergencyContact.user_id == payload.user_id,
        EmergencyContact.trusted == 1
    ).all()

    contact_list = [{"name": c.name, "phone": c.phone, "email": ""} for c in contacts]

    # Dispatch all notifications (SMS + Email + WhatsApp)
    result = await dispatch_sos_notifications(
        user_name=user.name,
        contacts=contact_list,
        maps_link=maps_link,
        latitude=payload.latitude,
        longitude=payload.longitude,
    )

    return SOSResponse(
        id=alert.id,
        user_id=alert.user_id,
        latitude=alert.latitude,
        longitude=alert.longitude,
        maps_link=alert.maps_link,
        status=alert.status,
        triggered_at=alert.triggered_at,
        sms_sent_to=result["sms_sent_to"],
    )


from pydantic import BaseModel as PydanticBase

class CheckinRequest(PydanticBase):
    user_id: int

@router.post("/checkin", tags=["SOS Alerts"])
async def safe_checkin(payload: CheckinRequest, db: Session = Depends(get_db)):
    """Notify contacts that user is safe"""
    user = db.query(User).filter(User.id == payload.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    contacts = db.query(EmergencyContact).filter(
        EmergencyContact.user_id == payload.user_id,
        EmergencyContact.trusted == 1
    ).all()

    message = f"✅ SAFE CHECK-IN\n{user.name} is safe and checking in.\nNo emergency — all is well!"
    phones = [c.phone for c in contacts]

    from notifications import send_sms
    await send_sms(phones, message)
    return {"message": "Safe check-in sent", "notified": len(phones)}


@router.patch("/resolve/{alert_id}", tags=["SOS Alerts"])
def resolve_sos(alert_id: int, db: Session = Depends(get_db)):
    """Mark an SOS alert as resolved"""
    alert = db.query(SOSAlert).filter(SOSAlert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert.status = "resolved"
    db.commit()
    return {"message": "Alert resolved"}


@router.get("/history/{user_id}", response_model=list[SOSResponse])
def get_sos_history(user_id: int, db: Session = Depends(get_db)):
    """Get all past SOS alerts for a user"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    alerts = db.query(SOSAlert).filter(
        SOSAlert.user_id == user_id
    ).order_by(SOSAlert.triggered_at.desc()).all()

    return [
        SOSResponse(
            id=a.id,
            user_id=a.user_id,
            latitude=a.latitude,
            longitude=a.longitude,
            maps_link=a.maps_link,
            status=a.status,
            triggered_at=a.triggered_at,
            sms_sent_to=[],
        )
        for a in alerts
    ]
