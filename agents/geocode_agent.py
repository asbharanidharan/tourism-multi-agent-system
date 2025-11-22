import requests

def get_coordinates(place: str):
    url = "https://nominatim.openstreetmap.org/search"

    params = {
        "format": "json",
        "q": place,
        "limit": 1
    }

    headers = {
        "User-Agent": "tourism-project-student/1.0"
    }

    try:
        response = requests.get(url, params=params, headers=headers, timeout=15)

        # Safety check – sometimes Nominatim returns HTML (rate limit)
        if "application/json" not in response.headers.get("Content-Type", ""):
            print("ERROR: Nominatim returned HTML instead of JSON")
            print("RAW RESPONSE: ", response.text)  # debug output
            return None

        data = response.json()

        if not data:
            return None

        return float(data[0]["lat"]), float(data[0]["lon"])

    except Exception as e:
        print("Geocode Error:", e)
        return None
