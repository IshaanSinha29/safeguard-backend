from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from dotenv import load_dotenv

from database import engine, Base, get_db
from models import User
from schemas import UserCreate, UserResponse
from routers import contacts, sos, auth

load_dotenv()

# Create all DB tables on startup
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="SafeGuard API",
    description="Backend API for SafeGuard — Personal Safety App with SOS alerts, emergency contacts, location tracking",
    version="1.0.0",
)

# Allow requests from the React Native app (any origin in dev)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register feature routers
app.include_router(auth.router)
app.include_router(contacts.router)
app.include_router(sos.router)


# ── Health Check ──────────────────────────────────────────────

@app.get("/", tags=["Health"])
def root():
    return {"status": "ok", "message": "SafeGuard API is running"}


# ── User Routes ───────────────────────────────────────────────

@app.post("/users", response_model=UserResponse, status_code=201, tags=["Users"])
def create_user(payload: UserCreate, db: Session = Depends(get_db)):
    """Register a new user. Returns existing user if phone already registered."""
    existing = db.query(User).filter(User.phone == payload.phone).first()
    if existing:
        return existing
    user = User(name=payload.name, phone=payload.phone)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@app.get("/users/{user_id}", response_model=UserResponse, tags=["Users"])
def get_user(user_id: int, db: Session = Depends(get_db)):
    """Get a user by ID"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user
