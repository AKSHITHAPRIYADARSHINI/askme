# auth.py
"""
Simple login / sign-up + location permission module for Streamlit.

Features
--------
- Sign up with username + email + password
- Login with username + password
- User data stored in a local JSON file (prototype only, NOT for production)
- Every time a user logs in, they must confirm / turn on location.
- Once location is turned on in the session, the pop-up disappears.

Usage (in app.py)
-----------------
from auth import init_auth_state, auth_page, location_popup

init_auth_state()
if not st.session_state["authenticated"]:
    auth_page()
    st.stop()   # don't show rest of app until logged in

# after this point user is logged in
location_popup()  # enforce location each login
"""

import json
import hashlib
from pathlib import Path
from typing import Dict

import streamlit as st

USERS_FILE = Path("users.json")


# -------------------------------------------------------------------
# Helpers: user storage + password hashing
# -------------------------------------------------------------------
def _hash_password(password: str) -> str:
    """Cheap hash for demo only – DO NOT use in production."""
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def _load_users() -> Dict[str, dict]:
    if not USERS_FILE.exists():
        return {}
    try:
        data = json.loads(USERS_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _save_users(users: Dict[str, dict]) -> None:
    USERS_FILE.write_text(json.dumps(users, indent=2), encoding="utf-8")


# -------------------------------------------------------------------
# Session state initialisation
# -------------------------------------------------------------------
def init_auth_state() -> None:
    defaults = {
        "authenticated": False,
        "current_user": None,
        "location_enabled": False,
        "location": "",
    }
    for k, v in defaults.items():
        st.session_state.setdefault(k, v)


# -------------------------------------------------------------------
# Location permission popup
# -------------------------------------------------------------------
def location_popup() -> None:
    """
    Ask for location permission after login.

    - If session_state["location_enabled"] is False, show a "turn on location" panel.
    - Once user confirms, set location_enabled=True and store a rough location string.
    """
    if st.session_state.get("location_enabled"):
        # nothing to do
        return

    with st.container(border=True):
        st.warning(
            "📍 **Location needed**\n\n"
            "To suggest nearby hospitals and transport options we need your approximate "
            "location (city / area). You can change this later."
        )

        loc = st.text_input(
            "Your city / neighbourhood",
            value=st.session_state.get("location", ""),
            key="location_input_popup",
        )
        consent = st.checkbox(
            "I allow the app to use this location to show nearby hospitals.",
            key="location_consent_popup",
        )

        cols = st.columns(2)
        if cols[0].button("Turn on location", key="location_enable_btn"):
            if not loc.strip():
                st.error("Please enter at least your city / area.")
            elif not consent:
                st.error("Please tick the consent checkbox.")
            else:
                st.session_state["location"] = loc.strip()
                st.session_state["location_enabled"] = True
                st.success("Location has been turned on for this session.")
        cols[1].info("You can continue, but recommendations may be less accurate.")


# -------------------------------------------------------------------
# Authentication UI
# -------------------------------------------------------------------
def auth_page() -> None:
    """
    Render login / sign-up UI.

    After successful login / sign-up:
    - st.session_state['authenticated'] = True
    - st.session_state['current_user'] = username
    - Location popup is automatically shown.
    """
    st.title("🔐 Login / Sign up")

    users = _load_users()

    tabs = st.tabs(["Login", "Sign up"])

    # -------------------------- LOGIN TAB ---------------------------
    with tabs[0]:
        st.subheader("Login")

        login_username = st.text_input("Username", key="login_username")
        login_password = st.text_input(
            "Password", type="password", key="login_password"
        )

        if st.button("Login", key="login_button"):
            if not login_username or not login_password:
                st.error("Please enter both username and password.")
            elif login_username not in users:
                st.error("User not found. Please sign up first.")
            else:
                user = users[login_username]
                if user["password_hash"] != _hash_password(login_password):
                    st.error("Incorrect password.")
                else:
                    st.success(f"Welcome back, {login_username}!")
                    st.session_state["authenticated"] = True
                    st.session_state["current_user"] = login_username
                    # reset location requirement for each login
                    st.session_state["location_enabled"] = False

    # -------------------------- SIGN-UP TAB -------------------------
    with tabs[1]:
        st.subheader("Create an account")

        su_username = st.text_input("Choose a username", key="signup_username")
        su_email = st.text_input("Email", key="signup_email")
        su_password = st.text_input(
            "Password", type="password", key="signup_password"
        )
        su_password2 = st.text_input(
            "Confirm password", type="password", key="signup_password2"
        )

        if st.button("Sign up", key="signup_button"):
            if not su_username or not su_email or not su_password:
                st.error("All fields are required.")
            elif su_username in users:
                st.error("That username is already taken.")
            elif su_password != su_password2:
                st.error("Passwords do not match.")
            else:
                users[su_username] = {
                    "email": su_email,
                    "password_hash": _hash_password(su_password),
                }
                _save_users(users)
                st.success("Account created! You are now logged in.")
                st.session_state["authenticated"] = True
                st.session_state["current_user"] = su_username
                # New login ⇒ ask for location
                st.session_state["location_enabled"] = False

    # ----------------------------------------------------------------
    # If user is authenticated in this session, immediately ask for
    # location permission here (so even the login page can handle it).
    # ----------------------------------------------------------------
    if st.session_state.get("authenticated"):
        st.markdown("---")
        st.header("Step 2: Turn on location")
        location_popup()
