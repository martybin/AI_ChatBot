import requests
from pydantic import BaseModel, Field
from langchain_core.tools import tool


class WeatherInput(BaseModel):
    city: str = Field(description="City name in English", min_length=2, max_length=100)

@tool(args_schema=WeatherInput)
def get_weather(city: str) -> dict:
    """Get current weather information for a city."""
    geo_response = requests.get(
        "https://geocoding-api.open-meteo.com/v1/search",
        params={
            "name": city,
            "count": 1,
            "language": "en"
        },
        timeout=10
    )

    geo_response.raise_for_status()
    locations = geo_response.json().get("results", [])
    if not locations:
        return {
            "success": False,
            "error": "City not found"
        }

    location = locations[0]
    latitude = location["latitude"]
    longitude = location["longitude"]
    weather_response = requests.get(
        "https://api.open-meteo.com/v1/forecast",
        params={
            "latitude": latitude,
            "longitude": longitude,
            "current": (
                "temperature_2m,"
                "relative_humidity_2m,"
                "wind_speed_10m"
            )
        },
        timeout=10
    )

    weather_response.raise_for_status()
    current = weather_response.json()["current"]
    return {
        "success": True,
        "city": location["name"],
        "country": location.get("country"),
        "temperature_c": current["temperature_2m"],
        "humidity_percent": current["relative_humidity_2m"],
        "wind_speed_kmh": current["wind_speed_10m"]
    }
