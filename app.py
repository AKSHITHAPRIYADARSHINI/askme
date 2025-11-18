# app.py
"""
Integrated app:
- Login / Sign up (auth.py)
- Location permission popup (auth.py)
- Image upload + severity selection
- Hospital navigation + AI assistant (priority.py)
"""

import streamlit as st
from PIL import Image

from priority import (
    get_demo_hospitals,
    ai_triage,
    book_slot,
)

from auth import (
    init_auth_state,
    auth_page,
    location_popup,
)

st.set_page_config(page_title="AI Triage Navigator", layout="wide")


# ---------------------------------------------------------------------
# TRIAGE UI HELPERS (separate from auth state)
# ---------------------------------------------------------------------
def init_triage_state():
    """Initialize triage-related keys so we don't get KeyErrors."""
    defaults = {
        "step": 1,
        "severity": "Low",
        "hospitals": [],
        "ai_panel_open": False,
        "chat_history": [],
        "selected_hospital_name": None,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def severity_banner(severity: str):
    """Show a colored banner depending on severity."""
    if severity == "High (Severe)":
        st.error(
            "🚨 **High severity detected.** Please seek emergency care as soon as possible. "
            "Consider calling an ambulance or going to the nearest ER."
        )
    elif severity == "Medium":
        st.warning(
            "⚠️ **Medium priority.** You should see a doctor soon (today or tomorrow) "
            "to prevent the issue from getting worse."
        )
    else:
        st.info(
            "✅ **Low priority.** This looks non-urgent. You can book a routine appointment "
            "with any nearby clinic if you still feel worried."
        )


def hospital_card(h: dict):
    """Render a single hospital card similar to Google Maps list view."""
    with st.container(border=True):
        top_cols = st.columns([4, 1.5])
        with top_cols[0]:
            st.markdown(f"### {h['name']}")
            rating_line = f"⭐ {h.get('rating', 0):.1f} ({h.get('reviews', 0)} reviews) · {h['kind']}"
            st.markdown(rating_line)
            st.caption(h["address"])
            st.caption(h["open_hours"])
        with top_cols[1]:
            st.markdown(f"**{h['distance_km']} km • {h['eta_car_min']} min by car**")
            st.caption(f"Bus: {h['eta_bus_min']} min · ~${h['bus_fare']:.2f}")
            st.caption(f"Taxi: ~${h['taxi_fare']:.2f}")
            st.caption(f"Transit: {h['public_transit_status']}")


# ---------------------------------------------------------------------
# STEP 1 – IMAGE + SEVERITY
# ---------------------------------------------------------------------
def step1():
    st.title("🩺 AI Triage & Hospital Navigator (Prototype)")
    st.markdown(
        "Upload a photo (for now just for context), then choose how severe things feel. "
        "On the next screen we'll show nearby hospitals, fares, and an optional AI assistant."
    )

    uploaded = st.file_uploader(
        "Upload a symptom / wound image (optional)", type=["png", "jpg", "jpeg"]
    )
    if uploaded is not None:
        img = Image.open(uploaded)
        st.image(
            img,
            caption="Uploaded image (demo only, not analysed yet)",
            use_column_width=True,
        )

    st.markdown("#### 1️⃣ How urgent does it feel right now?")
    severity = st.radio(
        "Select severity (the AI assistant will use this later):",
        ["Low", "Medium", "High (Severe)"],
        index=["Low", "Medium", "High (Severe)"].index(st.session_state["severity"]),
    )
    st.session_state["severity"] = severity

    # Use location from auth/location_popup as default
    st.markdown("#### 2️⃣ Where are you right now?")
    current_loc = st.session_state.get("location", "")
    st.session_state["location"] = st.text_input(
        "City / neighbourhood (for demo only – no real GPS yet)",
        value=current_loc,
    )

    if st.button("Show nearby care options →"):
        st.session_state["step"] = 2
        st.rerun()


# ---------------------------------------------------------------------
# STEP 2 – HOSPITAL LIST + AI + APPOINTMENT BOOKING
# ---------------------------------------------------------------------
def step2():
    st.title("🏥 Care options near you")

    # 🔙 BACK BUTTON – go back to image/severity screen to change image or severity
    if st.button("← Back to image & severity"):
        st.session_state["step"] = 1
        st.rerun()

    severity = st.session_state["severity"]
    location = st.session_state.get("location", "")

    # Banner
    severity_banner(severity)

    # Fetch hospitals sorted by ETA / severity
    hospitals = get_demo_hospitals(location, severity)
    st.session_state["hospitals"] = hospitals

    left, right = st.columns([2, 1])

    # --------------------------- LEFT: HOSPITAL CARDS ---------------------------
    with left:
        st.subheader(f"Nearby hospitals / clinics around {location or 'your area'}")
        st.caption("Data is real-time via TomTom when available; fares and times are approximate.")

        if not hospitals:
            st.write("No hospitals found for this area.")
        else:
            for h in hospitals:
                hospital_card(h)

        # Severity-dependent buttons
        st.markdown("---")
        st.subheader("Next actions")

        ask_ai_clicked = False
        emergency_clicked = False
        book_clicked = False

        if severity == "High (Severe)":
            c1, c2, c3 = st.columns(3)
            emergency_clicked = c1.button("🚑 Call ambulance (demo)")
            book_clicked = c2.button("📅 Emergency slot")
            ask_ai_clicked = c3.button("🤖 Ask AI assistant")
        elif severity == "Medium":
            c1, c2 = st.columns(2)
            book_clicked = c1.button("📅 High-priority appointment")
            ask_ai_clicked = c2.button("🤖 Ask AI assistant")
        else:  # Low
            c1, c2 = st.columns(2)
            book_clicked = c1.button("📅 Routine appointment")
            ask_ai_clicked = c2.button("🤖 Ask AI assistant")

        # Handle button behaviours
        if emergency_clicked:
            nearest = hospitals[0] if hospitals else None
            if nearest:
                st.success(
                    f"Ambulance request sent to **{nearest['name']}** (simulated). "
                    "Staff will review triage notes on their side."
                )
            else:
                st.success("Ambulance request placed (simulated).")

        # Booking flow (simplified)
        if book_clicked and hospitals:
            st.markdown("##### Choose a hospital to book at")
            names = [h["name"] for h in hospitals]
            default_index = 0
            if st.session_state.get("selected_hospital_name") in names:
                default_index = names.index(st.session_state["selected_hospital_name"])

            chosen_name = st.selectbox(
                "Hospital / clinic",
                names,
                index=default_index,
                key="book_hospital_select",
            )
            st.session_state["selected_hospital_name"] = chosen_name

            if st.button("Confirm booking (demo)"):
                chosen = next(h for h in hospitals if h["name"] == chosen_name)
                msg, doctor_flag = book_slot(chosen, severity)
                st.success(msg)
                if doctor_flag:
                    st.info(
                        "👩‍⚕️ On the doctor's dashboard this visit will be "
                        "**flagged for urgent review** based on your severity and symptoms."
                    )

        # Toggle AI panel
        if ask_ai_clicked:
            st.session_state["ai_panel_open"] = True

    # --------------------------- RIGHT: AI ASSISTANT ---------------------------
    with right:
        st.subheader("🤖 AI Care Assistant")
        st.caption(
            "Runs on a local Ollama model if available (e.g. `llama3`).\n"
            "Helps you pick a hospital, estimate costs, and understand urgency.\n"
            "_Not a replacement for a doctor or emergency services._"
        )

        if not st.session_state.get("ai_panel_open"):
            st.info("Click **“Ask AI assistant”** on the left to start a chat.")
            return

        # Initialise chat history on first open
        if not st.session_state["chat_history"]:
            intro = (
                "Hi, I'm your MediTrack assistant.\n\n"
                f"I can see that your self-reported severity is **{severity}** "
                f"and you're around **{location or 'your area'}**.\n"
                "You can ask me things like:\n"
                "- *Is this more urgent care or routine clinic level?*\n"
                "- *Which option is fastest but not too expensive?*\n"
                "- *Is it okay if I go by bus instead of taxi?*\n\n"
                "Remember: this is guidance only, not medical advice."
            )
            st.session_state["chat_history"].append(("assistant", intro))

        # Show chat bubbles
        for role, msg in st.session_state["chat_history"]:
            if role == "user":
                st.markdown(f"**You:** {msg}")
            else:
                st.markdown(f"**AI:** {msg}")

        user_msg = st.text_area(
            "Type your question",
            key="ai_input_text",
            height=120,
            placeholder="Example: Which hospital is fastest but not too expensive near Chicago downtown?",
        )

        send_col, clear_col = st.columns(2)
        if send_col.button("Send", key="ai_send_button"):
            if user_msg.strip():
                st.session_state["chat_history"].append(("user", user_msg))
                with st.spinner("Thinking..."):
                    reply = ai_triage(
                        severity=severity,
                        user_message=user_msg,
                        hospitals=hospitals,
                        location=location,
                    )
                st.session_state["chat_history"].append(("assistant", reply))
                st.rerun()

        if clear_col.button("Clear chat"):
            st.session_state["chat_history"] = []
            st.rerun()


# ---------------------------------------------------------------------
# MAIN ENTRY POINT
# ---------------------------------------------------------------------
def main():
    # 1️⃣ Initialize auth + triage state
    init_auth_state()
    init_triage_state()

    # 2️⃣ Sidebar account / logout UI
    st.sidebar.title("Account")
    if st.session_state.get("authenticated"):
        st.sidebar.write(f"Logged in as **{st.session_state['current_user']}**")
        if st.sidebar.button("Logout"):
            for k in ["authenticated", "current_user", "location_enabled", "location"]:
                if k in st.session_state:
                    st.session_state[k] = False if k != "current_user" else None
            st.session_state["step"] = 1
            st.session_state["ai_panel_open"] = False
            st.session_state["chat_history"] = []
            st.rerun()
    else:
        st.sidebar.info("Please log in to continue.")

    # 3️⃣ If not authenticated yet → show login/signup and stop
    if not st.session_state["authenticated"]:
        auth_page()
        return

    # 4️⃣ Enforce location popup on every fresh login
    if not st.session_state.get("location_enabled", False):
        location_popup()
        return

    # 5️⃣ After auth + location → triage flow
    if st.session_state["step"] == 1:
        step1()
    else:
        step2()


if __name__ == "__main__":
    main()
