# auth_backend.py
"""
FastAPI backend for authentication with phone-based 2FA (OTP).

Features
--------
- Sign up with: username, email, password, phone number
- Send OTP via SMS (Twilio) to verify phone at sign-up
- Login:
    1) User enters username + password
    2) Backend verifies password and sends OTP to stored phone
    3) User submits OTP to finish login
- Uses SQLite for storage (auth.db)

Endpoints
---------
POST /auth/signup/start
POST /auth/signup/verify
POST /auth/login/start
POST /auth/login/verify

Run with:
    uvicorn auth_backend:app --reload --port 8000
"""

from __future__ import annotations

import hashlib
import os
import random
import sqlite3
from datetime import datetime, timedelta
from typing import Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, EmailStr, constr
from twilio.rest import Client

DB_PATH = "auth.db"

# -------------------------------------------------------------------
# Twilio config (OTP SMS)
# -------------------------------------------------------------------
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")
TWILIO_FROM_NUMBER = os.getenv("TWILIO_FROM_NUMBER")

if not (TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN and TWILIO_FROM_NUMBER):
    print("⚠️ Twilio env vars not fully set. OTP sending will fail until configured.")

twilio_client: Optional[Client] = None
if TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN:
    try:
        twilio_client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
    except Exception as e:
        print("Error creating Twilio client:", e)
        twilio_client = None


# -------------------------------------------------------------------
# Utility functions
# -------------------------------------------------------------------
def hash_password(password: str) -> str:
    """Very simple hash for demo (DO NOT use in production)."""
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def generate_otp() -> str:
    """6-digit numeric OTP as string."""
    return f"{random.randint(100000, 999999)}"


def now_utc() -> datetime:
    return datetime.utcnow()


# -------------------------------------------------------------------
# Database setup
# -------------------------------------------------------------------
def init_db() -> None:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    # Users table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            phone TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            phone_verified INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        )
        """
    )

    # OTP table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS otp_codes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            code TEXT NOT NULL,
            purpose TEXT NOT NULL, -- 'signup' or 'login'
            expires_at TEXT NOT NULL,
            used INTEGER NOT NULL DEFAULT 0,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
        """
    )

    conn.commit()
    conn.close()


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


# -------------------------------------------------------------------
# Twilio SMS helper
# -------------------------------------------------------------------
def send_otp_sms(phone: str, code: str) -> None:
    if not twilio_client:
        print(f"⚠️ Twilio not configured. OTP for {phone}: {code}")
        return

    try:
        twilio_client.messages.create(
            body=f"Your MediTrack verification code is: {code}",
            from_=TWILIO_FROM_NUMBER,
            to=phone,
        )
    except Exception as e:
        print("Error sending SMS:", e)
        # In real app: raise error. Here, just log.


# -------------------------------------------------------------------
# Pydantic models (requests/responses)
# -------------------------------------------------------------------
class SignupStartRequest(BaseModel):
    username: constr(strip_whitespace=True, min_length=3, max_length=32)
    email: EmailStr
    password: constr(min_length=6)
    phone: constr(strip_whitespace=True, min_length=8)


class SignupVerifyRequest(BaseModel):
    username: str
    otp: str


class LoginStartRequest(BaseModel):
    username: str
    password: str


class LoginVerifyRequest(BaseModel):
    username: str
    otp: str


class AuthSuccessResponse(BaseModel):
    username: str
    message: str
    token: str  # simple fake token for frontend session


# -------------------------------------------------------------------
# Core DB operations
# -------------------------------------------------------------------
def get_user_by_username(username: str) -> Optional[sqlite3.Row]:
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE username = ?", (username,))
    row = cur.fetchone()
    conn.close()
    return row


def create_user(username: str, email: str, password_hash: str, phone: str) -> int:
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO users (username, email, phone, password_hash, phone_verified, created_at)
        VALUES (?, ?, ?, ?, 0, ?)
        """,
        (username, email, phone, password_hash, now_utc().isoformat()),
    )
    conn.commit()
    user_id = cur.lastrowid
    conn.close()
    return user_id


def store_otp(user_id: int, code: str, purpose: str, ttl_minutes: int = 10) -> None:
    expires = now_utc() + timedelta(minutes=ttl_minutes)
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO otp_codes (user_id, code, purpose, expires_at, used)
        VALUES (?, ?, ?, ?, 0)
        """,
        (user_id, code, purpose, expires.isoformat()),
    )
    conn.commit()
    conn.close()


def verify_and_consume_otp(username: str, code: str, purpose: str) -> bool:
    """
    Check if OTP is valid for given user & purpose; if yes, mark it used.
    """
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("SELECT id FROM users WHERE username = ?", (username,))
    row = cur.fetchone()
    if not row:
        conn.close()
        return False
    user_id = row["id"]

    cur.execute(
        """
        SELECT id, expires_at, used
        FROM otp_codes
        WHERE user_id = ? AND code = ? AND purpose = ? AND used = 0
        ORDER BY id DESC
        LIMIT 1
        """,
        (user_id, code, purpose),
    )
    otp_row = cur.fetchone()
    if not otp_row:
        conn.close()
        return False

    expires_at = datetime.fromisoformat(otp_row["expires_at"])
    if now_utc() > expires_at:
        conn.close()
        return False

    # Mark as used
    cur.execute("UPDATE otp_codes SET used = 1 WHERE id = ?", (otp_row["id"],))
    conn.commit()
    conn.close()
    return True


def mark_phone_verified(username: str) -> None:
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        "UPDATE users SET phone_verified = 1 WHERE username = ?",
        (username,),
    )
    conn.commit()
    conn.close()


# -------------------------------------------------------------------
# FastAPI app
# -------------------------------------------------------------------
app = FastAPI(title="MediTrack Auth Backend with 2FA")


@app.on_event("startup")
def on_startup():
    init_db()
    print("✅ auth.db initialized.")


# -------------------------- SIGNUP FLOW -----------------------------
@app.post("/auth/signup/start")
def signup_start(payload: SignupStartRequest):
    """
    Step 1: Create user & send OTP to their phone.

    Called by frontend when user submits the signup form.
    """
    existing = get_user_by_username(payload.username)
    if existing:
        raise HTTPException(status_code=400, detail="Username already exists.")

    # Also check for duplicate email
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT id FROM users WHERE email = ?", (payload.email,))
    if cur.fetchone():
        conn.close()
        raise HTTPException(status_code=400, detail="Email already registered.")
    conn.close()

    password_hash = hash_password(payload.password)
    user_id = create_user(
        username=payload.username,
        email=payload.email,
        phone=payload.phone,
        password_hash=password_hash,
    )

    # Generate OTP
    code = generate_otp()
    store_otp(user_id=user_id, code=code, purpose="signup")

    # Send OTP via SMS
    send_otp_sms(payload.phone, code)

    return {
        "status": "otp_sent",
        "message": "User created, OTP sent to phone. Please verify to complete registration.",
    }


@app.post("/auth/signup/verify", response_model=AuthSuccessResponse)
def signup_verify(payload: SignupVerifyRequest):
    """
    Step 2: Verify OTP for sign-up. Marks phone as verified and returns a token.
    """
    if not verify_and_consume_otp(payload.username, payload.otp, purpose="signup"):
        raise HTTPException(status_code=400, detail="Invalid or expired OTP.")

    mark_phone_verified(payload.username)

    # Create a simple fake token (hash of username + timestamp)
    token_seed = f"{payload.username}{now_utc().isoformat()}"
    token = hashlib.sha256(token_seed.encode("utf-8")).hexdigest()

    return AuthSuccessResponse(
        username=payload.username,
        message="Sign-up complete and phone verified.",
        token=token,
    )


# -------------------------- LOGIN FLOW ------------------------------
@app.post("/auth/login/start")
def login_start(payload: LoginStartRequest):
    """
    Step 1: Username + password. If OK, send OTP to user's registered phone.
    """
    user = get_user_by_username(payload.username)
    if not user:
        raise HTTPException(status_code=400, detail="User not found.")

    if user["password_hash"] != hash_password(payload.password):
        raise HTTPException(status_code=400, detail="Incorrect password.")

    if not user["phone_verified"]:
        raise HTTPException(
            status_code=400, detail="Phone not verified. Please sign up again."
        )

    # Generate OTP for login
    code = generate_otp()
    store_otp(user_id=user["id"], code=code, purpose="login")

    phone = user["phone"]
    send_otp_sms(phone, code)

    return {
        "status": "otp_sent",
        "message": "OTP sent to your registered phone number.",
    }


@app.post("/auth/login/verify", response_model=AuthSuccessResponse)
def login_verify(payload: LoginVerifyRequest):
    """
    Step 2: Verify OTP for login. If valid, return a token to frontend.
    """
    if not verify_and_consume_otp(payload.username, payload.otp, purpose="login"):
        raise HTTPException(status_code=400, detail="Invalid or expired OTP.")

    # Token can be JWT in real apps; here it's a simple hash
    token_seed = f"login-{payload.username}-{now_utc().isoformat()}"
    token = hashlib.sha256(token_seed.encode("utf-8")).hexdigest()

    return AuthSuccessResponse(
        username=payload.username,
        message="Login successful.",
        token=token,
    )
