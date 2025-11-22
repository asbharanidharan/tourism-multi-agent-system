from fastapi import FastAPI
from agents.geocode_agent import get_coordinates
from agents.weather_agent import get_weather
from agents.places_agent import get_places

app = FastAPI()

@app.get("/")
async def home():
    return {"message": "Tourism Multi-Agent System is running!"}

@app.get("/tourism")
async def tourism(place: str):
    coords = get_coordinates(place)

    if coords is None:
        return {"error": f"Could not find coordinates for: {place}"}

    lat, lon = coords

    weather = get_weather(lat, lon)
    places = await get_places(lat, lon)

    return {
        "place": place,
        "weather": weather,
        "tourism_spots": places
    }

