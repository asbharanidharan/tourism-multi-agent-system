import httpx

async def get_places(lat, lon):
    overpass_url = "https://overpass-api.de/api/interpreter"

    query = f"""
    [out:json];
    node(around:3000,{lat},{lon})[tourism];
    out 5;
    """

    async with httpx.AsyncClient() as client:
        response = await client.get(overpass_url, params={"data": query})
        data = response.json()

    places = []
    for element in data.get("elements", []):
        name = element.get("tags", {}).get("name")
        if name:
            places.append(name)

    return places[:5]
