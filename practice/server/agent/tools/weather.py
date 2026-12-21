import json
from urllib.parse import urlencode
from urllib.request import urlopen

from pydantic import BaseModel

from agent.tools.tool import Tool


class WeatherArgs(BaseModel):
    city: str


def get_weather(args: WeatherArgs) -> str:
    search = urlencode({"name": args.city.strip(), "count": 1})
    city_url = f"https://geocoding-api.open-meteo.com/v1/search?{search}"

    try:
        with urlopen(city_url, timeout=5) as response:
            places = json.load(response).get("results", [])

        if not places:
            return f"Could not find {args.city}. Try adding the country."

        place = places[0]
        query = urlencode({
            "latitude": place["latitude"],
            "longitude": place["longitude"],
            "current": "temperature_2m,wind_speed_10m",
        })
        weather_url = f"https://api.open-meteo.com/v1/forecast?{query}"

        with urlopen(weather_url, timeout=5) as response:
            current = json.load(response)["current"]

        location = ", ".join(filter(None, (place["name"], place.get("country"))))
        temperature = current["temperature_2m"]
        wind = current["wind_speed_10m"]
        if temperature is None or wind is None:
            return f"Current weather is unavailable for {location}."

        return f"{location} is currently {temperature} °C with wind at {wind} km/h."
    except (OSError, ValueError, KeyError):
        return "Couldn't get current weather from Open-Meteo."


weather_tool = Tool(
    name="get_weather",
    description="Get current temperature and wind for a city.",
    args=WeatherArgs,
    execute=get_weather,
)