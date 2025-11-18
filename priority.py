# priority.py
"""
Backend logic for the triage demo (CLEAN REWRITE):

- Real-time hospitals via TomTom Places API (using your key or env var)
- Distance + ETA + estimated bus/taxi fares
- Appointment booking logic based on severity
- AI triage assistant using Ollama (local LLM) with a more human, warm tone
"""

from __future__ import annotations

import math
import os
from datetime import datetime, timedelta
from typing import List, Dict, Tuple

import requests

# -------------------------------------------------------------------
# CONFIG: TOMTOM + OLLAMA
# -------------------------------------------------------------------

# Your TomTom key (you can override via env var if you prefer)
TOMTOM_API_KEY = os.getenv("TOMTOM_API_KEY", "S6GidHNwFNusqPMPLkabIT2h9ynUMEiz")

# Try to import Ollama client (local LLM)
try:
    import ollama  # type: ignore

    OLLAMA_AVAILABLE = True
except Exception:
    ollama = None
    OLLAMA_AVAILABLE = False

# Change this to any model you have in `ollama list`
MODEL_NAME = "llama3"


# -------------------------------------------------------------------
# FALLBACK DEMO HOSPITAL DATA (Cheyenne) – used if TomTom fails
# -------------------------------------------------------------------
_DEMO_HOSPITALS: List[Dict] = [
    {
        "name": "Cheyenne Regional Medical Center - West",
        "rating": 2.7,
        "reviews": 449,
        "kind": "Hospital",
        "address": "214 E 23rd St, Cheyenne, WY",
        "open_hours": "Open 24 hours",
        "distance_km": 1.4,
        "eta_car_min": 4,
        "eta_bus_min": 11,
        "bus_fare": 1.75,
        "taxi_fare": 9.0,
        "public_transit_status": "Bus every 15 min",
    },
    {
        "name": "BestMed Urgent Care - Cheyenne",
        "rating": 4.3,
        "reviews": 263,
        "kind": "Urgent care center",
        "address": "3435 N College Dr Suite A, Cheyenne, WY",
        "open_hours": "Open · Closes 7 PM",
        "distance_km": 2.1,
        "eta_car_min": 6,
        "eta_bus_min": 15,
        "bus_fare": 1.75,
        "taxi_fare": 11.5,
        "public_transit_status": "Bus every 20 min",
    },
    {
        "name": "Cheyenne Regional Medical Center - East",
        "rating": 2.9,
        "reviews": 110,
        "kind": "Medical clinic",
        "address": "2600 E 18th St, Cheyenne, WY",
        "open_hours": "Open · Closes 7 PM",
        "distance_km": 2.6,
        "eta_car_min": 7,
        "eta_bus_min": 18,
        "bus_fare": 1.75,
        "taxi_fare": 13.0,
        "public_transit_status": "Bus every 25 min",
    },
    {
        "name": "Granite Rehabilitation and Wellness",
        "rating": 3.5,
        "reviews": 82,
        "kind": "Rehab center",
        "address": "3128 Boxelder Dr, Cheyenne, WY",
        "open_hours": "Open 24 hours",
        "distance_km": 4.0,
        "eta_car_min": 10,
        "eta_bus_min": 25,
        "bus_fare": 1.75,
        "taxi_fare": 17.0,
        "public_transit_status": "Bus every 30 min",
    },
]


# -------------------------------------------------------------------
# GEO / DISTANCE HELPERS
# -------------------------------------------------------------------
def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Return distance in km between two lat/lon points."""
    R = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)

    a = (
        math.sin(dphi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c


def _estimate_fares_and_eta(distance_km: float) -> Dict[str, float]:
    """
    Rough estimates for ETA and fares (city-agnostic):

    - Assume average car speed ~30 km/h
    - Bus time ~ 1.6x car time
    - Taxi fare ≈ $3 base + $1.7 per km
    - Bus fare ≈ flat $2.50

    This is just for prototype; real app can plug in Uber/Lyft APIs later.
    """
    distance_km = max(distance_km, 0.3)  # avoid zeros
    car_eta_min = (distance_km / 30.0) * 60.0
    bus_eta_min = car_eta_min * 1.6
    taxi_fare = 3.0 + 1.7 * distance_km
    bus_fare = 2.5

    return {
        "eta_car_min": int(round(car_eta_min)),
        "eta_bus_min": int(round(bus_eta_min)),
        "taxi_fare": round(taxi_fare, 2),
        "bus_fare": round(bus_fare, 2),
    }


# -------------------------------------------------------------------
# TOMTOM INTEGRATION – REAL-TIME HOSPITAL LOOKUP
# -------------------------------------------------------------------
def _fetch_hospitals_from_tomtom(location: str, max_results: int = 6) -> List[Dict]:
    """
    Use TomTom Search API to get nearby hospitals for a given location string.

    Flow:
        1) Geocode the text location -> lat/lon
        2) Search POIs of category "hospital" near that point
        3) Build hospital cards compatible with app.py UI

    Returns [] if anything fails (caller will fall back to Cheyenne demo data).
    """
    if not TOMTOM_API_KEY or not location:
        return []

    try:
        # STEP 1 – Geocode location (e.g. "chicago downtown")
        geocode_url = (
            f"https://api.tomtom.com/search/2/geocode/{location}.json"
            f"?key={TOMTOM_API_KEY}"
        )
        geo_resp = requests.get(geocode_url, timeout=6)
        geo_data = geo_resp.json()
        results = geo_data.get("results", [])
        if not results:
            return []

        origin_pos = results[0]["position"]
        origin_lat = origin_pos["lat"]
        origin_lon = origin_pos["lon"]

        # STEP 2 – Hospital POI search near that location
        search_url = (
            "https://api.tomtom.com/search/2/poiSearch/hospital.json"
            f"?lat={origin_lat}&lon={origin_lon}"
            f"&radius=6000&limit={max_results}"
            f"&key={TOMTOM_API_KEY}"
        )
        search_resp = requests.get(search_url, timeout=6)
        search_data = search_resp.json()
        pois = search_data.get("results", [])

        hospitals: List[Dict] = []

        for item in pois:
            poi = item.get("poi", {})
            address = item.get("address", {})
            position = item.get("position", {})

            name = poi.get("name", "Unknown Hospital")
            categories = poi.get("categories", [])
            kind = categories[0] if categories else "Hospital"
            addr_str = address.get("freeformAddress", "Address not available")

            lat = position.get("lat", origin_lat)
            lon = position.get("lon", origin_lon)

            distance_km = _haversine_km(origin_lat, origin_lon, lat, lon)
            estimates = _estimate_fares_and_eta(distance_km)

            hospital = {
                "name": name,
                "rating": 0.0,  # TomTom free tier does not provide ratings
                "reviews": 0,
                "kind": kind,
                "address": addr_str,
                "open_hours": "Hours not provided (TomTom free tier)",
                "distance_km": round(distance_km, 2),
                "eta_car_min": estimates["eta_car_min"],
                "eta_bus_min": estimates["eta_bus_min"],
                "bus_fare": estimates["bus_fare"],
                "taxi_fare": estimates["taxi_fare"],
                "public_transit_status": "ETA estimated from distance (demo)",
            }
            hospitals.append(hospital)

        return hospitals
    except Exception:
        return []


# -------------------------------------------------------------------
# PUBLIC HOSPITAL API FOR app.py
# -------------------------------------------------------------------
def get_hospitals(location: str, severity: str) -> List[Dict]:
    """
    Main entry for hospital lookup.

    Behaviour:
    - Try TomTom real-time hospitals around `location`.
    - If that fails or returns nothing -> fall back to Cheyenne demo data.
    - Then sort list depending on severity:
        * High  -> fastest car ETA
        * Medium-> combined ETA (car + bus)
        * Low   -> cheapest bus fare, then rating
    """
    hospitals = _fetch_hospitals_from_tomtom(location, max_results=6)

    if not hospitals:
        # Fallback to static demo data
        hospitals = list(_DEMO_HOSPITALS)

    # Sort by severity
    if severity == "High (Severe)":
        hospitals.sort(
            key=lambda h: (h.get("eta_car_min", 9999), -h.get("rating", 0.0))
        )
    elif severity == "Medium":
        hospitals.sort(
            key=lambda h: (
                h.get("eta_car_min", 9999) + h.get("eta_bus_min", 9999),
                -h.get("rating", 0.0),
            )
        )
    else:  # Low
        hospitals.sort(
            key=lambda h: (h.get("bus_fare", 9999.0), -h.get("rating", 0.0))
        )

    return hospitals


def get_demo_hospitals(location: str, severity: str) -> List[Dict]:
    """
    Backwards-compatible name for app.py.

    Under the hood it now fetches real-time hospitals via TomTom when possible.
    """
    return get_hospitals(location, severity)


# -------------------------------------------------------------------
# APPOINTMENT BOOKING LOGIC
# -------------------------------------------------------------------
def _suggest_slot_time(severity: str) -> datetime:
    now = datetime.now()
    if severity == "High (Severe)":
        return now + timedelta(minutes=30)
    elif severity == "Medium":
        return now + timedelta(hours=3)
    else:
        return now + timedelta(days=1, hours=2)


def book_slot(hospital: Dict, severity: str) -> Tuple[str, bool]:
    """
    Simulate an appointment booking.

    Returns:
        (message_for_patient, flag_for_doctor_dashboard)
    """
    slot_time = _suggest_slot_time(severity)
    slot_str = slot_time.strftime("%Y-%m-%d %H:%M")

    if severity == "High (Severe)":
        label = "emergency slot"
        doctor_flag = True
    elif severity == "Medium":
        label = "high-priority appointment"
        doctor_flag = True
    else:
        label = "routine appointment"
        doctor_flag = False

    msg = (
        f"✅ A **{label}** has been reserved at **{hospital['name']}** on **{slot_str}** "
        "(demo only, no real booking made).\n\n"
        "Your details will appear in the hospital's system so staff can see your "
        "self-reported severity and triage notes."
    )
    return msg, doctor_flag


# -------------------------------------------------------------------
# AI TRIAGE / NAVIGATION LOGIC
# -------------------------------------------------------------------
def _fallback_rule_based_reply(
    severity: str,
    user_message: str,
    hospitals: List[Dict],
) -> str:
    """
    Simple, deterministic backup if Ollama is not installed / running.
    """
    bullets: List[str] = []

    if severity == "High (Severe)":
        bullets.append(
            "• Your severity is **high**. If you have chest pain, trouble breathing, "
            "heavy bleeding, or feel faint, call emergency services immediately."
        )
        if hospitals:
            h = hospitals[0]
            bullets.append(
                "• Fastest option nearby seems to be **"
                + h["name"]
                + f"** (~{h.get('eta_car_min', '?')} min by car, "
                f"~${h.get('taxi_fare', 0):.0f} taxi)."
            )
        bullets.append(
            "• Prefer **ambulance or taxi** over public transport so doctors can see you faster."
        )
    elif severity == "Medium":
        bullets.append(
            "• Your severity is **medium**. You should see a doctor **today or tomorrow**."
        )
        if hospitals:
            h = max(hospitals, key=lambda x: x.get("rating", 0.0))
            bullets.append(
                "• Consider **"
                + h["name"]
                + f"** – among the better-rated options ({h.get('rating', 0.0)}★)."
            )
        bullets.append(
            "• Public transport is okay if you feel stable; if symptoms worsen, "
            "switch to taxi or call emergency services."
        )
    else:
        bullets.append(
            "• Severity is **low**, so a **routine appointment** with any nearby clinic is reasonable."
        )
        if hospitals:
            h = min(hospitals, key=lambda x: x.get("bus_fare", 9999.0))
            bullets.append(
                "• Cheapest option by bus looks like **"
                + h["name"]
                + f"** (~${h.get('bus_fare', 0.0):.2f})."
            )
        bullets.append("• If symptoms suddenly worsen, upgrade to an urgent / emergency visit.")

    bullets.append(
        "• This is only navigation guidance, **not medical advice or diagnosis**. "
        "If you are scared or feel unsafe, contact emergency services."
    )

    if user_message.strip():
        bullets.insert(0, "You said: “" + user_message.strip() + "”\n")
    return "\n".join(bullets)


def ai_triage(
    severity: str,
    user_message: str,
    hospitals: List[Dict],
    location: str,
) -> str:
    """
    Reply as an AI triage navigator with a more human, warm tone.

    - If Ollama is available, send a structured prompt to the local model.
    - Otherwise, fall back to a simple rule-based response.
    """
    if not OLLAMA_AVAILABLE:
        return _fallback_rule_based_reply(severity, user_message, hospitals)

    # Build structured hospitals summary for the model (not shown directly to user)
    hospitals_text: List[str] = []
    for i, h in enumerate(hospitals, start=1):
        line = (
            f"{i}. {h['name']} – {h.get('rating', 0.0)}★, "
            f"{h.get('distance_km', '?')} km away, "
            f"{h.get('eta_car_min', '?')} min by car, "
            f"{h.get('eta_bus_min', '?')} min by bus, "
            f"bus ≈ ${h.get('bus_fare', 0.0):.2f}, "
            f"taxi ≈ ${h.get('taxi_fare', 0.0):.2f}."
        )
        hospitals_text.append(line)

    hospital_block = "\n".join(hospitals_text) if hospitals_text else "No hospitals found."

    system_prompt = (
        "You are 'MediTrack Assistant', an AI that helps patients navigate where to go for care.\n"
        "Tone + style:\n"
        "- Warm, calm, human and reassuring.\n"
        "- Talk directly to the person as 'you', like a kind nurse or friend.\n"
        "- Avoid sounding robotic or repetitive; keep it natural and concise.\n"
        "- Use short paragraphs, and a few bullet points when helpful.\n\n"
        "Clinical boundaries:\n"
        "- You are NOT a doctor and you do NOT diagnose or prescribe treatments.\n"
        "- You NEVER say that something is definitely safe or definitely fine.\n"
        "- You gently encourage emergency services (like 911) if anything sounds life-threatening.\n\n"
        "Triage guidance:\n"
        "- Map the situation to: emergency room (ER), urgent care, or routine clinic.\n"
        "- Consider the severity flag (low / medium / high) as a strong hint, but still speak cautiously.\n"
        "- Mention trade-offs: faster but more expensive (taxi/ambulance) vs. cheaper (bus/walking).\n"
        "- If the hospital list looks like a different city (demo data), say that it's example data and give city-agnostic advice.\n\n"
        "Output format:\n"
        "1) Start with one short empathetic sentence (e.g. 'Thanks for sharing what's going on.').\n"
        "2) Briefly say whether this sounds more like ER, urgent care, or routine clinic.\n"
        "3) Give a small, practical set of options in bullets (1–4 bullets max).\n"
        "4) One simple 'next step' recommendation.\n"
        "5) End with a clear disclaimer that this is just guidance, not medical advice.\n"
        "Do NOT repeat the full question verbatim unless it is very short. Summarise instead.\n"
    )

    user_prompt = (
        "Severity flag from the app: " + severity + "\n"
        "Stored app location: " + (location or "unknown") + "\n\n"
        "Hospitals currently shown in the UI (may be real-time or demo data):\n"
        + hospital_block
        + "\n\n"
        "Patient's message:\n"
        + (user_message or "").strip()
        + "\n\n"
        "Remember: be kind, human, and supportive. Keep it under about 200–250 words."
    )

    try:
        result = ollama.chat(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
        content = result.get("message", {}).get("content", "").strip()
        if not content:
            return _fallback_rule_based_reply(severity, user_message, hospitals)
        return content
    except Exception:
        return _fallback_rule_based_reply(severity, user_message, hospitals)
