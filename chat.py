import datetime
import ollama
from weather_tools import get_current_weather, get_forecast, get_historical_weather
from alerts import save_alert_location

MODEL = "llama3.2:3b"   # use "llama3.2:3b" if your computer is slow

TOOLS = {f.__name__: f for f in [
    get_current_weather, get_forecast, get_historical_weather, save_alert_location,
]}

SYSTEM_PROMPT = f"""You are WeatherGPT, a friendly weather and safety assistant for India.
Today's date is {datetime.date.today()}.
- Always use a tool to get weather data. Never guess numbers.
- Right now -> get_current_weather. Future -> get_forecast. Past or trends -> get_historical_weather.
- If the user wants alerts for a city, use save_alert_location.
- Give short practical advice (umbrella, farming, travel, flood risk).
- Reply in the same language the user writes in. Pass city names to tools in English."""

messages = [{"role": "system", "content": SYSTEM_PROMPT}]
print("WeatherGPT ready! Type 'exit' to quit.")

while True:
    user_text = input("\nYou: ").strip()
    if user_text.lower() in ("exit", "quit"):
        break
    messages.append({"role": "user", "content": user_text})

    while True:
        response = ollama.chat(model=MODEL, messages=messages, tools=list(TOOLS.values()))
        messages.append(response.message)

        if not response.message.tool_calls:          # AI is ready to answer
            print("WeatherGPT:", response.message.content)
            break

        for call in response.message.tool_calls:     # AI asked for tools
            name = call.function.name
            print(f"  [using tool: {name}]")
            try:
                result = TOOLS[name](**call.function.arguments)
            except Exception as e:
                result = f"Tool error: {e}"
            messages.append({"role": "tool", "content": str(result), "tool_name": name})