import json
import requests

WEATHER_CODES = {
    0: "Clear sky", 1: "Mostly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Fog", 51: "Light drizzle", 61: "Light rain", 63: "Moderate rain",
    65: "Heavy rain", 80: "Rain showers", 95: "Thunderstorm",
}

def _find_place(city):
    """Turn a city name into latitude/longitude."""
    r = requests.get(
        "https://geocoding-api.open-meteo.com/v1/search",
        params={"name": city, "count": 1}, timeout=10,
    )
    results = r.json().get("results")
    if not results:
        return None
    p = results[0]
    return p["latitude"], p["longitude"], f'{p["name"]}, {p.get("country", "")}'


def get_current_weather(city: str) -> str:
    """Get the weather RIGHT NOW for a city. Use for questions like
    'what is the weather now' or 'is it raining at the moment'.

    Args:
        city: City name in English, for example "Pune"
    """
    place = _find_place(city)
    if not place:
        return f"Could not find the city {city}"
    lat, lon, name = place
    r = requests.get("https://api.open-meteo.com/v1/forecast", params={
        "latitude": lat, "longitude": lon, "timezone": "auto",
        "current": "temperature_2m,apparent_temperature,relative_humidity_2m,"
                   "precipitation,wind_speed_10m,weather_code",
    }, timeout=10)
    c = r.json()["current"]
    c["condition"] = WEATHER_CODES.get(c["weather_code"], "Unknown")
    return json.dumps({"place": name, "current": c})


def get_forecast(city: str, days: int = 3) -> str:
    """Get the FUTURE weather forecast for a city (tomorrow, this week, weekend).

    Args:
        city: City name in English, for example "Delhi"
        days: Number of days to forecast, from 1 to 7
    """
    place = _find_place(city)
    if not place:
        return f"Could not find the city {city}"
    lat, lon, name = place
    r = requests.get("https://api.open-meteo.com/v1/forecast", params={
        "latitude": lat, "longitude": lon, "timezone": "auto",
        "forecast_days": max(1, min(int(days), 7)),
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,"
                 "precipitation_probability_max,wind_gusts_10m_max",
    }, timeout=10)
    return json.dumps({"place": name, "daily": r.json()["daily"]})


def get_historical_weather(city: str, start_date: str, end_date: str) -> str:
    """Get PAST weather and climate trends for a city between two dates.

    Args:
        city: City name in English, for example "Chennai"
        start_date: Start date in YYYY-MM-DD format
        end_date: End date in YYYY-MM-DD format
    """
    place = _find_place(city)
    if not place:
        return f"Could not find the city {city}"
    lat, lon, name = place
    r = requests.get("https://archive-api.open-meteo.com/v1/archive", params={
        "latitude": lat, "longitude": lon, "timezone": "auto",
        "start_date": start_date, "end_date": end_date,
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum",
    }, timeout=20)
    d = r.json().get("daily")
    if not d:
        return "No historical data for these dates"
    # Summarise so the AI doesn't get thousands of numbers
    temps = [t for t in d["temperature_2m_max"] if t is not None]
    rain = [x for x in d["precipitation_sum"] if x is not None]
    return json.dumps({
        "place": name, "days": len(d["time"]),
        "avg_max_temp_c": round(sum(temps) / len(temps), 1) if temps else None,
        "hottest_day_c": max(temps) if temps else None,
        "total_rain_mm": round(sum(rain), 1),
        "rainiest_day_mm": max(rain) if rain else None,
    })