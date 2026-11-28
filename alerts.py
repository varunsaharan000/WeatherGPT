import sqlite3
import time
import json
import schedule
from weather_tools import get_forecast

DB = "weathergpt.db"

def _db():
    con = sqlite3.connect(DB)
    con.execute("CREATE TABLE IF NOT EXISTS locations (city TEXT PRIMARY KEY)")
    return con

def save_alert_location(city: str) -> str:
    """Save a city so the user receives weather alerts for it.

    Args:
        city: City name in English, for example "Mumbai"
    """
    con = _db()
    con.execute("INSERT OR IGNORE INTO locations VALUES (?)", (city.title(),))
    con.commit()
    con.close()
    return f"Saved {city}. Alerts are now active for it."

def check_city(city):
    """Return a list of warning messages for the next 2 days."""
    data = json.loads(get_forecast(city, 2))
    if "daily" not in data:
        return []
    d, warnings = data["daily"], []
    for i, day in enumerate(d["time"]):
        if (d["precipitation_sum"][i] or 0) >= 64.5:   # heavy rain (IMD scale)
            warnings.append(f"HEAVY RAIN {day}: {d['precipitation_sum'][i]} mm expected")
        if (d["temperature_2m_max"][i] or 0) >= 40:
            warnings.append(f"HEAT WARNING {day}: up to {d['temperature_2m_max'][i]} C")
        if (d["wind_gusts_10m_max"][i] or 0) >= 60:
            warnings.append(f"STRONG WINDS {day}: gusts {d['wind_gusts_10m_max'][i]} km/h")
    return warnings

def send_notification(city, message):
    print(f"ALERT for {city}: {message}")   # later: Telegram / WhatsApp / SMS

def run_alert_check():
    con = _db()
    cities = [row[0] for row in con.execute("SELECT city FROM locations")]
    con.close()
    for city in cities:
        for w in check_city(city):
            send_notification(city, w)

if __name__ == "__main__":
    print("Alert checker running. Press Ctrl+C to stop.")
    run_alert_check()
    schedule.every(30).minutes.do(run_alert_check)
    while True:
        schedule.run_pending()
        time.sleep(30)