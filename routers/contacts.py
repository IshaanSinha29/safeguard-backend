from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import EmergencyContact, User
from schemas import ContactCreate, ContactResponse

router = APIRouter(prefix="/contacts", tags=["Emergency Contacts"])


@router.post("/{user_id}", response_model=ContactResponse, status_code=201)
def add_contact(user_id: int, contact: ContactCreate, db: Session = Depends(get_db)):
    """Add an emergency contact for a user"""
    # Verify user exists
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    new_contact = EmergencyContact(
        user_id=user_id,
        name=contact.name,
        phone=contact.phone,
        trusted=1 if contact.trusted else 0,
    )
    db.add(new_contact)
    db.commit()
    db.refresh(new_contact)
    return new_contact


@router.get("/{user_id}", response_model=list[ContactResponse])
def get_contacts(user_id: int, db: Session = Depends(get_db)):
    """Get all emergency contacts for a user"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    return db.query(EmergencyContact).filter(EmergencyContact.user_id == user_id).all()


@router.delete("/{contact_id}", status_code=204)
def delete_contact(contact_id: int, db: Session = Depends(get_db)):
    """Delete an emergency contact by ID"""
    contact = db.query(EmergencyContact).filter(EmergencyContact.id == contact_id).first()
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")

    db.delete(contact)
    db.commit()
