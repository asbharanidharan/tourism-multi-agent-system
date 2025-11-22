from fastapi import FastAPI, Query
from pydantic import BaseModel
import requests
import re
from typing import Optional, Dict, Any

app = FastAPI(
    title="Chatbot Agent API",
    description="Handles NLP, intent detection, and formats responses from the Core Agent."
)

# Configure your backend base (the existing FastAPI service that exposes /tourism on Port 8000)
BACKEND_BASE = "http://127.0.0.1:8000"

class ChatRequest(BaseModel):
    text: str


def detect_intent_and_place(text: str):
    """Rule-based intent & place extractor.
    Returns (place, want_weather, want_places)
    """
    t = text.lower()

    # Intent detection
    want_weather = any(k in t for k in ["weather", "temperature", "temp", "rain", "forecast"]) 
    want_places = any(k in t for k in ["place", "visit", "attraction", "places", "things to do", "trip", "plan"]) 

    # If neither detected, assume both (default behavior)
    if not want_weather and not want_places:
        want_weather = True
        want_places = True

    # Place extraction: try several heuristics
    place = None
    # 1) "going to <Place>"
    m = re.search(r"going to\s+([A-Za-z .'-]+)", text, re.I)
    if m:
        place = m.group(1).strip()
    # 2) "to <Place>" (last occurrence)
    if not place:
        m = re.findall(r"to\s+([A-Za-z .'-]+)", text, re.I)
        if m:
            place = m[-1].strip()
    # 3) fallback: look for a capitalized word that is not the first word
    if not place:
        tokens = text.strip().split()
        if len(tokens) > 1:
            for token in reversed(tokens):
                candidate = token.strip('.,?')
                if candidate and candidate[0].isupper() and len(candidate) > 2:
                    place = candidate
                    break
    
    if place:
        # clean trailing phrases
        place = re.sub(r"\s+(please|please\.|thanks|,)$", "", place, flags=re.I).strip()
    return place, want_weather, want_places


def format_response(place: str, backend_json: Dict[str, Any], want_weather: bool, want_places: bool) -> str:
    """Format the structured data into a friendly, natural language reply with emojis."""
    
    # Use the resolved place name from the backend, fall back to user's input, and take the first part (city name)
    city = backend_json.get('place', place).split(',')[0].strip()
    
    parts = []
    
    # 1. Opening Greeting with Personality
    parts.append(f"👋 Hey there! I've checked the details for your trip to **{city}**.")
    
    # 2. Weather Section
    if want_weather:
        w = backend_json.get('weather')
        if w and isinstance(w, dict) and w.get('temperature') is not None:
            temp = w['temperature']
            precip = w.get('precipitation_probability')
            
            temp_c = round(float(temp))
            
            # Dynamic weather phrase based on temperature
            if temp_c > 30:
                weather_emoji = "☀️🔥"
                temp_phrase = f"It looks pretty hot! The current temperature is a scorching {temp_c}°C."
            elif temp_c < 15:
                weather_emoji = "🥶🧣"
                temp_phrase = f"It's a bit chilly! The temperature is only {temp_c}°C right now."
            else:
                weather_emoji = "🌡️"
                temp_phrase = f"The current temperature is a pleasant {temp_c}°C."

            weather_info = [weather_emoji, temp_phrase]
            
            if precip is not None and float(precip) > 0:
                precip_prob = int(float(precip))
                weather_info.append(f"There's a **{precip_prob}%** chance of rain ☔, so pack an umbrella!")
            
            parts.append(" ".join(weather_info))
        else:
            parts.append(f"🌡️ **Weather Update:** I couldn't fetch the current weather details for {city}.")

    # 3. Places Section
    if want_places:
        places = backend_json.get('tourism_spots')
        if places and isinstance(places, list) and len(places) > 0:
            # Format the list of places as requested by the assignment (one place per line)
            places_list = "\n".join([f"- {p}" for p in places[:5]])
            
            header = f"\n🏞️ **Top 5 Places to Visit:** Here are some must-see attractions in {city}:"
            
            parts.append(f"{header}\n{places_list}")
        else:
            parts.append(f"\n🗺️ **Places to Visit:** I couldn't find any specific tourist attractions nearby, but keep exploring {city}!")

    # 4. Closing Message
    parts.append("\n✨ Have a fantastic trip! Let me know if you need any other travel tips.")

    return "\n".join(parts)


@app.post("/chatbot")
def chatbot_endpoint(payload: ChatRequest):
    text = payload.text.strip()
    place, want_weather, want_places = detect_intent_and_place(text)

    if not place:
        return {"answer": "I couldn't detect the place you want to visit. Please mention the city (e.g., 'I'm going to London')."}

    # Call existing backend /tourism endpoint to reuse agents
    try:
        # Pass the intent flags to the core agent to potentially save resources
        params = {
            "place": place,
            "need_weather": want_weather,
            "need_places": want_places
        }
        resp = requests.get(f"{BACKEND_BASE}/tourism", params=params, timeout=20)
    except requests.RequestException:
        return {"answer": "❌ Error: The Core Agent server (Port 8000) is not responding. Please ensure it is running."}

    if resp.status_code != 200:
        return {"answer": f"❌ Backend Agent Error (Status {resp.status_code})."}

    backend_json = resp.json()

    # If backend reports error (unknown place)
    if backend_json.get('error') == 'PlaceNotFound':
        return {"answer": f"Oops! I'm sorry, I couldn't locate '{place}' on the map 🗺️. I don't think that place exists or I couldn't find coordinates for it. Can you try a different name or spelling?"}

    # Format the friendly, personalized response
    reply_text = format_response(place, backend_json, want_weather, want_places)
    
    # NOTE: Using 'answer' key to align with the frontend's expected output
    return {"answer": reply_text}


@app.get("/chatbot")
def chatbot_get(query: str = Query(..., description="User text input, e.g. 'I'm going to Bangalore'")):
    # Reuse the POST logic for the GET endpoint used by Streamlit
    return chatbot_endpoint(ChatRequest(text=query))