from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base


class User(Base):
    """Represents an app user"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    phone = Column(String, unique=True, nullable=False)
    email = Column(String, unique=True, nullable=True)
    hashed_password = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    contacts = relationship("EmergencyContact", back_populates="user", cascade="all, delete")
    sos_alerts = relationship("SOSAlert", back_populates="user", cascade="all, delete")


class EmergencyContact(Base):
    """Emergency contacts saved by a user"""
    __tablename__ = "emergency_contacts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String, nullable=False)
    phone = Column(String, nullable=False)
    trusted = Column(Integer, default=1)  # 1 = trusted, 0 = not trusted
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="contacts")


class SOSAlert(Base):
    """SOS alerts triggered by a user"""
    __tablename__ = "sos_alerts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    maps_link = Column(String, nullable=False)
    status = Column(String, default="sent")   # sent | resolved
    triggered_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="sos_alerts")
